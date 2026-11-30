import json
import time
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.checkpoints import new_result
from engine.evaluation import Metrics, Policy, confidence_intervals
from services.api.app import experiments
from services.api.app.main import create_app

spec = importlib.util.spec_from_file_location('run_scenarios', Path(__file__).parents[1] / 'scripts/run_scenarios.py')
run_scenarios = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_scenarios)


def reports():
    return {p.value: {**Metrics(p.value).report(), 'communication_reduction_percent': 0.0} for p in Policy}


def test_reopen_session_preserves_history_and_active_selection_on_restart(tmp_path):
    url = f"sqlite:///{tmp_path / 'sessions.db'}"
    with TestClient(create_app(url)) as c:
        first = c.post('/api/v1/simulation', json={'assets': 1, 'seed': 9}).json()['session_id']
        c.post('/api/v1/simulation/advance', json={'minutes': 60})
        history = c.get('/api/v1/assets/pc-001/history').json()
        second = c.post('/api/v1/simulation', json={'assets': 2, 'seed': 4}).json()['session_id']
        response = c.post(f'/api/v1/sessions/{first}/activate')
        assert response.status_code == 200
        assert response.json()['minute'] == 1500
        assert response.json()['running'] is False
        assert c.get('/api/v1/assets/pc-001/history').json() == history
        assert c.post('/api/v1/sessions/missing/activate').status_code == 404
        assert c.get('/api/v1/simulation').json()['session_id'] == first
        assert len(c.get('/api/v1/sessions').json()) == 2
    with TestClient(create_app(url)) as c:
        assert c.get('/api/v1/simulation').json()['session_id'] == first
        assert c.post(f'/api/v1/sessions/{second}/activate').json()['minute'] == 1440


def test_resume_job_skips_completed_units_and_rejects_incompatible(tmp_path, monkeypatch):
    evaluated = []
    monkeypatch.setattr(experiments, 'generate', lambda seed: seed)
    def fake_evaluate(seed, cancelled):
        evaluated.append(seed)
        return reports()
    monkeypatch.setattr(experiments, 'evaluate', fake_evaluate)
    with TestClient(create_app(f"sqlite:///{tmp_path / 'resume.db'}")) as c:
        repo = c.app.state.repo
        key = repo.create_experiment({'kind': 'study', 'seeds': [1, 2]}, 2)
        result = new_result()
        result['runs'] = [{'seed': 1, 'case': 'study', 'results': reports()}]
        repo.update_experiment(key, status='interrupted', progress=1, result=result)
        assert c.post(f'/api/v1/experiments/{key}/resume').status_code == 202
        deadline = time.monotonic() + 10
        while True:
            job = c.get(f'/api/v1/experiments/{key}').json()
            if job['status'] == 'completed':
                break
            assert time.monotonic() < deadline, job
            time.sleep(.02)
        assert evaluated == [2]
        assert job['progress'] == 2
        assert [r['seed'] for r in job['result']['runs']] == [1, 2]
        assert c.post(f'/api/v1/experiments/{key}/resume').status_code == 409
        result['provenance'] = {}
        repo.update_experiment(key, status='interrupted', result=result)
        assert c.post(f'/api/v1/experiments/{key}/resume').status_code == 409
        assert c.post('/api/v1/experiments/missing/resume').status_code == 404


def test_scenario_resume_after_interruption_and_guards(tmp_path, monkeypatch):
    output = tmp_path / 'scenarios.json'
    monkeypatch.setattr(run_scenarios, 'cohort', lambda case, seed: case)
    seen = []
    def evaluate(case):
        if case == 'TC3':
            raise InterruptedError()
        seen.append(case)
        return reports()
    monkeypatch.setattr(run_scenarios, 'evaluate', evaluate)
    args = ['--seeds', '31', '--output', str(output)]
    with pytest.raises(InterruptedError):
        run_scenarios.main(args)
    before = output.read_bytes()
    assert len(json.loads(before)['runs']) == 2
    with pytest.raises(SystemExit):
        run_scenarios.main(args)
    with pytest.raises(SystemExit):
        run_scenarios.main(['--seeds', '32', '--output', str(output), '--resume'])
    assert output.read_bytes() == before
    def finish(case):
        seen.append(case)
        return reports()
    monkeypatch.setattr(run_scenarios, 'evaluate', finish)
    run_scenarios.main(args + ['--resume'])
    assert seen == list(run_scenarios.SCENARIOS)
    assert len(json.loads(output.read_text())['runs']) == 6
    run_scenarios.main(args + ['--resume'])
    assert len(seen) == 6


def test_cluster_intervals_are_reproducible_and_handle_undefined_metrics():
    a = {**Metrics('test', true_positives=2, messages=100).report(), 'communication_reduction_percent': 10}
    b = {**Metrics('test', false_negatives=2, messages=200).report(), 'communication_reduction_percent': 20}
    ci = confidence_intervals([a, b])
    assert ci == confidence_intervals([a, b])
    assert ci['metrics']['recall']['lower'] == 0
    assert ci['metrics']['recall']['upper'] == 1
    assert ci['metrics']['mean_messages']['lower'] == 100
    assert ci['metrics']['mean_messages']['upper'] == 200
    assert ci['metrics']['mean_lead_hours'] is None
    assert all(v is None for v in confidence_intervals([a])['metrics'].values())
