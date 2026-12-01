"""Version 1 transport-neutral contracts. Sensor feature order is intentional."""
from datetime import datetime, timezone
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator

FEATURES = ("temperature_c", "current_a", "voltage_v", "vibration_mm_s", "power_w")


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)


class Readings(Contract):
    temperature_c: float
    current_a: float = Field(ge=0)
    voltage_v: float = Field(ge=0)
    vibration_mm_s: float = Field(ge=0)
    power_w: float = Field(ge=0)
    occupied: bool | None = None

    def vector(self) -> np.ndarray:
        return np.array([getattr(self, name) for name in FEATURES], dtype=float)


class Telemetry(Contract):
    schema_version: Literal[1] = 1
    asset_id: str = Field(min_length=1, max_length=80)
    timestamp: datetime
    source: Literal["simulator", "gateway"]
    readings: Readings

    @field_validator("timestamp")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)


class Asset(Contract):
    id: str
    name: str
    equipment_type: Literal["pc", "touchscreen_board"]
    location: str


class AlgorithmConfig(Contract):
    weights: tuple[float, float, float, float, float] = (0.25, 0.25, 0.10, 0.30, 0.10)
    z_max: float = Field(default=6, gt=0)
    alpha: float = Field(default=0.3, gt=0, le=1)
    reference_risk: float = Field(default=0.35, gt=0, le=1)
    health_alert: float = Field(default=0.70, ge=0, le=1)
    persistence: int = Field(default=3, ge=1)
    min_interval_minutes: int = Field(default=1, ge=1, le=15)
    max_interval_minutes: int = Field(default=15, ge=1, le=15)
    estimators: int = Field(default=100, ge=1)
    contamination: float = Field(default=0.005, gt=0, le=0.5)
    model_seed: int = 0

    @field_validator("weights")
    @classmethod
    def normalized_weights(cls, value):
        if any(w < 0 for w in value) or not np.isclose(sum(value), 1):
            raise ValueError("weights must be nonnegative and sum to one")
        return value

    def model_post_init(self, context):
        if self.min_interval_minutes > self.max_interval_minutes:
            raise ValueError("minimum interval exceeds maximum")


class HealthState(Contract):
    health: float
    risk: float
    risk_class: Literal["low", "medium", "high"]
    smoothed_risk: float
    interval_minutes: int
    contributions: dict[str, float]
    isolation_anomaly: bool
    flagged: bool
    flagged_streak: int
    alert_active: bool
    alert_raised: bool


class Observation(Contract):
    telemetry: Telemetry
    state: HealthState


class Alert(Contract):
    id: str
    asset_id: str
    timestamp: datetime
    health: float
    reason: str


class ChannelBaseline(Contract):
    mean: float
    sd: float


class TwinSnapshot(Contract):
    asset: Asset
    calibration: dict[str, ChannelBaseline]
    latest: Observation | None
    alert_active: bool
    retained_observations: int
