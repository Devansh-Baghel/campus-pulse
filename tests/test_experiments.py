import time

from fastapi.testclient import TestClient

from services.api.app.main import create_app
from services.api.app.repository import Repository


def test_experiment_job_completes_and_exports_computed_results(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'jobs.db'}")) as client:
        rejected = client.post('/api/v1/experiments', json={'kind': 'scenarios', 'seeds': [1]})
        assert rejected.status_code == 409
        response = client.post('/api/v1/experiments', json={'kind': 'study', 'seeds': [1]})
        assert response.status_code == 202
        job_id = response.json()['id']
        deadline = time.monotonic() + 120
        while True:
            job = client.get(f'/api/v1/experiments/{job_id}').json()
            if job['status'] not in ('queued', 'running'):
                break
            assert time.monotonic() < deadline, 'experiment timed out'
            time.sleep(0.1)
        assert job['status'] == 'completed', job.get('error')
        assert job['progress'] == job['total'] == 1
        assert job['result']['exact_paper_reproduction'] is False
        assert len(job['result']['runs']) == 1
        assert set(job['result']['summary']['study']) == {'fixed_threshold', 'health_if_fixed', 'health_if_adaptive'}


def test_restart_marks_unfinished_jobs_interrupted_and_preserves_results(tmp_path):
    url = f"sqlite:///{tmp_path / 'jobs.db'}"
    repo = Repository(url)
    repo.migrate()
    key = repo.create_experiment({'kind': 'study', 'seeds': [1]}, 1)
    partial = {'runs': [{'seed': 1}], 'summary': {}}
    repo.update_experiment(key, status='running', result=partial)
    repo.engine.dispose()
    with TestClient(create_app(url)) as client:
        job = client.get(f'/api/v1/experiments/{key}').json()
        assert job['status'] == 'interrupted'
        assert job['result'] == partial


def test_cancel_running_experiment_preserves_completed_unit(tmp_path, monkeypatch):
    from threading import Event
    from engine.evaluation import Metrics, Policy
    from services.api.app import experiments

    second_unit_started, release = Event(), Event()
    count = 0
    monkeypatch.setattr(experiments, 'generate', lambda seed: seed)

    def evaluate_fake(signal, cancelled):
        nonlocal count
        count += 1
        if count == 2:
            second_unit_started.set()
            assert release.wait(10)
            if cancelled():
                raise InterruptedError()
        result = {policy.value: Metrics(policy.value).report() for policy in Policy}
        for report in result.values():
            report['communication_reduction_percent'] = 0.0
        return result

    monkeypatch.setattr(experiments, 'evaluate', evaluate_fake)
    with TestClient(create_app(f"sqlite:///{tmp_path / 'cancel.db'}")) as client:
        try:
            job_id = client.post('/api/v1/experiments', json={'kind': 'study', 'seeds': [1, 2]}).json()['id']
            assert second_unit_started.wait(10)
            assert client.post(f'/api/v1/experiments/{job_id}/cancel').status_code == 200
        finally:
            release.set()
        deadline = time.monotonic() + 10
        while True:
            job = client.get(f'/api/v1/experiments/{job_id}').json()
            if job['status'] == 'cancelled':
                break
            assert time.monotonic() < deadline
            time.sleep(0.05)
        assert job['progress'] == 1
        assert [run['seed'] for run in job['result']['runs']] == [1]
