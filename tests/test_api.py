from fastapi.testclient import TestClient

from services.api.app.main import create_app


def test_simulation_to_twin_and_alert_flow(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'api.db'}")) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/api/v1/assets").status_code == 409
        created = client.post("/api/v1/simulation", json={"seed": 1, "assets": 1})
        assert created.status_code == 201
        assert created.json()["messages"] == 0
        assert client.post("/api/v1/simulation/advance", json={"minutes": 0}).status_code == 422
        asset_id = client.get("/api/v1/assets").json()[0]["asset"]["id"]
        assert client.post("/api/v1/simulation/faults", json={
            "asset_id": asset_id, "scenario": "severe"
        }).status_code == 201
        advanced = client.post("/api/v1/simulation/advance", json={"minutes": 60})
        assert advanced.status_code == 200
        assert advanced.json()["active_alerts"] == 1
        history = client.get(f"/api/v1/assets/{asset_id}/history?limit=200").json()
        assert len(history) >= 3
        assert len(client.get("/api/v1/alerts").json()) == 1
        assert client.get("/api/v1/assets/missing").status_code == 404
        assert client.post("/api/v1/simulation/faults", json={
            "asset_id": asset_id, "scenario": "load_increase"
        }).status_code == 409
        # Reset replaces every piece of session state.
        assert client.post("/api/v1/simulation", json={"assets": 1}).status_code == 201
        assert client.get("/api/v1/alerts").json() == []
