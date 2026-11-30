import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from engine.contracts import AlgorithmConfig
from services.api.app.controller import Controller
from services.api.app.database import ReadingRow
from services.api.app.main import create_app
from services.api.app.repository import Repository


@pytest.fixture(params=["sqlite", "postgresql"])
def database(request, tmp_path):
    if request.param == "postgresql":
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL database")
        return url
    return f"sqlite:///{tmp_path / 'durable.db'}"


def test_restart_preserves_history_alert_lifecycle_and_future_trajectory(database):
    with TestClient(create_app(database)) as client:
        start = client.post("/api/v1/simulation", json={"assets": 2, "seed": 7})
        assert start.status_code == 201
        session_id = start.json()["session_id"]
        assert client.post("/api/v1/simulation/faults", json={"asset_id": "motor-001", "scenario": "severe"}).status_code == 201
        client.post("/api/v1/simulation/advance", json={"minutes": 60})
        alert = client.get("/api/v1/alerts").json()[0]
        assert client.patch(f"/api/v1/alerts/{alert['id']}", json={"action": "resolve"}).status_code == 409
        assert client.patch(f"/api/v1/alerts/{alert['id']}", json={"action": "acknowledge", "note": "Inspected"}).status_code == 200
        assert client.patch(f"/api/v1/alerts/{alert['id']}", json={"action": "resolve", "note": "Demo maintenance complete"}).status_code == 200
        before = client.get("/api/v1/assets/motor-001/history").json()
        checkpoint = client.get("/api/v1/simulation").json()
        # A second controller predicts uninterrupted continuation from the same committed point.
        expected = Controller(client.app.state.repo)
        expected.simulation.advance(30)
        expected_observation = expected.simulation.twins["motor-001"].history[-1].model_dump(mode="json")
    with TestClient(create_app(database)) as restarted:
        recovered = restarted.get("/api/v1/simulation").json()
        assert recovered["session_id"] == session_id
        assert recovered["minute"] == checkpoint["minute"]
        assert recovered["messages"] == checkpoint["messages"]
        assert recovered["running"] is False
        assert recovered["active_alerts"] == 1  # detector state differs from maintenance status
        assert recovered["unresolved_alerts"] == 0
        assert restarted.get("/api/v1/assets/motor-001/history").json() == before
        alert = restarted.get("/api/v1/alerts").json()[0]
        assert alert["status"] == "resolved" and alert["note"] == "Demo maintenance complete"
        assert restarted.post("/api/v1/simulation/advance", json={"minutes": 30}).status_code == 200
        latest = restarted.get("/api/v1/assets/motor-001").json()["latest"]
        assert latest == expected_observation
        assert len(restarted.get("/api/v1/alerts").json()) == 1
        page = restarted.get("/api/v1/assets/motor-001/history/page?limit=5").json()
        assert len(page["items"]) == 5
        older = restarted.get(f"/api/v1/assets/motor-001/history/page?limit=5&before={page['next_before']}").json()
        assert older["items"][-1]["telemetry"]["timestamp"] < page["items"][0]["telemetry"]["timestamp"]


def test_transaction_failure_restores_clock_and_state(database, monkeypatch):
    repo = Repository(database)
    repo.migrate()
    c = Controller(repo)
    c.create(2, 1, AlgorithmConfig())
    before = c.status()
    original = repo.save
    def fail(*args, **kwargs):
        raise RuntimeError("Storage failed")
    monkeypatch.setattr(repo, "save", fail)
    with pytest.raises(RuntimeError, match="Storage failed"):
        c.advance(60)
    assert c.status()["minute"] == before["minute"]
    assert c.status()["messages"] == 0
    monkeypatch.setattr(repo, "save", original)
    c.advance(60)
    with Session(repo.engine) as db:
        readings = db.scalars(select(ReadingRow).where(ReadingRow.session_id == c.session_id)).all()
        assert len(readings) == c.status()["messages"]
    repo.engine.dispose()


def test_websocket_invalidation_and_playback_controls(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'playback.db'}")) as client:
        client.post("/api/v1/simulation", json={"assets": 1})
        with client.websocket_connect("/api/v1/events") as socket:
            initial = socket.receive_json()
            assert initial["type"] == "snapshot_required"
            assert initial["session_id"]
        result = client.post("/api/v1/simulation/playback", json={"running": True, "speed": 10})
        assert result.status_code == 200 and result.json()["running"]
        assert client.post("/api/v1/simulation/advance", json={"minutes": 1}).status_code == 409
        # Run the same tick used by the playback loop without a timing-sensitive sleep.
        client.app.state.controller.tick()
        assert client.post("/api/v1/simulation/playback", json={"running": False, "speed": 10}).json()["running"] is False
        assert client.get("/api/v1/simulation").json()["minute"] >= 1450


def test_repeated_playback_ticks_persist_and_resume_paused(tmp_path):
    url = f"sqlite:///{tmp_path / 'long-playback.db'}"
    with TestClient(create_app(url)) as client:
        assert client.post('/api/v1/simulation', json={'assets': 2, 'seed': 1}).status_code == 201
        client.post('/api/v1/simulation/playback', json={'running': True, 'speed': 60})
        for _ in range(10):
            client.app.state.controller.tick()
        status = client.post('/api/v1/simulation/playback', json={'running': False, 'speed': 60}).json()
        history = client.get('/api/v1/assets/motor-001/history').json()
        assert status['minute'] >= 1440 + 600
        assert status['messages'] > 0 and history
    with TestClient(create_app(url)) as client:
        recovered = client.get('/api/v1/simulation').json()
        assert recovered['minute'] == status['minute']
        assert recovered['messages'] == status['messages']
        assert recovered['running'] is False
        assert client.get('/api/v1/assets/motor-001/history').json() == history
