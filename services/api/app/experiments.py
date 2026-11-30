from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock

from engine.checkpoints import completed_units, new_result
from engine.evaluation import evaluate, summarize
from engine.scenarios import SCENARIOS, cohort
from engine.simulator import generate


class ExperimentRunner:
    def __init__(self, repository):
        self.repo = repository
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="experiments")
        self.lock = Lock()
        self.active_id = None
        self.cancel_event = Event()

    def start(self, request: dict):
        with self.lock:
            if self.active_id is not None:
                raise ValueError("An experiment is already running; cancel it or wait for completion")
            total = len(request["seeds"]) * (6 if request["kind"] == "scenarios" else 1)
            key = self.repo.create_experiment(request, total)
            self.active_id = key
            self.cancel_event.clear()
            self.pool.submit(self.run, key, request)
            return key

    def resume(self, key):
        with self.lock:
            if self.active_id is not None:
                raise ValueError("An experiment is already running")
            jobs = self.repo.experiments(key)
            if not jobs:
                raise KeyError("Experiment not found")
            job = jobs[0]
            if job['status'] not in ('interrupted', 'cancelled', 'failed'):
                raise ValueError("Only interrupted, cancelled or failed experiments can resume")
            request = job['request']
            cases = list(SCENARIOS) if request['kind'] == 'scenarios' else ['study']
            result = job['result'] or new_result()
            completed_units(result, request['seeds'], cases)
            self.repo.update_experiment(key, status='queued', error=None)
            self.active_id = key
            self.cancel_event.clear()
            self.pool.submit(self.run, key, request, result)
            return key

    def run(self, key, request, result=None):
        result = result if result is not None else new_result()
        try:
            self.repo.update_experiment(key, status="running")
            cases = list(SCENARIOS) if request["kind"] == "scenarios" else ["study"]
            completed = completed_units(result, request['seeds'], cases)
            for seed in request["seeds"]:
                for case in cases:
                    if (seed, case) in completed:
                        continue
                    if self.cancel_event.is_set():
                        raise InterruptedError()
                    signals = generate(seed) if case == "study" else cohort(case, seed)
                    computed = evaluate(signals, cancelled=self.cancel_event.is_set)
                    result["runs"].append({"seed": seed, "case": case, "results": computed})
                    for name in cases:
                        complete = [r["results"] for r in result["runs"] if r["case"] == name]
                        if complete:
                            result["summary"][name] = summarize(complete)
                    self.repo.update_experiment(key, progress=len(result["runs"]), result=result)
            self.repo.update_experiment(key, status="cancelled" if self.cancel_event.is_set() else "completed", result=result)
        except InterruptedError:
            self.repo.update_experiment(key, status="cancelled", result=result)
        except Exception as exc:
            self.repo.update_experiment(key, status="failed", error=str(exc)[:1000], result=result)
        finally:
            with self.lock:
                self.active_id = None

    def cancel(self, key: str):
        with self.lock:
            if self.active_id != key:
                raise ValueError("Experiment is not running in this process")
            self.cancel_event.set()

    def close(self):
        self.cancel_event.set()
        self.pool.shutdown(wait=True, cancel_futures=True)
