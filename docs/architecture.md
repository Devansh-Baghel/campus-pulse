# Architecture

The local platform consists of a reusable Python research engine, a single-worker FastAPI service, a SQLAlchemy database and a Next.js dashboard. Simulated signals pass through calibration, health scoring, adaptive sampling and anomaly detection into Digital Twins and alerts. Hardware telemetry is future work.

`engine/contracts.py` defines validated telemetry and units. `engine/simulator.py` generates seeded ground truth; fault labels do not enter the monitor. `engine/health.py` and `engine/pipeline.py` calculate state. `engine/evaluation.py` compares policies on the same generated signal. The API coordinates the virtual clock, playback, persistence and experiment jobs. The UI consumes API data and does not duplicate scoring.

## Persistence and execution

Alembic migrations create session checkpoints, Twin snapshots and runtime state, observations, alert lifecycle records and experiment jobs. Each simulation mutation commits its checkpoint, observations, Twin state and alerts together. The service reconstructs the active session on startup and starts playback paused. Full stored history can be paged; individual history requests return at most 2,000 observations. A new simulation becomes active; switching to an older stored session is not currently exposed.

The process lock, playback loop and experiment worker are in-process. Run **one API process** against a database. Completed experiment units are saved as jobs progress. A restart marks unfinished jobs interrupted; partial results remain but a new job is needed to rerun. WebSocket messages provide periodic snapshot invalidations rather than a durable event stream; the client fetches current state and also polls.

SQLite is the default for local use; PostgreSQL is supported. There is no authentication, role management, notification delivery or multi-worker coordination. Do not expose the service publicly in its present form.

## Hardware extension

`Telemetry` is the intended boundary and `Twin.ingest` is the stateful processing entry point. A future gateway must supply validated five-channel features, establish a normal calibration period and apply sampling feedback at the edge; dropping packets at the server alone does not reduce transmissions. Hardware vibration units require particular care: the report's simulated mm/s feature and its accelerometer RMS sketch require a defined conversion. Live ingestion, gateway identity, offline buffering and feedback acknowledgement are not implemented.
