"""Compare policies over identical immutable signals; no training on evaluation data."""
from dataclasses import asdict, dataclass, field
from enum import StrEnum

import numpy as np

from engine.contracts import AlgorithmConfig
from engine.health import Monitor, next_interval, scores
from engine.simulator import AssetSignal, CALIBRATION_MINUTES, Scenario, generate


class Policy(StrEnum):
    THRESHOLD = "fixed_threshold"
    FIXED_AI = "health_if_fixed"
    ADAPTIVE = "health_if_adaptive"


@dataclass
class Metrics:
    policy: str
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    messages: int = 0
    lead_times_hours: list[float] = field(default_factory=list)
    detection_delays_minutes: list[float] = field(default_factory=list)

    def report(self) -> dict:
        tp, fp, fn = self.true_positives, self.false_positives, self.false_negatives
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        result = asdict(self)
        result.update(
            precision=precision, recall=recall,
            f1=(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None),
            mean_lead_hours=float(np.mean(self.lead_times_hours)) if self.lead_times_hours else None,
            median_lead_hours=float(np.median(self.lead_times_hours)) if self.lead_times_hours else None,
            mean_detection_delay_minutes=float(np.mean(self.detection_delays_minutes)) if self.detection_delays_minutes else None,
        )
        return result


def count_outcome(metrics: Metrics, signal: AssetSignal, alert_minutes: list[int]):
    """Asset-level false alarms; a pre-onset alert does not suppress later true detection."""
    fault = signal.fault
    is_fault = fault is not None and fault.scenario in (Scenario.GRADUAL, Scenario.MODERATE, Scenario.SEVERE)
    if not is_fault:
        metrics.false_positives += bool(alert_minutes)
        return
    end = signal.offline_at
    valid = [t for t in alert_minutes if fault.onset <= t < end]
    metrics.false_positives += any(t < fault.onset for t in alert_minutes)
    if valid:
        metrics.true_positives += 1
        metrics.detection_delays_minutes.append(valid[0] - fault.onset)
        if fault.failure is not None:
            metrics.lead_times_hours.append((fault.failure - valid[0]) / 60)
    else:
        metrics.false_negatives += 1


def evaluate(signals: list[AssetSignal], config: AlgorithmConfig | None = None, cancelled=None) -> dict:
    config = config or AlgorithmConfig()
    totals = {policy: Metrics(policy.value) for policy in Policy}
    for signal in signals:
        if cancelled and cancelled():
            raise InterruptedError("Experiment cancelled")
        calibration = signal.values[:CALIBRATION_MINUTES]
        trained = Monitor(calibration, config)
        stop = signal.offline_at
        samples = signal.values[CALIBRATION_MINUTES:stop]
        health, _ = scores(samples, trained.baseline, config)
        # Independent pointwise inference can be batched without observing future values.
        anomalies = trained.model.predict(samples) == -1
        threshold_flags = (samples[:, 0] > 70) | (samples[:, 1] > 11) | (samples[:, 3] > 4.5)
        for policy, metrics in totals.items():
            alerts = []
            streak = 0
            smooth = None
            offset = 0
            while offset < len(samples):
                metrics.messages += 1
                flagged = bool(threshold_flags[offset]) if policy == Policy.THRESHOLD else (
                    health[offset] < config.health_alert or bool(anomalies[offset])
                )
                streak = streak + 1 if flagged else 0
                # Count all qualifying sample times for scoring. UI alert latching is separate.
                if streak >= config.persistence:
                    alerts.append(CALIBRATION_MINUTES + offset)
                interval = 1
                if policy == Policy.ADAPTIVE:
                    risk = 1 - float(health[offset])
                    interval, smooth = next_interval(risk, smooth, config)
                offset += interval
            count_outcome(metrics, signal, alerts)
    result = {p.value: m.report() for p, m in totals.items()}
    baseline_messages = totals[Policy.THRESHOLD].messages
    for report in result.values():
        report["communication_reduction_percent"] = (
            100 * (1 - report["messages"] / baseline_messages) if baseline_messages else None
        )
    return result


def benchmark(seeds: list[int]) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("provide nonempty, unique evaluation seeds")
    if any(seed in range(1000, 1004) for seed in seeds):
        raise ValueError("seeds 1000-1003 are reserved for tuning")
    if any(seed < 0 or seed > 2**32 - 1 for seed in seeds):
        raise ValueError("seeds must be between 0 and 2^32-1")
    runs = [{"seed": seed, "results": evaluate(generate(seed))} for seed in seeds]
    return {
        "kind": "computed_simulation", "simulator_version": "0.1.0",
        "exact_paper_reproduction": False,
        "note": "Signal assumptions differ where the PDFs omit implementation details; see docs/research-spec.md.",
        "algorithm": AlgorithmConfig().model_dump(), "runs": runs, "summary": summarize([r["results"] for r in runs]),
    }


def summarize(results: list[dict]) -> dict:
    """Pooled detection metrics, pooled lead times and per-run message statistics."""
    summary = {}
    for policy in Policy:
        pooled = Metrics(policy.value)
        reports = [r[policy.value] for r in results]
        for report in reports:
            for name in ("true_positives", "false_positives", "false_negatives", "messages"):
                setattr(pooled, name, getattr(pooled, name) + report[name])
            pooled.lead_times_hours.extend(report["lead_times_hours"])
            pooled.detection_delays_minutes.extend(report.get("detection_delays_minutes", []))
        value = pooled.report()
        messages = [r["messages"] for r in reports]
        savings = [r["communication_reduction_percent"] for r in reports]
        value.update(runs=len(reports), mean_messages=float(np.mean(messages)),
                     sd_messages=float(np.std(messages, ddof=1)) if len(messages) > 1 else None,
                     communication_reduction_percent=float(np.mean(savings)),
                     sd_communication_reduction=float(np.std(savings, ddof=1)) if len(savings) > 1 else None,
                     sd_lead_hours=float(np.std(pooled.lead_times_hours, ddof=1)) if len(pooled.lead_times_hours) > 1 else None)
        summary[policy.value] = value
    return summary
