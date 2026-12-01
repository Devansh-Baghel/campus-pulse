from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from services.api.app.database import EventRow
from services.api.app.main import create_app
from services.api.app.notifications import Notifications
from services.api.app.repository import Repository


def test_access_roles_cover_reads_mutations_and_websockets(tmp_path, monkeypatch):
    import json
    from starlette.websockets import WebSocketDisconnect
    import pytest
    viewer, operator = 'v' * 32, 'o' * 32
    monkeypatch.setenv('CAMPUS_API_TOKENS', json.dumps({viewer: 'viewer', operator: 'operator'}))
    with TestClient(create_app(f"sqlite:///{tmp_path / 'access.db'}")) as c:
        assert c.get('/healthz').status_code == 200
        assert c.get('/api/v1/access').json()['authentication_required']
        assert c.get('/api/v1/sessions').status_code == 401
        read = {'Authorization': f'Bearer {viewer}'}
        write = {'Authorization': f'Bearer {operator}'}
        assert c.get('/api/v1/sessions', headers=read).status_code == 200
        assert c.post('/api/v1/simulation', json={'assets': 1}, headers=read).status_code == 403
        assert c.post('/api/v1/simulation', json={'assets': 1}, headers=write).status_code == 201
        assert c.get('/api/v1/event-log', headers=read).json()['items']
        with c.websocket_connect('/api/v1/events') as ws:
            ws.send_json({'token': viewer})
            assert ws.receive_json()['type'] == 'snapshot_required'
        with pytest.raises(WebSocketDisconnect):
            with c.websocket_connect('/api/v1/events') as ws:
                ws.send_json({'token': 'invalid'})
                ws.receive_json()


def test_events_survive_restart_and_notification_retries(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'events.db'}"
    with TestClient(create_app(url)) as c:
        c.post('/api/v1/simulation', json={'assets': 1})
        c.post('/api/v1/simulation/faults', json={'asset_id': 'pc-001', 'scenario': 'severe'})
        c.post('/api/v1/simulation/advance', json={'minutes': 60})
        page = c.get('/api/v1/event-log?limit=1').json()
        later = c.get(f"/api/v1/event-log?after={page['next_after']}").json()
        events = page['items'] + later['items']
        assert len([e for e in events if e['type'] == 'alert.created']) == 1
        cursor = later['next_after']
    with TestClient(create_app(url)) as c:
        assert c.get('/api/v1/event-log').json()['items'] == events
        assert not c.get(f'/api/v1/event-log?after={cursor}').json()['items']
        alert = c.get('/api/v1/alerts').json()[0]
        c.patch(f"/api/v1/alerts/{alert['id']}", json={'action': 'acknowledge'})
        assert c.get(f'/api/v1/event-log?after={cursor}').json()['items'][0]['type'] == 'alert.acknowledged'
    repo = Repository(url)
    event = repo.pending_notification()
    assert event
    disabled = Notifications(repo)
    disabled.tick()
    assert repo.pending_notification() == event
    monkeypatch.setenv('CAMPUS_ALERT_WEBHOOK_URL', 'https://example.invalid/alerts')
    worker = Notifications(repo)
    def fail(event):
        raise OSError('offline')
    monkeypatch.setattr(worker, 'send', fail)
    worker.tick()
    assert repo.pending_notification() is None  # backoff, not lost
    with Session(repo.engine) as db, db.begin():
        row = db.get(EventRow, event['id'])
        assert row.attempts == 1 and not row.notified
        row.next_attempt = None
    delivered = []
    monkeypatch.setattr(worker, 'send', delivered.append)
    worker.tick()
    worker.tick()
    assert delivered == [event]
    with Session(repo.engine) as db:
        row = db.get(EventRow, event['id'])
        assert row.notified and row.attempts == 2
    repo.engine.dispose()


def test_event_failure_rolls_back_observations_and_clock(tmp_path):
    import pytest
    from sqlalchemy import event
    url = f"sqlite:///{tmp_path / 'rollback.db'}"
    with TestClient(create_app(url)) as c:
        c.post('/api/v1/simulation', json={'assets': 1})
        before = c.get('/api/v1/simulation').json()
        events = c.get('/api/v1/event-log').json()
        def reject_event(conn, cursor, statement, parameters, context, executemany):
            if statement.startswith('INSERT INTO event_log'):
                raise RuntimeError('event storage unavailable')
        engine = c.app.state.repo.engine
        event.listen(engine, 'before_cursor_execute', reject_event)
        try:
            with pytest.raises(RuntimeError, match='event storage unavailable'):
                c.app.state.controller.advance(60)
        finally:
            event.remove(engine, 'before_cursor_execute', reject_event)
        assert c.get('/api/v1/simulation').json()['minute'] == before['minute']
        assert not c.get('/api/v1/assets/pc-001/history').json()
        assert c.get('/api/v1/event-log').json() == events
