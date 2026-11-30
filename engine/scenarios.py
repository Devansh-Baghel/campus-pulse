"""Report-sized TC1-TC6 cohorts. Outcomes are computed, never expected constants."""
import numpy as np

from engine.simulator import CALIBRATION_MINUTES, HORIZON_MINUTES, Fault, Scenario, apply_fault, generate

SCENARIOS = {
    "TC1": "Healthy operation", "TC2": "Gradual degradation", "TC3": "Single transient spikes",
    "TC4": "Moderate abrupt faults", "TC5": "Severe abrupt faults", "TC6": "Permanent 15% load increase",
}


def cohort(case: str, seed: int):
    if case not in SCENARIOS:
        raise ValueError("Unknown test case")
    if case == "TC2":
        # This cohort tests gradual degradation on all 30 assets; the separate
        # main study retains its 20-asset, eight-fault composition.
        return generate(seed, assets=30, faulty=30)
    count = 15 if case == "TC3" else 30
    signals = generate(seed, count, faulty=0)
    rng = np.random.default_rng(seed + 10000)
    if case == "TC1":
        return signals
    for signal in signals:
        if case == "TC3":
            # Exactly 12 injected one-minute events per asset, >= 60 min apart.
            bins = np.linspace(CALIBRATION_MINUTES, HORIZON_MINUTES - 60, 13).astype(int)
            for start, end in zip(bins[:-1], bins[1:]):
                onset = int(rng.integers(start, end - 60))
                apply_fault(signal.values, Fault(Scenario.TRANSIENT, onset))
                signal.injected_spike_minutes.append(onset)
        else:
            kind = {"TC4": Scenario.MODERATE, "TC5": Scenario.SEVERE, "TC6": Scenario.LOAD}[case]
            signal.fault = Fault(kind, int(rng.integers(3 * 1440, 10 * 1440)))
            apply_fault(signal.values, signal.fault)
    return signals
