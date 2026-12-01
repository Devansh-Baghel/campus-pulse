# Campus Pulse TODO

Unchecked items are outstanding. The order below is a suggested sequence; future extensions are separate from the current local simulation scope.

## Verify the local demo first

- [ ] Start the API and dashboard and verify the complete browser workflow in [the demo guide](../docs/demo.md).
- [ ] Create 20 assets, advance time, and inspect sensor trends and health contributions.
- [ ] Inject a severe fault and verify alert creation, shorter sampling intervals, acknowledgement, and resolution.
- [ ] Restart the API and verify recovery of session history with playback paused.
- [ ] Run a small seeded experiment through the dashboard and verify JSON export.
- [ ] Run frontend typechecking and the default production build in the target demo environment.
- [ ] Run PostgreSQL persistence tests with `TEST_DATABASE_URL` pointing to a disposable database.
- [ ] Verify the PostgreSQL Compose setup and API container configuration.

## Research validation

- [ ] Review simulator assumptions and alert evaluation semantics with the research team before claiming paper replication.
- [ ] Investigate TC4 fixed-threshold misses and their dependence on signal assumptions.
- [ ] Clarify the source paper's TC2 cohort ambiguity; retain the distinction between the main study and separate TC2 cohort.
- [ ] Add an explicit individual-spike evaluation if the TC3 claim that every spike is flagged needs to be tested.
- [ ] Add pooled confidence intervals for research metrics.
- [ ] Evaluate operating-mode learning as a separate enhancement to address false alarms after non-fault load changes.
- [ ] Archive experiment JSON outputs and environment/source manifests when sharing results; `output/` is ignored by Git.

Scientific changes must preserve seeded comparisons and update [the research specification](../docs/research-spec.md) and relevant tests. Simulation message reduction must not be presented as measured physical energy savings.

## Missing application capabilities

- [ ] Add a way to list and reopen older stored simulation sessions.
- [ ] Add resumable experiment execution; current interrupted jobs retain completed results but require a new run.
- [ ] Add automatic resume support for partial scenario-runner output.
- [ ] Implement notification delivery if alerts need to reach users outside the dashboard.

## Before public or multi-user deployment

- [ ] Implement authentication and role-based authorization.
- [ ] Replace in-process coordination with shared coordination before enabling multiple API workers.
- [ ] Define and implement durable event delivery if clients require guaranteed event history; current WebSockets only invalidate snapshots.

The current service is intended for local use with one API process.

## Future hardware integration

- [ ] Build physical sensor adapters and live MQTT or HTTPS telemetry ingestion.
- [ ] Define sensor units and vibration conversion, and validate real calibration.
- [ ] Implement gateway identity and offline buffering.
- [ ] Apply adaptive sampling feedback at the edge and acknowledge feedback delivery.
- [ ] Validate real sensor accuracy, detection performance, transmission counts, and latency on hardware.
- [ ] Integrate camera or buzzer behavior if required by the hardware phase.

## Optional future extensions

- [ ] Design and independently evaluate remaining-useful-life estimation.
- [ ] Define and validate automatic equipment control as a separate capability.

These extensions are not currently implemented or validated.
