from datetime import datetime, timezone, timedelta
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import select, update, or_
from sqlalchemy.orm import Session

from services.api.app.database import AlertRow, EventRow, ExperimentRow, ReadingRow, SessionRow, TwinRow, connect
from services.api.app.session import SimulationSession


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Repository:
    def __init__(self, url: str):
        self.engine = connect(url)

    def migrate(self):
        config = Config()
        config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    def active(self):
        with Session(self.engine) as db:
            row = db.scalar(select(SessionRow).where(SessionRow.active.is_(True)))
            if row is None:
                return None, None
            twins = db.scalars(select(TwinRow).where(TwinRow.session_id == row.id)).all()
            return row.id, SimulationSession.restore(row.checkpoint, [
                {"asset_id": t.asset_id, "runtime": t.runtime, "snapshot": t.snapshot} for t in twins
            ])

    def save(self, session_id: str, simulation: SimulationSession, new: bool = False):
        """Checkpoint, observations, twins and trigger alerts commit together."""
        with Session(self.engine) as db, db.begin():
            if new:
                db.execute(update(SessionRow).values(active=False).where(SessionRow.active.is_(True)))
                db.add(SessionRow(id=session_id, active=True, created_at=now(), checkpoint=simulation.checkpoint()))
                db.flush()
            else:
                row = db.get(SessionRow, session_id)
                row.checkpoint = simulation.checkpoint()
            for key, twin in simulation.twins.items():
                runtime = {"smoothed_risk": twin.monitor.smoothed_risk, "streak": twin.monitor.streak,
                           "alert_active": twin.monitor.alert_active,
                           "alerts": [a.model_dump(mode="json") for a in twin.alerts]}
                snapshot = twin.snapshot()
                previous = db.get(TwinRow, (session_id, key))
                prior_count = previous.snapshot.get("retained_observations", 0) if previous else 0
                snapshot["retained_observations"] = prior_count + sum(
                    obs.telemetry.asset_id == key for _, obs in simulation.pending)
                if previous:
                    previous.runtime, previous.snapshot = runtime, snapshot
                else:
                    db.add(TwinRow(session_id=session_id, asset_id=key, runtime=runtime, snapshot=snapshot))
                for alert in twin.alerts:
                    if db.get(AlertRow, (session_id, alert.id)) is None:
                        db.add(AlertRow(session_id=session_id, id=alert.id, payload=alert.model_dump(mode="json"),
                                        status="open", note=""))
                        db.add(EventRow(session_id=session_id, created_at=now(), kind='alert.created',
                                        payload=alert.model_dump(mode='json')))
            db.add_all([ReadingRow(session_id=session_id, asset_id=obs.telemetry.asset_id, minute=minute,
                                   observation=obs.model_dump(mode="json")) for minute, obs in simulation.pending])
            db.add(EventRow(session_id=session_id, created_at=now(), kind='session.created' if new else 'session.updated',
                            payload={'minute': simulation.minute}))
        simulation.pending.clear()

    def activate(self, session_id: str):
        """Restore successfully before atomically changing the active session."""
        with Session(self.engine) as db, db.begin():
            row = db.get(SessionRow, session_id)
            if row is None:
                raise KeyError("Session not found")
            twins = db.scalars(select(TwinRow).where(TwinRow.session_id == session_id)).all()
            simulation = SimulationSession.restore(row.checkpoint, [
                {"asset_id": t.asset_id, "runtime": t.runtime, "snapshot": t.snapshot} for t in twins
            ])
            db.execute(update(SessionRow).values(active=False).where(SessionRow.active.is_(True)))
            row.active = True
            db.add(EventRow(session_id=session_id, created_at=now(), kind='session.activated', payload={}))
        return simulation

    def snapshots(self, session_id: str):
        with Session(self.engine) as db:
            return [t.snapshot for t in db.scalars(select(TwinRow).where(
                TwinRow.session_id == session_id).order_by(TwinRow.asset_id))]

    def history(self, session_id: str, asset_id: str, limit: int, before: int | None):
        query = select(ReadingRow).where(ReadingRow.session_id == session_id, ReadingRow.asset_id == asset_id)
        if before is not None:
            query = query.where(ReadingRow.minute < before)
        with Session(self.engine) as db:
            records = db.scalars(query.order_by(ReadingRow.minute.desc()).limit(limit + 1)).all()
            page = records[:limit]
            return {"items": [r.observation for r in reversed(page)],
                    "next_before": page[-1].minute if len(records) > limit and page else None}

    @staticmethod
    def alert_dict(row):
        return {**row.payload, "status": row.status, "acknowledged_at": row.acknowledged_at,
                "resolved_at": row.resolved_at, "note": row.note}

    def alerts(self, session_id: str):
        with Session(self.engine) as db:
            return [self.alert_dict(a) for a in db.scalars(select(AlertRow).where(AlertRow.session_id == session_id))]

    def transition_alert(self, session_id: str, alert_id: str, action: str, note: str):
        with Session(self.engine) as db, db.begin():
            alert = db.get(AlertRow, (session_id, alert_id))
            if alert is None:
                raise KeyError("Alert not found")
            if action == "acknowledge":
                if alert.status == "resolved":
                    raise ValueError("Resolved alerts cannot be acknowledged")
                alert.acknowledged_at = alert.acknowledged_at or now()
                alert.status = "acknowledged"
            else:
                if alert.status == "open":
                    raise ValueError("Acknowledge the alert before resolving it")
                alert.resolved_at = alert.resolved_at or now()
                alert.status = "resolved"
            if note:
                alert.note = note
            db.add(EventRow(session_id=session_id, created_at=now(), kind=f'alert.{alert.status}',
                            payload=self.alert_dict(alert)))
            return self.alert_dict(alert)

    @staticmethod
    def event_dict(row):
        return {'id': row.id, 'session_id': row.session_id, 'created_at': row.created_at,
                'type': row.kind, 'payload': row.payload}

    def events(self, after: int, limit: int):
        with Session(self.engine) as db:
            rows = db.scalars(select(EventRow).where(EventRow.id > after).order_by(EventRow.id).limit(limit)).all()
            return {'items': [self.event_dict(row) for row in rows],
                    'next_after': rows[-1].id if rows else after}

    def pending_notification(self):
        with Session(self.engine) as db:
            row = db.scalar(select(EventRow).where(EventRow.kind == 'alert.created', EventRow.notified.is_(False),
                            or_(EventRow.next_attempt.is_(None), EventRow.next_attempt <= now()))
                            .order_by(EventRow.id).limit(1))
            return self.event_dict(row) if row else None

    def notification_attempt(self, event_id: int, delivered: bool):
        with Session(self.engine) as db, db.begin():
            row = db.get(EventRow, event_id)
            row.attempts += 1
            row.notified = delivered
            row.next_attempt = None if delivered else (datetime.now(timezone.utc) + timedelta(
                seconds=min(3600, 2 ** min(row.attempts, 12)))).isoformat()

    def sessions(self):
        with Session(self.engine) as db:
            return [{"id": r.id, "active": r.active, "created_at": r.created_at,
                     "minute": r.checkpoint["minute"], "seed": r.checkpoint["seed"]}
                    for r in db.scalars(select(SessionRow).order_by(SessionRow.created_at.desc()))]

    def create_experiment(self, request: dict, total: int):
        key = str(uuid4())
        with Session(self.engine) as db, db.begin():
            db.add(ExperimentRow(id=key, created_at=now(), status="queued", request=request,
                                 progress=0, total=total))
        return key

    def experiments(self, key: str | None = None):
        with Session(self.engine) as db:
            query = select(ExperimentRow)
            if key:
                query = query.where(ExperimentRow.id == key)
            return [{"id": e.id, "created_at": e.created_at, "status": e.status,
                     "request": e.request, "progress": e.progress, "total": e.total,
                     "result": e.result if key else None, "error": e.error}
                    for e in db.scalars(query.order_by(ExperimentRow.created_at.desc()).limit(100))]

    def update_experiment(self, key: str, **values):
        with Session(self.engine) as db, db.begin():
            db.execute(update(ExperimentRow).where(ExperimentRow.id == key).values(**values))

    def interrupt_experiments(self):
        with Session(self.engine) as db, db.begin():
            db.execute(update(ExperimentRow).where(ExperimentRow.status.in_(["running", "queued"])).values(
                status="interrupted", error="Server stopped before completion; resume this job to continue unfinished units."))
