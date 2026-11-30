from engine.scenarios import cohort
from engine.simulator import Scenario


def test_scenario_cohort_sizes_and_ground_truth():
    for case in ('TC1', 'TC2', 'TC3', 'TC4', 'TC5', 'TC6'):
        signals = cohort(case, 31)
        assert len(signals) == (15 if case == 'TC3' else 30)
        if case == 'TC2':
            assert all(s.fault and s.fault.scenario == Scenario.GRADUAL for s in signals)
