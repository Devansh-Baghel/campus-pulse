# Research specification and source review

Sources: `Capstone_Project_Report_AIoT_Campus_Infrastructure.pdf`, sections 3.3-3.4, 4.1, 4.3-4.6 and 5.2-6.3; `IEEE_Paper_AIoT_Campus_Infrastructure (1).pdf`, sections IV.C-F and V.A-C. Page references below use the report's printed page numbers, not PDF viewer offsets.

## Implemented requirements

| Requirement | Source | Implementation |
| --- | --- | --- |
| Five weighted standardized deviations; cap at z=6 | Report equations 4.1-4.3, table 4.2, pp.12-13; IEEE IV.C | `engine/health.py` |
| Weights temperature/current/voltage/vibration/power = .25/.25/.10/.30/.10 | Same | `AlgorithmConfig` |
| Display risk classes <.20, <.30, otherwise high | Report table 3.3, p.7; IEEE IV.C | Raw risk classes; no invented critical category |
| EWMA alpha=.3, reference risk=.35, interval 1-15 min | Report equations 4.4-4.5 and snippet 2, pp.12-14 | First smoothed risk = first raw risk; Python integer `round`, as in snippet 2 |
| IF: 100 trees, contamination .005, seed 0 | Report table 4.2 and snippet 3, pp.13-14 | Separate model per asset, trained only on calibration |
| Flag if H < .70 OR IF anomaly; require 3 consecutive observations | Same; IEEE IV.E | Clear streak on an unflagged observation |
| State-mirroring Digital Twin | Report 4.1, p.10; IEEE IV.F | Metadata, baseline, observation, explanation, latched alert, history |
| 20 assets, 8 faulty; 14 days including 24 h calibration | Report 4.6, table 4.4, p.16; IEEE table II | Offline `generate` defaults; API demo starts with zero injected faults |
| One-minute ground truth; no messages during calibration or at/after failure | Same | Shared immutable trajectory, policy-specific observed indices |
| Gradual severity = ((t-t0)/D)^1.5; onset days 3-10, duration 36-96 h | Same | Failure defined at t0+D; offline at that minute |
| At failure: +14 C, +35% current, +180% vibration; voltage unchanged | Same | Fault injection function |
| Fixed baseline: >70 C OR >11 A OR >4.5 mm/s, 1-min, same persistence | Same | `Policy.THRESHOLD` |
| Separate tuning/evaluation seeds | Same | CLI reserves 1000-1003; full evaluation uses 1-30 |

Occupancy is optional context, never a sixth model feature. The report explicitly says its proposed median filter is **not used in the simulation** (section 4.5, p.16); adding it to the reproduction would change the experiment. Report risk classes are provisional design choices.

## Explicit assumptions, not specified original code

The PDFs contain snippets, not the complete original experiment program or raw results. Exact numerical replication is not currently established. Version 0.1.0 makes these choices visible:

- Independent uniform +/-5% offsets for the four nominal channels: 55 C, 8 A, 230 V, 2 mm/s.
- A daily sinusoid with independent per-asset phase and amplitudes 2 C, .4 A, 0 V, .08 mm/s. The documents specify daily cycles but not their amplitudes or waveform.
- Independent Gaussian SDs .8 C, .15 A, 1.5 V, .1 mm/s, as documented. Power = current * voltage * .85; the fixed power factor is an assumption, not a validated AC load model.
- A shared transient event probability .0005/minute, +12 C and +3.5 mm/s; these amplitudes come from TC3. The main study does not fully specify transient amplitudes, correlation or calibration handling. Normal-operation transients are included in calibration.
- Baseline uses population SD (`ddof=0`). A constant channel rejects calibration rather than silently dividing by zero.
- Randomness uses NumPy `default_rng`; the original generator family, draw order and seed mapping are unspecified. Package versions are pinned in `uv.lock`.
- TC4 moderate severity = .6; TC5 severe severity = 1. A load change multiplies current/vibration by 1.15 and adds 2 C, with power recomputed. These load couplings are implementation choices.
- Fault schedule uses absolute simulation minutes, with onset uniform over [3*1440, 10*1440). Intervals are rounded as in the source snippet.
- One manually injected scenario per asset per API session. A fresh session is required for an independent scenario. The healthy scenario leaves the signal unchanged; it does not repair an injected fault.

