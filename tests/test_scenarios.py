from engine.scenarios import cohort
from engine.simulator import Scenario


def test_scenario_cohort_sizes_and_ground_truth():
    for case in ('TC1', 'TC2', 'TC3', 'TC4', 'TC5', 'TC6'):
        signals = cohort(case, 31)
        assert len(signals) == (15 if case == 'TC3' else 30)
        if case == 'TC2':
            assert all(s.fault and s.fault.scenario == Scenario.GRADUAL for s in signals)


def test_spike_labels_only_score_observed_events():
    from engine.evaluation import Policy, evaluate
    from engine.simulator import Fault, apply_fault, generate
    signal = generate(31, assets=1, faulty=0, horizon=1460)[0]
    apply_fault(signal.values, Fault(Scenario.TRANSIENT, 1440))
    apply_fault(signal.values, Fault(Scenario.TRANSIENT, 1441))
    unlabeled = evaluate([signal])
    signal.injected_spike_minutes = [1440, 1441]
    labeled = evaluate([signal])
    for policy in Policy:
        assert labeled[policy]['injected_spikes'] == 2
        assert 0 <= labeled[policy]['flagged_spikes'] <= labeled[policy]['observed_spikes'] <= 2
        for key in ('messages', 'true_positives', 'false_positives', 'false_negatives'):
            assert labeled[policy][key] == unlabeled[policy][key]
    assert labeled[Policy.THRESHOLD]['observed_spikes'] == 2
    assert labeled[Policy.THRESHOLD]['flagged_spikes'] == 2
    assert len(cohort('TC3', 31)[0].injected_spike_minutes) == 12
