from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import IsolationForest

from engine.contracts import AlgorithmConfig, FEATURES, HealthState


@dataclass(frozen=True)
class Baseline:
    mean: np.ndarray
    sd: np.ndarray

    @classmethod
    def fit(cls, samples: np.ndarray) -> "Baseline":
        samples = np.asarray(samples, dtype=float)
        if samples.ndim != 2 or samples.shape[1] != 5 or len(samples) < 2:
            raise ValueError("calibration requires an (n, 5) matrix, n >= 2")
        if not np.isfinite(samples).all():
            raise ValueError("calibration contains non-finite readings")
        sd = samples.std(axis=0, ddof=0)
        if np.any(sd < 1e-9):
            raise ValueError("constant calibration channel; inspect sensor or training data")
        return cls(samples.mean(axis=0), sd)


def scores(samples: np.ndarray, baseline: Baseline, config: AlgorithmConfig):
    z = (np.asarray(samples) - baseline.mean) / baseline.sd
    contributions = np.asarray(config.weights) * np.minimum(1, np.abs(z) / config.z_max)
    return np.clip(1 - contributions.sum(axis=-1), 0, 1), contributions


def next_interval(risk: float, previous: float | None, config: AlgorithmConfig) -> tuple[int, float]:
    smooth = risk if previous is None else config.alpha * risk + (1 - config.alpha) * previous
    interval = round(config.max_interval_minutes - (
        config.max_interval_minutes - config.min_interval_minutes
    ) * min(1, smooth / config.reference_risk))
    return max(config.min_interval_minutes, min(config.max_interval_minutes, interval)), smooth


class Monitor:
    """One calibrated asset; only observed samples may advance detector state."""

    def __init__(self, samples: np.ndarray, config: AlgorithmConfig | None = None):
        self.config = config or AlgorithmConfig()
        self.baseline = Baseline.fit(samples)
        self.model = IsolationForest(
            n_estimators=self.config.estimators,
            contamination=self.config.contamination,
            random_state=self.config.model_seed,
        ).fit(samples)
        self.smoothed_risk = None
        self.streak = 0
        self.alert_active = False

    def process(self, sample: np.ndarray) -> HealthState:
        health, contributions = scores(sample, self.baseline, self.config)
        anomaly = bool(self.model.predict(np.asarray(sample).reshape(1, -1))[0] == -1)
        return self.update(float(health), contributions, anomaly)

    def update(self, health: float, contributions: np.ndarray, anomaly: bool) -> HealthState:
        """Also used by offline evaluation after vectorized, pointwise inference."""
        c = self.config
        risk = 1 - health
        interval, self.smoothed_risk = next_interval(risk, self.smoothed_risk, c)
        flagged = health < c.health_alert or anomaly
        self.streak = self.streak + 1 if flagged else 0
        raised = self.streak >= c.persistence and not self.alert_active
        self.alert_active |= raised
        return HealthState(
            health=health, risk=risk,
            risk_class="low" if risk < 0.2 else "medium" if risk < 0.3 else "high",
            smoothed_risk=self.smoothed_risk,
            interval_minutes=max(c.min_interval_minutes, min(c.max_interval_minutes, interval)),
            contributions=dict(zip(FEATURES, map(float, contributions))),
            isolation_anomaly=anomaly, flagged=flagged, flagged_streak=self.streak,
            alert_active=self.alert_active, alert_raised=raised,
        )
