# Project guidance

## Scope and structure

This is a local, simulation-first campus infrastructure monitoring and research platform. Read `README.md` for setup, `docs/architecture.md` for system boundaries, and `docs/research-spec.md` before changing scientific behavior.

- `engine/` contains simulation, telemetry contracts, health scoring, Digital Twins, and policy evaluation. Keep scientific calculations in Python rather than duplicating them in the UI.
- `services/api/` contains the FastAPI service, database repository, Alembic migrations, playback, and experiment jobs.
- `apps/web/` contains the Next.js dashboard. Follow its more specific `AGENTS.md` when working there.
- `tests/` covers engine, API, persistence, and experiments. `contracts/` contains generated telemetry and OpenAPI snapshots.
- `docs/` records research assumptions, results, architecture, and the demo procedure.

## Research invariants

- Distinguish simulated results from the papers' reference values and physical measurements. Do not claim exact reproduction or hardware validation without evidence.
- Preserve seeded reproducibility and evaluate competing policies on the same generated signals. Calibration samples are excluded from message counts; failed assets stop transmitting.
- Treat fault labels as simulation/evaluation data, not detector inputs. Occupancy is context, not a sixth health-model feature.
- Keep detector state separate from maintenance acknowledgement and resolution. Document intentional changes to scoring, sampling, fault scenarios, or evaluation semantics in `docs/research-spec.md` and update relevant tests.
- Seeds 1000–1003 are reserved for tuning. The main evaluation uses seeds 1–30; scenario evaluation uses fresh seeds. The separate TC2 cohort is an implementation choice and TC3 does not currently measure individual spike flags.

## Backend and data

- The API is a single-process local service: playback, experiment coordination, and locking are in process. Do not assume multiple workers are safe or that authentication exists.
- Preserve atomic persistence of checkpoints, observations, Twin state, and alerts. On restart, playback is paused and incomplete experiment jobs are marked interrupted with completed results retained.
- Use Alembic migrations for schema changes. Regenerate contract snapshots with `uv run python scripts/export_contracts.py` when API or telemetry contracts change, and review the resulting changes.
- SQLite is the default; PostgreSQL is supported. Use only a disposable database for `TEST_DATABASE_URL`: persistence tests create and modify records.
- `data/`, `output/`, and `tmp/` are ignored local state. Preserve existing databases and experiment outputs; avoid overwriting them when running experiments. The scenario runner does not automatically resume a partial output.

## Validation

From the repository root, install dependencies with `uv sync --locked --extra dev` and run `uv run pytest -q` for backend changes. Set `TEST_DATABASE_URL` to a disposable PostgreSQL database to include PostgreSQL persistence tests.

For frontend changes, run `npm ci`, `npm run typecheck`, and `npm run build` in `apps/web/` as appropriate. Use the existing lockfiles. Run focused tests during development and the relevant full checks before handoff; report skipped checks and unverified behavior.

Full 30-seed experiments can take considerable time. Use a small seeded run for routine verification, and run the complete suites when the task requires scientific results. See `README.md` and `docs/simulation-results.md` for commands, interpretation, and limitations.
