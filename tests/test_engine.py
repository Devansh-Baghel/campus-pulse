from datetime import datetime, timezone

import numpy as np
import pytest
from pydantic import ValidationError

from engine.contracts import AlgorithmConfig, Readings, Telemetry
from engine.health import Baseline, Monitor, next_interval, scores
from engine.pipeline import Twin
from engine.simulator import CALIBRATION_MINUTES, Fault, Scenario, apply_fault, generate


@pytest.fixture(scope="module")
def signal():
    return generate(seed=12, assets=1, faulty=0)[0]


def test_health_known_deviations_and_saturation():
    baseline = Baseline(np.array([55, 8, 230, 2, 1500]), np.ones(5))
    config = AlgorithmConfig()
    h, contributions = scores(baseline.mean + np.array([6, 0, 0, 3, 0]), baseline, config)
    assert h == pytest.approx(0.6)  # full temperature weight + half vibration weight
    assert contributions.sum() == pytest.approx(0.4)
    assert scores(baseline.mean, baseline, config)[0] == 1
    assert scores(baseline.mean + 100, baseline, config)[0] == pytest.approx(0)


def test_sampling_initialization_smoothing_and_bounds():
    config = AlgorithmConfig()
    assert next_interval(0, None, config) == (15, 0)
    assert next_interval(1, None, config) == (1, 1)
    interval, smooth = next_interval(0.4, 0.1, config)
    assert smooth == pytest.approx(0.19)
    assert interval == 7


def test_single_spike_does_not_alert_and_persistence_is_per_asset(signal):
    a = Monitor(signal.values[:1440])
    b = Monitor(signal.values[:1440])
    normal = np.zeros(5)
    assert not a.update(0.1, normal, True).alert_raised
    assert not a.update(0.9, normal, False).alert_raised
    assert a.streak == 0
    assert b.streak == 0
    states = [a.update(0.6, normal, False) for _ in range(3)]
    assert [s.alert_raised for s in states] == [False, False, True]
    assert not a.update(0.6, normal, False).alert_raised


def test_isolation_forest_is_trained_on_calibration_and_detects_extreme(signal):
    monitor = Monitor(signal.values[:1440])
    assert monitor.model.n_estimators == 100
    assert monitor.model.contamination == 0.005
    extreme = monitor.baseline.mean + monitor.baseline.sd * 20
    result = monitor.process(extreme)
    assert result.isolation_anomaly
    assert result.flagged
    np.testing.assert_allclose(monitor.baseline.mean, signal.values[:1440].mean(axis=0))


def test_constant_channel_calibration_is_rejected():
    with pytest.raises(ValueError, match="constant"):
        Baseline.fit(np.ones((1440, 5)))


def test_telemetry_rejects_nan_naive_time_and_extra_fields(signal):
    body = signal.telemetry(1440).model_dump()
    with pytest.raises(ValidationError):
        Telemetry(**{**body, "timestamp": datetime(2026, 1, 1)})
    with pytest.raises(ValidationError):
        Readings(temperature_c=float("nan"), current_a=8, voltage_v=230, vibration_mm_s=2, power_w=1500)
    with pytest.raises(ValidationError):
        Telemetry(**{**body, "fault_label": True})


def test_twin_rejects_duplicate_and_keeps_occupancy_out_of_model(signal):
    twin = Twin(signal.asset, signal.values[:1440], AlgorithmConfig())
    first = signal.telemetry(1440)
    result = twin.ingest(first)
    assert len(result.state.contributions) == 5
    assert len(first.readings.vector()) == 5
    assert result.telemetry.timestamp.tzinfo == timezone.utc
    with pytest.raises(ValueError, match="duplicate"):
        twin.ingest(first)
    assert len(twin.history) == 1


@pytest.mark.parametrize("scenario", list(Scenario))
def test_all_scenarios_preserve_calibration_and_voltage(scenario, signal):
    values = signal.values.copy()
    original = values.copy()
    apply_fault(values, Fault(scenario, CALIBRATION_MINUTES, 60))
    np.testing.assert_array_equal(values[:1440], original[:1440])
    np.testing.assert_array_equal(values[:, 2], original[:, 2])
    if scenario == Scenario.TRANSIENT:
        np.testing.assert_array_equal(values[1441:], original[1441:])
    elif scenario != Scenario.HEALTHY:
        assert not np.array_equal(values[1440:], original[1440:])


def test_generator_reproducibility_and_fault_count():
    a = generate(5)
    b = generate(5)
    assert sum(s.fault is not None for s in a) == 8
    assert len(a) == 20
    for left, right in zip(a, b):
        np.testing.assert_array_equal(left.values, right.values)
        assert left.fault == right.fault
        if left.fault:
            assert left.fault.onset >= 3 * 1440
            assert left.offline_at <= 14 * 1440
