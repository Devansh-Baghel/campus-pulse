# Implemented features

These features exist in the local simulation platform. All sensor readings and research results are simulated.

## Simulation and detection

- [x] Seeded equipment signal generation for reproducible experiments.
- [x] Five sensor features: temperature, current, voltage, vibration, and power.
- [x] Initial normal calibration period with per-asset baselines.
- [x] Weighted health scoring and per-feature contributions.
- [x] Per-asset Isolation Forest anomaly detection trained on calibration data.
- [x] Three consecutive flagged observations required to raise an alert.
- [x] Smoothed risk and adaptive sampling intervals from 1 to 15 minutes.
- [x] Gradual faults, abrupt faults, transients, and load-change scenarios.
- [x] Fault labels kept separate from detector inputs; occupancy used only as context.

## Digital Twins and dashboard

- [x] Asset metadata, calibration, latest readings, health state, and history.
- [x] Campus overview and individual asset detail views.
- [x] Sensor and health charts with score contributions.
- [x] Simulation creation, time advancement, and playback controls.
- [x] Manual fault injection for simulation demonstrations.
- [x] Alert acknowledgement and resolution separate from detector state.
- [x] Experiment controls and computed results in the dashboard.
- [x] WebSocket snapshot invalidation and polling for state updates.

## API and persistence

- [x] FastAPI service with validated telemetry and API contracts.
- [x] SQLite storage and PostgreSQL support through SQLAlchemy.
- [x] Alembic schema migrations applied at startup.
- [x] Atomic persistence of checkpoints, observations, Twin state, and alerts.
- [x] Latest-session recovery after restart, with playback paused.
- [x] Paginated stored observation history.
- [x] Background experiment jobs with completed results retained after interruption.
- [x] Generated telemetry and OpenAPI contract snapshots.

## Research and verification tools

- [x] Fixed-threshold, fixed-rate health plus anomaly detection, and adaptive-policy comparison.
- [x] Competing policies evaluated on identical generated signals.
- [x] Separate tuning seeds and evaluation seeds.
- [x] Main-study benchmark and TC1–TC6 scenario runner.
- [x] JSON experiment outputs and documented simulation results.
- [x] Scenario output checkpointing and protection against overwriting existing output.
- [x] Backend tests covering engine, API, persistence, and experiments.
- [x] Frontend typecheck and production build commands.

See [the status overview](README.md) for the latest checks and [TODO](TODO.md) for remaining work.
