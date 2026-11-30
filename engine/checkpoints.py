"""Compatibility guards for resuming computed experiment units."""
import hashlib
from importlib.metadata import version
from pathlib import Path

from engine.contracts import AlgorithmConfig
from engine.evaluation import Policy


def provenance():
    root = Path(__file__).parent
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob('*.py'))}
    return {"engine_sha256": files,
            "packages": {name: version(name) for name in ('numpy', 'scikit-learn', 'scipy')}}


def new_result():
    return {"kind": "computed_simulation", "simulator_version": "0.2.0",
            "exact_paper_reproduction": False, "provenance": provenance(),
            "algorithm": AlgorithmConfig().model_dump(mode="json"), "runs": [], "summary": {}}


def completed_units(result, seeds, cases):
    """Reject incompatible or malformed checkpoints instead of mixing experiments."""
    if (not isinstance(result, dict) or result.get('provenance') != provenance()
            or result.get('algorithm') != AlgorithmConfig().model_dump(mode='json')
            or result.get('kind') != 'computed_simulation'
            or result.get('exact_paper_reproduction') is not False):
        raise ValueError('Checkpoint is incompatible with this engine or environment; start a new run')
    expected = {(seed, case) for seed in seeds for case in cases}
    completed = set()
    try:
        for run in result['runs']:
            key = (run['seed'], run['case'])
            if key not in expected or key in completed:
                raise ValueError('Checkpoint contains duplicate or unexpected units')
            for policy in Policy:
                report = run['results'][policy.value]
                for field in ('true_positives', 'false_positives', 'false_negatives', 'messages'):
                    if type(report[field]) is not int or report[field] < 0:
                        raise ValueError('Invalid checkpoint counts')
                if not isinstance(report['lead_times_hours'], list):
                    raise ValueError('Invalid checkpoint lead times')
                report['communication_reduction_percent']
            completed.add(key)
    except (KeyError, TypeError) as exc:
        raise ValueError('Malformed experiment checkpoint') from exc
    return completed
