import numpy as np
import pytest

from engine.contracts import AlgorithmConfig
from engine.evaluation import Metrics, Policy, benchmark, count_outcome, evaluate
from engine.simulator import CALIBRATION_MINUTES, Fault, Scenario, generate


def test_message_accounting_excludes_calibration_and_failure_and_does_not_mutate():
    signal = generate(8, assets=1, faulty=0, horizon=1500)[0]
    signal.fault = Fault(Scenario.GRADUAL, 1450, 20)
    original = signal.values.copy()
    result = evaluate([signal])
    assert result[Policy.THRESHOLD]["messages"] == 30
    assert result[Policy.FIXED_AI]["messages"] == 30
    assert 0 < result[Policy.ADAPTIVE]["messages"] <= 30
    np.testing.assert_array_equal(signal.values, original)


def test_pre_onset_false_alarm_does_not_hide_later_detection():
    signal = generate(8, assets=1, faulty=0, horizon=1600)[0]
    signal.fault = Fault(Scenario.GRADUAL, 1480, 60)
    metrics = Metrics("test")
    count_outcome(metrics, signal, [1450, 1500])
    assert metrics.true_positives == 1
    assert metrics.false_positives == 1
    assert metrics.false_negatives == 0
    assert metrics.lead_times_hours == [pytest.approx(40 / 60)]
    missed = Metrics("test")
    count_outcome(missed, signal, [1450, 1540])
    assert missed.false_negatives == 1  # at failure is too late


def test_undefined_metrics_are_null_and_tuning_seeds_are_reserved():
    assert Metrics("empty").report()["precision"] is None
    with pytest.raises(ValueError, match="tuning"):
        benchmark([1000])


def test_online_and_offline_adaptive_scheduling_agree():
    from engine.pipeline import Twin

    signal = generate(22, assets=1, faulty=0, horizon=1560)[0]
    config = AlgorithmConfig()
    twin = Twin(signal.asset, signal.values[:1440], config)
    minute = CALIBRATION_MINUTES
    count = 0
    while minute < len(signal.values):
        observation = twin.ingest(signal.telemetry(minute))
        count += 1
        minute += observation.state.interval_minutes
    assert evaluate([signal], config)[Policy.ADAPTIVE]["messages"] == count
