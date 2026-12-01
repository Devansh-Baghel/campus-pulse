# API and data contracts v1

Authoritative types: `engine/contracts.py`. Generated machine-readable copies: `contracts/telemetry.schema.json` and `contracts/openapi.json`. Regenerate with `uv run python scripts/export_contracts.py`; keep these snapshots in source control with type changes. FastAPI serves current OpenAPI at `/openapi.json`.

## Telemetry

```json
{
  "schema_version": 1,
  "asset_id": "pc-001",
  "timestamp": "2026-01-02T00:00:00Z",
  "source": "simulator",
  "readings": {
    "temperature_c": 55.1,
    "current_a": 8.05,
    "voltage_v": 230.0,
    "vibration_mm_s": 2.1,
    "power_w": 1573.8,
    "occupied": true
  }
}
```

This is an illustrative packet, not a measured result. Required units are in field names. Timestamp must be timezone-aware and is normalized to UTC. `occupied` may be null; it never enters the feature vector. Missing channels, unknown fields, non-finite numbers and negative electrical/vibration magnitudes are rejected. Temperature may be negative. A twin rejects duplicate or earlier timestamps before changing its state. `gateway` is reserved as a source value; the current API runs simulator sessions only.

## Implemented routes

| Method / path | Purpose |
| --- | --- |
| `GET /healthz` | Process health; does not imply a session exists |
| `POST /api/v1/simulation` | Create/replace the singleton session: `{seed:1, assets:20, algorithm:{...}}`; 201 |
| `GET /api/v1/simulation` | Clock, actual message count, matched fixed-rate opportunities and reduction, alert count, effective algorithm |
| `POST /api/v1/simulation/advance` | `{minutes:60}`, allowed 1-1440; advances to horizon at most |
| `POST /api/v1/simulation/faults` | `{asset_id, scenario, duration_minutes:4320}`; 201 |
| `GET /api/v1/assets` | Asset metadata, calibration and latest Twin observation |
| `GET /api/v1/assets/{id}` | One Twin snapshot |
| `GET /api/v1/assets/{id}/history?limit=200` | Oldest-to-newest among newest requested observations; maximum 2000 |
| `GET /api/v1/alerts` | Latched maintenance alerts in this session |

Allowed scenarios: `healthy`, `gradual`, `transient`, `moderate`, `severe`, `load_increase`. Injection does not force an immediate observation; the current sampling schedule still applies. A one-minute transient can occur between observations and remain unseen, as expected. Only gradual faults define an offline failure time. Fault metadata remains evaluation/control data and is excluded from health inference.

A snapshot's `latest` is null immediately after calibration until the first advance. Scores use 0-1, not 0-100. `state.contributions` contains weighted health losses, not model feature importance; their sum is `1-health`. Raw risk determines display class, smoothed risk determines the next interval. `alert_raised` is an event on one observation; `alert_active` stays true until reset.

Errors: 422 for invalid input, 404 for an unknown asset, 409 if no session exists or an injection conflicts with the session. Error body follows FastAPI's `detail` convention. The API is a local development interface. When optional token authentication is enabled, unauthenticated requests return 401 and viewer mutations return 403; see [operations](operations.md).

## Playback, maintenance and research routes

- `POST /api/v1/simulation/playback` starts or pauses playback and sets speed; `GET /api/v1/sessions` lists stored sessions.
- `GET /api/v1/assets/{id}/history/page` returns a history page and an optional `next_before` cursor.
- `PATCH /api/v1/alerts/{id}` accepts `acknowledge` or `resolve`, with an optional note. An alert must be acknowledged before resolution.
- `POST /api/v1/experiments` starts a study or scenario job; `GET /api/v1/experiments` and `GET /api/v1/experiments/{id}` provide status and results; `POST /api/v1/experiments/{id}/cancel` requests cancellation.
- `WS /api/v1/events` sends periodic versioned `snapshot_required` notifications with session and revision. Clients fetch snapshots after a change or reconnect; these are not a durable event log.

Additional routes:

- `GET /api/v1/access` reports whether token authentication is required and the supplied token's role.
- `POST /api/v1/sessions/{id}/activate` restores a stored session and returns its paused status; 404 if missing.
- `POST /api/v1/experiments/{id}/resume` resumes a compatible interrupted, failed, or cancelled job; 202 on acceptance, 409 for incompatible or active jobs.
- `GET /api/v1/event-log?after=0&limit=100` returns persisted monitoring events in ID order, with `items` and `next_after`; the limit is at most 1000. Persist the cursor after processing a page. Events cover session creation, state updates, activation, and alert creation/maintenance transitions, not experiment progress or every individual reading.

The API remains single-worker. Live telemetry, user-account management, tenant isolation, and multi-worker coordination remain future work.

Asset types are `pc` and `touchscreen_board`, with IDs such as `pc-001` and `touchscreen-board-002`. Migration 0003 renames legacy asset IDs throughout saved checkpoints, readings, Twin snapshots, alerts, and monitoring events. Stored experiment results and archives are preserved.
