from collections import deque

import numpy as np

from engine.contracts import Alert, AlgorithmConfig, Asset, FEATURES, Observation, Telemetry
from engine.health import Monitor


class Twin:
    def __init__(self, asset: Asset, calibration: np.ndarray, config: AlgorithmConfig):
        self.asset = asset
        self.monitor = Monitor(calibration, config)
        self.history: deque[Observation] = deque(maxlen=2000)
        self.alerts: list[Alert] = []

    def ingest(self, telemetry: Telemetry) -> Observation:
        if telemetry.asset_id != self.asset.id:
            raise ValueError("telemetry asset does not match twin")
        if self.history and telemetry.timestamp <= self.history[-1].telemetry.timestamp:
            raise ValueError("duplicate or out-of-order timestamp")
        state = self.monitor.process(telemetry.readings.vector())
        observation = Observation(telemetry=telemetry, state=state)
        self.history.append(observation)
        if state.alert_raised:
            self.alerts.append(Alert(
                id=f"{self.asset.id}-{len(self.alerts) + 1}", asset_id=self.asset.id,
                timestamp=telemetry.timestamp, health=state.health,
                reason="Three consecutive flagged observations" if self.monitor.config.persistence == 3
                else f"{self.monitor.config.persistence} consecutive flagged observations",
            ))
        return observation

    def snapshot(self) -> dict:
        baseline = self.monitor.baseline
        return {
            "asset": self.asset.model_dump(),
            "calibration": {name: {"mean": float(baseline.mean[i]), "sd": float(baseline.sd[i])}
                            for i, name in enumerate(FEATURES)},
            "latest": self.history[-1].model_dump(mode="json") if self.history else None,
            "alert_active": self.monitor.alert_active,
            "retained_observations": len(self.history),
        }
