import asyncio
from contextlib import asynccontextmanager, suppress
from typing import Literal

from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import Field, field_validator

from engine.contracts import AlgorithmConfig, Contract, Observation, TwinSnapshot
from engine.simulator import Scenario
from services.api.app.controller import Controller
from services.api.app.database import database_url
from services.api.app.experiments import ExperimentRunner
from services.api.app.repository import Repository
from services.api.app.security import AccessControl
from services.api.app.notifications import Notifications


class CreateSimulation(Contract):
    seed: int = Field(default=1, ge=0, le=2**32 - 1)
    assets: int = Field(default=20, ge=1, le=30)
    algorithm: AlgorithmConfig = Field(default_factory=AlgorithmConfig)


class Advance(Contract):
    minutes: int = Field(default=60, ge=1, le=1440)


class InjectFault(Contract):
    asset_id: str
    scenario: Scenario
    duration_minutes: int = Field(default=4320, ge=1, le=5760)


class Playback(Contract):
    running: bool
    speed: int = Field(default=10, ge=1, le=100)


class AlertAction(Contract):
    action: Literal["acknowledge", "resolve"]
    note: str = Field(default="", max_length=1000)


class ExperimentRequest(Contract):
    kind: Literal["study", "scenarios"] = "study"
    seeds: list[int] = Field(default_factory=lambda: [1], min_length=1, max_length=30)

    @field_validator("seeds")
    @classmethod
    def evaluation_seeds(cls, value):
        if len(set(value)) != len(value) or any(s < 0 or s > 2**32 - 1 or s in range(1000, 1004) for s in value):
            raise ValueError("Unique nonnegative 32-bit seeds required; 1000-1003 are reserved for tuning")
        return value


