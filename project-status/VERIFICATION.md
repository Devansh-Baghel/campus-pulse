# Software verification and remaining limits

Verified on 1 December 2026 using isolated local state. Existing `data/` databases and historical `output/` experiment files were preserved. These checks establish local software behavior, not physical sensor validation or exact paper reproduction.

## Automated checks

- Backend: `uv run pytest -q` with a disposable PostgreSQL `TEST_DATABASE_URL` passed all **37 tests**, with no skips. One upstream Starlette/httpx deprecation warning remains.
- New coverage: saved-session activation and restart, resume without recomputing completed units, incompatible checkpoints, interrupted CLI recovery, confidence-interval reproducibility, spike-label isolation, access roles, WebSocket authentication, durable event replay, transactional rollback, and webhook retry.
- Frontend: `npm run typecheck` and `npm run build` passed. The default dev/build scripts now explicitly select Webpack; Turbopack could not spawn its compiler process under this machine's restrictions.
- Contracts: regenerated OpenAPI; added access, session activation, event-log, and experiment resume routes. The telemetry schema is unchanged.
- PostgreSQL Compose: isolated project on port 55432 reached healthy status; its persistence tests passed.
- API Compose: image built successfully, started on isolated port 58000, and `/healthz` returned HTTP 200. This does not verify a remote production deployment.

## Browser and restart walkthrough

Using a separate SQLite database in `tmp/todo-verification/`:

1. Created seed 1 with 20 assets and advanced 60 minutes; the dashboard showed 133 transmitted readings.
2. Injected a severe fault into Motor 001 and advanced another 60 minutes.
3. Inspected five sensor charts, weighted health contributions, 9.2% health, and a one-minute sampling interval. Motor 001 retained 67 observations.
4. Acknowledged and resolved the maintenance alert in the UI; the detector remained independent of maintenance state.
5. Created another two-asset session and reopened the original 20-asset session from Configuration. The clock returned to day 2 at 02:00.
6. Ran a one-seed main-study job through Research analytics. All three policies detected the eight faults; the adaptive policy showed approximately 83.1% message reduction for this seed.
7. Downloaded Export JSON and parsed the completed result successfully.
8. Restarted the actual local API process against the same database. Session ID, clock, message counts, alert state, and all 67 Motor 001 observations matched the saved values; playback was paused.

The new access-control and webhook paths have automated tests; no real notification provider delivery was attempted. UI session reopening was verified; experiment resume was verified with automated API/CLI tests rather than a full browser interruption exercise.

## Research diagnostics

A small seed-31 run evaluated TC3 and TC4 without changing the scoring thresholds or signal generation:

| Diagnostic | Result |
| --- | --- |
| TC3 injected events | 180 |
| Fixed-threshold observed and individually flagged spikes | 180 / 180 |
| Fixed AI observed and individually flagged spikes | 180 / 180 |
| Adaptive observed and individually flagged spikes | 14 / 180 |
| TC3 adaptive asset-level false positives | 0 |
| TC4 fixed-threshold detections | 21 / 30 |
| TC4 fixed AI and adaptive detections | 30 / 30 each |

Every one of the nine TC4 threshold misses had a maximum post-onset threshold-flag streak of two, below the required three. Their mean post-fault temperature ranged from 61.00–66.16 °C, current from 9.39–10.07 A, and vibration from 3.97–4.04 mm/s, below the fixed thresholds of 70 °C, 11 A, and 4.5 mm/s. Nominal offsets, noise, daily cycles, and the assumed moderate severity therefore affect whether consecutive absolute threshold exceedances occur. This explains the misses for this seed; it does not establish what the source authors' simulator intended.

The spike counters distinguish events sampled from events flagged and from persistent alerts. A sparse adaptive sampler cannot establish that every one-minute event was observed. No 30-seed study was rerun in this task. Confidence intervals are null for these single-seed diagnostic runs.

`tmp/todo-verification/research-evidence.zip` archives the diagnostic JSON and browser-exported study with SHA-256 hashes and provenance. Its manifest hashes were verified. This local archive is ignored by Git and must be copied separately when sharing evidence.

## Remaining work

The [TODO checklist](TODO.md) remains explicit about hardware, author clarification, operating-mode learning, remaining-useful-life research, automatic equipment control, and shared multi-worker coordination. No devices are available. The service still requires exactly one API process. No claims of public-deployment readiness, physical energy savings, or hardware accuracy are supported by these checks.

## PC and touchscreen board rename verification

The current asset registry uses PCs and touchscreen boards. The earlier walkthrough above describes the labels at the time it was performed. Migration 0003 was tested on SQLite and disposable PostgreSQL with more than 500 observations, persisted faults, acknowledged alerts, and restart continuation. The full local backend suite passed 36 tests with three PostgreSQL cases skipped; the separate database suite then passed all eight cases with PostgreSQL enabled. Frontend typechecking and the production build passed.

The live verification database was backed up before migration. Its 367 observations for the first asset and resolved alert were preserved under `pc-001`; the browser registry displayed ten PCs and ten touchscreen boards. Sensor calculations were not changed or newly validated for these device types. Historical screenshots and experiment exports retain their original evidence labels.

## Dashboard usability redesign verification

The frontend now separates overview, device inspection, maintenance, simulation, research, and saved-session tasks. This change does not alter engine calculations or API contracts.

- `npm run typecheck` and `npm run build` passed; `git diff --check` passed.
- The production dashboard was inspected at desktop width 1440 and phone width 390. Overview, directory, device detail, maintenance, simulation, research, and settings rendered successfully. The inspected phone pages had no document-level horizontal overflow.
- Browser checks exercised PC/board filters, combined location filtering, card view, empty search/reset, device history selection, resolved maintenance filtering, gradual-scenario guidance, navigation, and Escape dismissal with focus returning to the menu button.
- The existing computed experiment rendered detections, transmission reduction, lead time, and policy metrics. Saved sessions and advanced configuration controls were inspected.
- No browser console errors or warnings were captured during this walkthrough. The preview remains available at `http://127.0.0.1:3000/dashboard` while the local servers run.

This UI walkthrough preserved the existing session and did not submit new maintenance actions, inject faults, run another experiment, or change sessions. Those backend workflows were covered earlier; their newly arranged submission controls were not all exercised end to end again. Viewer restrictions were implemented but not retested with an authenticated browser in this walkthrough. No new hardware or scientific validation is claimed.
