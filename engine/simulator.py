"""Seeded one-minute ground truth. See docs/research-spec.md for assumptions."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum

import numpy as np

from engine.contracts import Asset, Readings, Telemetry

CALIBRATION_MINUTES = 24 * 60
HORIZON_MINUTES = 14 * CALIBRATION_MINUTES
EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)


class Scenario(StrEnum):
    HEALTHY = "healthy"
    GRADUAL = "gradual"
    TRANSIENT = "transient"
    MODERATE = "moderate"
    SEVERE = "severe"
    LOAD = "load_increase"


@dataclass(frozen=True)
class Fault:
    scenario: Scenario
    onset: int
    duration: int = 72 * 60

    @property
    def failure(self) -> int | None:
        # Abrupt test cases measure detection delay, not early-warning lead time.
        return self.onset + self.duration if self.scenario == Scenario.GRADUAL else None


@dataclass
class AssetSignal:
    asset: Asset
    values: np.ndarray
    fault: Fault | None
    injected_spike_minutes: list[int] = field(default_factory=list)

    @property
    def offline_at(self) -> int:
        return min(len(self.values), self.fault.failure or len(self.values)) if self.fault else len(self.values)

    def telemetry(self, minute: int) -> Telemetry:
        return Telemetry(
            asset_id=self.asset.id, source="simulator", timestamp=EPOCH + timedelta(minutes=minute),
            readings=Readings(**dict(zip(
                ("temperature_c", "current_a", "voltage_v", "vibration_mm_s", "power_w"),
                map(float, self.values[minute]),
            )), occupied=8 <= (minute % 1440) // 60 < 18),
        )


def generate(seed: int = 1, assets: int = 20, faulty: int = 8,
             horizon: int = HORIZON_MINUTES) -> list[AssetSignal]:
    if not 0 <= faulty <= assets or horizon <= CALIBRATION_MINUTES:
        raise ValueError("invalid asset counts or horizon")
    rng = np.random.default_rng(seed)
    faulty_ids = set(rng.choice(assets, faulty, replace=False).tolist())
    signals = []
    t = np.arange(horizon)
    for index in range(assets):
        nominal = np.array([55, 8, 230, 2]) * rng.uniform(0.95, 1.05, 4)
        cycle = np.sin(2 * np.pi * t / 1440 + rng.uniform(0, 2 * np.pi))
        # Amplitudes and power factor are explicit implementation assumptions.
        values = nominal + cycle[:, None] * np.array([2, 0.4, 0, 0.08])
        values += rng.normal(size=(horizon, 4)) * np.array([0.8, 0.15, 1.5, 0.1])
        spikes = rng.random(horizon) < 5e-4
        values[spikes, 0] += 12
        values[spikes, 3] += 3.5
        values = np.column_stack([values, values[:, 1] * values[:, 2] * 0.85])
        fault = None
        if index in faulty_ids:
            fault = Fault(Scenario.GRADUAL, int(rng.uniform(3 * 1440, 10 * 1440)),
                          int(rng.uniform(36 * 60, 96 * 60)))
            apply_fault(values, fault)
        kind = "pc" if index % 2 == 0 else "touchscreen_board"
        label = "PC" if kind == "pc" else "Touchscreen Board"
        asset = Asset(id=f"{kind.replace('_', '-')}-{index + 1:03d}", name=f"{label} {index + 1:03d}",
                      equipment_type=kind, location=f"Block {chr(65 + index % 4)}")
        signals.append(AssetSignal(asset, values, fault))
    return signals


def apply_fault(values: np.ndarray, fault: Fault) -> None:
    if fault.onset < CALIBRATION_MINUTES or fault.onset >= len(values):
        raise ValueError("fault onset must be after calibration and within horizon")
    if fault.duration <= 0:
        raise ValueError("fault duration must be positive")
    tail = values[fault.onset:]
    if fault.scenario == Scenario.HEALTHY:
        return
    if fault.scenario == Scenario.LOAD:
        tail[:, 1] *= 1.15
        tail[:, 0] += 2
        tail[:, 3] *= 1.15
    elif fault.scenario == Scenario.TRANSIENT:
        tail[0, 0] += 12
        tail[0, 3] += 3.5
    else:
        severity = (np.minimum(1, np.arange(len(tail)) / fault.duration) ** 1.5
                    if fault.scenario == Scenario.GRADUAL else
                    np.full(len(tail), 0.6 if fault.scenario == Scenario.MODERATE else 1.0))
        tail[:, 0] += 14 * severity
        tail[:, 1] *= 1 + 0.35 * severity
        tail[:, 3] *= 1 + 1.8 * severity
    tail[:, 4] = tail[:, 1] * tail[:, 2] * 0.85