def create_app(db_url: str | None = None) -> FastAPI:
    access = AccessControl()
    @asynccontextmanager
    async def lifespan(app):
        repo = Repository(db_url or database_url())
        repo.migrate()
        repo.interrupt_experiments()
        controller, runner = Controller(repo), ExperimentRunner(repo)
        notifications = Notifications(repo)
        app.state.repo, app.state.controller, app.state.runner = repo, controller, runner
        task = asyncio.create_task(controller.loop())
        notification_task = asyncio.create_task(notifications.loop())
        yield
        controller.running = False
        task.cancel()
        notification_task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        with suppress(asyncio.CancelledError):
            await notification_task
        await asyncio.to_thread(runner.close)
        repo.engine.dispose()

    app = FastAPI(title="Campus Infrastructure Health API", version="0.2.0", lifespan=lifespan)

    @app.middleware('http')
    async def authorize(request: Request, call_next):
        if request.url.path not in ('/healthz', '/api/v1/access'):
            role = access.role(request.headers.get('authorization'))
            if role is None:
                return JSONResponse(status_code=401, content={'detail': 'A valid access token is required'},
                                    headers={'WWW-Authenticate': 'Bearer'})
            if request.method not in ('GET', 'HEAD', 'OPTIONS') and role != 'operator':
                return JSONResponse(status_code=403, content={'detail': 'Operator access is required'})
        return await call_next(request)

    @app.get('/api/v1/access')
    def access_status(request: Request):
        return {'authentication_required': access.enabled,
                'role': access.role(request.headers.get('authorization'))}

    @app.exception_handler(ValueError)
    async def conflict(request, exc):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse(status_code=404, content={"detail": str(exc.args[0])})

    def snapshot(c, asset_id):
        if asset_id not in c.current().twins:
            raise KeyError("Asset not found")
        return next(s for s in c.repo.snapshots(c.session_id) if s["asset"]["id"] == asset_id)

    @app.get("/healthz")
    def health():
        return {"status": "ok", "version": "0.2.0"}

    @app.post("/api/v1/simulation", status_code=201)
    def create(body: CreateSimulation, request: Request):
        return request.app.state.controller.create(body.seed, body.assets, body.algorithm)

    @app.get("/api/v1/simulation")
    def status(request: Request):
        return request.app.state.controller.status()

    @app.post("/api/v1/simulation/advance")
    def advance(body: Advance, request: Request):
        return request.app.state.controller.advance(body.minutes)

    @app.post("/api/v1/simulation/playback")
    def playback(body: Playback, request: Request):
        return request.app.state.controller.playback(body.running, body.speed)

    @app.post("/api/v1/simulation/faults", status_code=201)
    def inject(body: InjectFault, request: Request):
        return request.app.state.controller.inject(body.asset_id, body.scenario, body.duration_minutes)

    @app.get("/api/v1/sessions")
    def sessions(request: Request):
        return request.app.state.repo.sessions()

    @app.get('/api/v1/event-log')
    def event_log(request: Request, after: int = Query(default=0, ge=0),
                  limit: int = Query(default=100, ge=1, le=1000)):
        return request.app.state.repo.events(after, limit)

    @app.get("/api/v1/assets", response_model=list[TwinSnapshot])
    def assets(request: Request):
        c = request.app.state.controller
        with c.lock:
            c.current()
            return c.repo.snapshots(c.session_id)

    @app.post("/api/v1/sessions/{session_id}/activate")
    def activate_session(session_id: str, request: Request):
        return request.app.state.controller.activate(session_id)

    @app.get("/api/v1/assets/{asset_id}", response_model=TwinSnapshot)
    def asset(asset_id: str, request: Request):
        c = request.app.state.controller
        with c.lock:
            return snapshot(c, asset_id)

    @app.get("/api/v1/assets/{asset_id}/history", response_model=list[Observation])
    def history(asset_id: str, request: Request, limit: int = Query(default=200, ge=1, le=2000),
                before: int | None = Query(default=None, ge=0)):
        c = request.app.state.controller
        with c.lock:
            snapshot(c, asset_id)
            return c.repo.history(c.session_id, asset_id, limit, before)["items"]

    @app.get("/api/v1/assets/{asset_id}/history/page")
    def history_page(asset_id: str, request: Request, limit: int = Query(default=200, ge=1, le=2000),
                     before: int | None = Query(default=None, ge=0)):
        c = request.app.state.controller
        with c.lock:
            snapshot(c, asset_id)
            return c.repo.history(c.session_id, asset_id, limit, before)

    @app.get("/api/v1/alerts")
    def alerts(request: Request):
        c = request.app.state.controller
        with c.lock:
            c.current()
            return c.repo.alerts(c.session_id)

    @app.patch("/api/v1/alerts/{alert_id}")
    def alert_action(alert_id: str, body: AlertAction, request: Request):
        c = request.app.state.controller
        with c.lock:
            c.current()
            result = c.repo.transition_alert(c.session_id, alert_id, body.action, body.note)
            c.revision += 1
            return result

    @app.post("/api/v1/experiments", status_code=202)
    def experiment(body: ExperimentRequest, request: Request):
        if body.kind == "scenarios" and any(s in range(1, 31) for s in body.seeds):
            raise ValueError("Scenario suites must use fresh seeds outside main evaluation seeds 1-30")
        key = request.app.state.runner.start(body.model_dump())
        return {"id": key}

    @app.get("/api/v1/experiments")
    def experiments(request: Request):
        return request.app.state.repo.experiments()

    @app.get("/api/v1/experiments/{key}")
    def experiment_result(key: str, request: Request):
        result = request.app.state.repo.experiments(key)
        if not result:
            raise KeyError("Experiment not found")
        return result[0]

    @app.post("/api/v1/experiments/{key}/cancel")
    def cancel(key: str, request: Request):
        request.app.state.runner.cancel(key)
        return {"id": key, "status": "cancellation_requested"}

    @app.post("/api/v1/experiments/{key}/resume", status_code=202)
    def resume(key: str, request: Request):
        return {"id": request.app.state.runner.resume(key)}

    @app.websocket("/api/v1/events")
    async def events(websocket: WebSocket):
        await websocket.accept()
        try:
            if access.enabled:
                credentials = await asyncio.wait_for(websocket.receive_json(), timeout=5)
                if not isinstance(credentials, dict) or access.role('Bearer ' + str(credentials.get('token', ''))) is None:
                    await websocket.close(code=1008)
                    return
            while True:
                c = websocket.app.state.controller
                with c.lock:
                    payload = {"schema_version": 1, "type": "snapshot_required", "session_id": c.session_id,
                               "revision": c.revision, "running": c.running}
                await websocket.send_json(payload)
                await asyncio.sleep(1)
        except (WebSocketDisconnect, RuntimeError, TimeoutError, ValueError):
            pass

    return app


app = create_app()
