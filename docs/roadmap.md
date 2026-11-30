# Team development roadmap

The engine, persistent API, connected dashboard, playback and experiment runner are implemented. The milestones below describe ownership and remaining validation and hardening work; implementation does not by itself establish scientific or production readiness.

| Milestone | Owner | Completion evidence |
| --- | --- | --- |
| 1. Verify scientific foundation | AI/ML | Review current equations and signal assumptions; test calibration, sample scheduling, IF and fault behavior; agree on evaluation alert semantics |
| 2. Durable backend | Backend | SQLAlchemy models/migrations, repository interface, transaction-safe Twin updates, restart recovery, real history queries and alert lifecycle |
| 3. Connected UI | Frontend | Next.js/TypeScript, Tailwind, Recharts; overview, asset detail, alerts and step/injection controls using real API responses |
| 4. Reproducible experiments | Integration/QA + AI/ML | Separate full TC1-TC6 suites; seed manifests, identical inputs, pooled metrics, 30 evaluation runs, exported results and documented differences from paper |
| 5. Demo and hardening | All | Background playback with pause/speed, WebSockets/reconnect, error states, installation walkthrough and scripted demonstration |

## Work that can begin independently

AI/ML owns `engine/health.py`, `engine/simulator.py` and scientific configuration. Backend owns `services/api/` and persistence; coordinate any change to `Twin` state transitions. Frontend owns `apps/web/` and consumes the current API. Integration/QA owns tests, experiment manifests, CI and documentation. Everyone reviews changes to `engine/contracts.py` and generated schemas.

## First full demo acceptance

Create 20 virtual assets, advance normal operation, open a Twin and inspect five sensor trends plus occupancy context. Inject a severe fault and observe the three-sample alert, health loss contributions and shorter intervals. Reset; inject a single transient and demonstrate the persistence behavior without promising every transient is sampled. Run one benchmark and show computed results. Keep the published table labeled as a separate reference if included in a report.

Next semester adds physical sensor adapters, real calibration, MQTT/HTTPS ingestion, edge feedback, camera/buzzer and hardware validation. Explicit remaining-useful-life estimation and automatic equipment control remain separate extensions.
