# Simulation results and review

These are computed simulations, not physical measurements or an exact reproduction of the source papers. Main-study seeds 1–30 use 20 assets per run, with eight gradual faults. Scenario seeds 31–60 use 30 assets per case (15 for TC3). The JSON outputs and environment/source hashes are in `output/benchmark-30.json`, `output/scenarios-30.json` and `output/run-manifest.json`; `output/` is ignored by Git, so preserve these files separately when sharing or archiving the results.

## Main study

| Policy | True detections / faults | Asset-level false positives | Mean lead | Mean messages / run | Mean message reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed threshold | 240 / 240 | 0 | 16.29 h | 318,558 | 0% |
| Health + IF, fixed rate | 240 / 240 | 10 | 53.10 h | 318,558 | 0% |
| Health + IF, adaptive | 240 / 240 | 2 | 51.58 h | 54,220 | 82.97% |

The report gives 51.3 h and 82.9% as its proposed-policy references, and 18.7 h for the fixed threshold lead. The proximity of the adaptive figures is not proof of replication: signal waveform, power model, RNG details and alert scoring include documented assumptions. False positives can occur before a fault and an asset can then also be counted as a true detection. See [research specification](research-spec.md).

## Scenario suite

Each count pools 30 independently seeded cohorts. A false positive is an asset-run with a qualifying alert when no fault exists or before onset, not the number of individual alarm events.

| Case | Adaptive result | Fixed threshold result | Interpretation |
| --- | --- | --- | --- |
| TC1 healthy | 2 false-positive asset-runs / 900; 89.46% mean message reduction | 0 / 900 | The report gives 1 / 30 and 88.9% for its cohort; sample sizes differ. |
| TC2 gradual | 900 / 900 detected; 1 pre-onset false positive | 900 / 900 detected | This is a separate 30-fault cohort per seed. The report's table instead uses the main study's 240 faults. |
| TC3 transients | 3 false-positive asset-runs / 450 | 0 / 450 | The report gives no adaptive alerts in 15 assets. Background random spikes are also present here; individual spike flags are not measured. |
| TC4 moderate | 900 / 900 detected; mean delay 7.28 min | 732 / 900 detected; 168 missed; mean delay 1,319.86 min among detections | The report says 30 / 30 for each and 10.0 min adaptive mean. Investigate the threshold misses and signal assumptions before using these as comparable results. |
| TC5 severe | 900 / 900 detected; mean delay 6.55 min | 900 / 900 detected; mean delay 2.01 min | The report gives 8.3 min adaptive and 2.0 min fixed in its cohort. |
| TC6 non-fault load increase | 900 / 900 false-positive asset-runs | 0 / 900 | The static baseline treats the operating-point change as abnormal, matching the report's stated limitation. |

TC4 and TC5 detection delays average only detected assets; misses are reported separately. The two AI policies also produced pre-onset false positives in some fault cases, visible in the JSON. A single scenario's result is not a confidence interval or a hardware validation. Do not compare these pooled 30-seed counts directly to a single 30-asset published cohort as if they were the same sample.

The historical outputs above did not record whether every injected TC3 spike was individually flagged. New runs now include injected/observed/flagged counters; see the separate [seed-31 diagnostic](../project-status/VERIFICATION.md). This, the report's ambiguous TC2 cohort description, the TC4 threshold misses and the unknown original simulator and scoring code need review with the research team before making replication claims. The current static model should be evaluated separately against operating-mode changes before any real deployment.
