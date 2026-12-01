# Campus Pulse TODO

Updated 1 December 2026. Checked items have implementation or verification evidence in [VERIFICATION.md](VERIFICATION.md). Unchecked items remain open; see the blockers below. Future extensions are separate from the current local simulation scope.

## Verify the local demo first

- [x] Start the API and dashboard and verify the complete browser workflow in [the demo guide](../docs/demo.md).
- [x] Create 20 assets, advance time, and inspect sensor trends and health contributions.
- [x] Inject a severe fault and verify alert creation, shorter sampling intervals, acknowledgement, and resolution.
- [x] Restart the API and verify recovery of session history with playback paused.
- [x] Run a small seeded experiment through the dashboard and verify JSON export.
- [x] Run frontend typechecking and the default production build in the target demo environment.
- [x] Run PostgreSQL persistence tests with `TEST_DATABASE_URL` pointing to a disposable database.
- [x] Verify the PostgreSQL Compose setup and API container configuration.

## Research validation

- [ ] Review simulator assumptions and alert evaluation semantics with the research team before claiming paper replication.
- [x] Investigate TC4 fixed-threshold misses and their dependence on signal assumptions.
- [ ] Clarify the source paper's TC2 cohort ambiguity; retain the distinction between the main study and separate TC2 cohort.
- [x] Add an explicit individual-spike evaluation if the TC3 claim that every spike is flagged needs to be tested.
- [x] Add pooled confidence intervals for research metrics.
- [ ] Evaluate operating-mode learning as a separate enhancement to address false alarms after non-fault load changes.
- [x] Archive experiment JSON outputs and environment/source manifests when sharing results; `output/` is ignored by Git.

Scientific changes must preserve seeded comparisons and update [the research specification](../docs/research-spec.md) and relevant tests. Simulation message reduction must not be presented as measured physical energy savings.

## Missing application capabilities

- [x] Add a way to list and reopen older stored simulation sessions.
- [x] Add resumable experiment execution; compatible jobs retain completed units and resume the remainder.
- [x] Add automatic resume support for partial scenario-runner output.
- [x] Implement opt-in HTTPS webhook delivery with persistent retry. Real-provider delivery remains unverified until a destination is configured.

## Before public or multi-user deployment

- [x] Implement optional bearer-token authentication with viewer/operator authorization. User accounts, TLS termination, and deployment security review remain outside this implementation.
- [ ] Replace in-process coordination with shared coordination before enabling multiple API workers.
- [x] Implement a cursor-based persisted monitoring-event API; WebSockets continue to invalidate snapshots.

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

## Outstanding blockers and research work

- Hardware work is blocked because no sensors or devices are available. Gateway protocols, physical unit conversion, camera/buzzer integration, and equipment actuation need device specifications and physical testing.
- Paper replication and TC2 ambiguity require clarification from the research authors or their original code/data; implementation cannot establish their intended semantics.
- Operating-mode learning and remaining-useful-life estimation need separate research designs, training/evaluation datasets, and acceptance criteria. Neither has been implemented or claimed validated.
- Multi-worker coordination is still unimplemented. Playback and experiment ownership remain in process; deploy exactly one API worker. A shared scheduler/lease and concurrency/failover test plan are needed before changing that boundary.
- Webhook transport has retry tests with a fake sender, but no external notification provider has been configured or contacted.