## Alert lifecycle and scoring

The UI twin records one latched maintenance alert after a three-sample streak; it remains active until the session resets. This is a provisional product decision because the papers do not specify acknowledgement or recovery rules.

The research evaluator assesses **all qualifying observed sample times**, separately from that UI latch. A fault is a TP if any qualifying alert occurs after onset and strictly before failure; otherwise it is an FN. At most one FP is counted per asset-run if any alert occurs on a healthy asset or before onset. A faulty asset may contribute both a pre-onset FP and a later TP. Lead time uses the first qualifying post-onset alert. Clarify this interpretation against the original authors' code before claiming table-level replication: the papers do not fully specify whether the first alert permanently latches detection in their evaluation.

All policies use the same signal and calibration data. Vectorized IF prediction is pointwise and does not fit on future data; only selected observations advance the persistence streak and EWMA. Both fixed policies run until the same failure minute and therefore have identical message counts. Undefined ratios are JSON null. CLI output includes per-run metrics and lead-time samples; summaries now include 95% percentile confidence intervals from 2,000 deterministic bootstrap resamples of independent seed runs (bootstrap RNG seed 0). Counts are pooled within each resample before computing precision, recall, and F1; lead/delay means pool detections, and message metrics average seed runs. Fewer than two runs or undefined resampled ratios produce null intervals; valid-resample counts are reported. These intervals reflect simulated between-seed variability, not hardware uncertainty. Cross-run message and lead-time standard deviations are also reported.

## Six test cases and limits

The experiment runner supports separate TC1–TC6 cohorts: 30 assets per test except TC3 (15), distinct from the main study of 20. The report table describes TC2 as the 240 faults from the main experiment, despite the surrounding statement that each case uses 30 assets. This implementation instead creates a separate TC2 cohort with all 30 assets degrading; use the main-study results for the report table's 240-fault comparison. TC3 injects 180 one-minute spikes in addition to the simulator's random background spikes; the evaluator now additionally counts injected spikes, spikes observed at their exact minute, and observed spikes individually flagged before persistence. These event labels are evaluation-only and do not change detector inputs, sampling, or asset-level alert metrics. Background spikes are excluded from these event counters. Older stored results lack these counters and cannot establish individual-spike detection. TC4/TC5 assess delay after an abrupt step. TC6 is a non-fault load change, so its alerts count as false positives. The CLI evaluates the main study; the API and dashboard also run the scenario suite. Results are computed simulations, not published reference values.

The published 82.9% saving and 51.3 h warning are reference findings, not application KPIs. Do not tune evaluation seeds to force matching numbers. Recover the original source code/datasets if exact reproduction is required. Preserve the static baseline limitation before adding operating-mode learning as a separately evaluated enhancement.

No claims of remaining useful life, physical energy savings, measured hardware latency, sensor calibration accuracy or automatic equipment control are supported by this software run.

## Resume provenance

New API and scenario-runner outputs include engine source hashes and relevant dependency versions. Resume requires matching fingerprints, algorithm configuration, and unique expected seed/case units. The CLI also requires identical ordered seeds. Legacy checkpoints without provenance cannot be safely resumed. Archive manifests describe the environment at archive time; the embedded result provenance describes computation time.

## PC and touchscreen board asset labels

The campus assets now alternate between PCs and touchscreen boards, with names such as PC 001 and Touchscreen Board 002. This is a metadata and presentation change: seeded signals, five sensor channels, fault amplitudes, scoring, and sampling remain unchanged. The inherited electrical and vibration model is a synthetic research/demo model, not a calibrated model of a PC or touchscreen board. Device-specific telemetry, units, baselines, and fault validation require separate work before hardware use.

Migration 0003 renames saved asset IDs and default names across checkpoints, Twin state, readings, alerts, and monitoring-event payloads. Maintenance notes, custom asset names, numeric readings, and historical experiment outputs are preserved. Previous research outputs remain historical evidence; their labels do not imply PC or touchscreen hardware validation. Engine provenance changes intentionally prevent resuming old research jobs across this engine revision.
