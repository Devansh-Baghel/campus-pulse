# Campus Infrastructure Health Platform

A local simulation, Digital Twin dashboard and research environment for the supplied AIoT campus infrastructure report and IEEE paper. The dashboard models PCs and touchscreen boards. Sensor data is simulated; hardware integration is future work.

## Screenshots

These historical screenshots predate the switch to PCs and touchscreen boards and retain the earlier asset labels. All readings are simulated.

**Campus overview**

![Campus overview with asset health and a simulated fault](docs/screenshots/overview.png)

**Digital Twin**

![Motor Digital Twin with sensor readings, health history, and health contributions](docs/screenshots/asset-detail.png)

**Simulation lab**

![Simulation playback and fault injection controls](docs/screenshots/simulation-lab.png)

## Run locally

Install Python 3.12+, [uv](https://docs.astral.sh/uv/getting-started/installation/) and Node.js 20.9 or newer. From the repository root in PowerShell:

```powershell
uv sync --locked --extra dev
uv run uvicorn services.api.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd apps/web
npm ci
npm run dev
```

Open http://127.0.0.1:3000. The API documentation is at http://127.0.0.1:8000/docs. The default database is `data/campus.db` (SQLite). To use PostgreSQL, create a database and set `DATABASE_URL` before starting the API, for example:

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://campus:password@127.0.0.1:5432/campus'
uv run uvicorn services.api.app.main:app --host 127.0.0.1 --port 8000
```

For a local Docker PostgreSQL instance, run docker compose -f infrastructure/postgres.compose.yaml up -d, then use postgresql+psycopg://campus:campus@127.0.0.1:5432/campus as the URL. The named volume persists data. These credentials are for local development only. The Compose configuration was verified using an isolated project and disposable volume; see [verification](project-status/VERIFICATION.md).

Migrations run automatically at startup. Run a single API worker: playback and experiment execution are coordinated in process. The application defaults to local access without authentication. Optional viewer/operator tokens and alert webhooks are described in [operations](docs/operations.md); public deployment still requires additional hardening. A restart recovers the latest session and its history, but playback remains paused; interrupted experiment jobs retain completed results and can be resumed when their engine and dependency fingerprints match.

## Demo

1. Create a simulation with 20 assets. Calibration uses the first virtual day.
2. Advance time or start playback, then open an asset to inspect its readings, health contributions and sampling interval.
3. Inject a severe fault into that asset, advance time and inspect its alert. Acknowledge and resolve the alert; the maintenance status is separate from the detector condition.
4. Restart the API and refresh the dashboard to inspect the recovered session and history.
5. Open Experiments to run a seeded policy comparison or the TC1–TC6 suite. Jobs can take substantial time; results are computed and exportable as JSON.

The experiment runner compares three policies on identical generated signals. TC2 uses 30 gradually degrading assets; the main study uses 20 assets with eight faults. The source documents omit some simulator details, so the generated metrics are not an exact reproduction of published results. See the [research specification](docs/research-spec.md), [computed results and limitations](docs/simulation-results.md), and [demo and recovery guide](docs/demo.md).

## Verification and offline benchmark

```powershell
uv run pytest -q
cd apps/web
npm run typecheck
npm run build
```

To include PostgreSQL persistence tests, set `TEST_DATABASE_URL` to a disposable database before running pytest. The tests create and modify records in that database. The command-line main-study benchmark remains available from the root:

```powershell
uv run campus benchmark --seeds (1..30) --output output/benchmark-30.json
uv run python -m scripts.run_scenarios --seeds (31..60) --output output/scenarios-30.json
```

The scenario script checkpoints after each cohort and refuses to overwrite an existing output file. Add `--resume` with the same ordered seeds and output path to continue a compatible partial checkpoint. Archive outputs with `uv run python scripts/archive_results.py output/benchmark-30.json output/scenarios-30.json --output output/research-archive.zip`; existing archives are never overwritten. Physical telemetry and multi-worker execution remain unimplemented. See [operations](docs/operations.md) for optional authentication, durable events, and webhook delivery.

## Repository guide

- `engine/`: simulation, monitoring and evaluation.
- `services/api/`: API, persistence, playback and experiment jobs.
- `apps/web/`: connected Next.js dashboard.
- `tests/`: engine, API and persistence checks.
- `docs/`: architecture, research assumptions and team roadmap.
- `project-status/`: [implemented features and TODO checklists](project-status/README.md).
- `contracts/`: generated telemetry schema and OpenAPI snapshot.
