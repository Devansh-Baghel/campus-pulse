import asyncio
import logging
from threading import RLock
from uuid import uuid4

from engine.contracts import AlgorithmConfig
from services.api.app.session import SimulationSession

logger = logging.getLogger(__name__)


class Controller:
    def __init__(self, repo):
        self.repo, self.lock = repo, RLock()
        self.session_id, self.simulation = repo.active()
        self.running, self.speed, self.revision, self.error = False, 10, 0, None

    def current(self):
        if self.simulation is None:
            raise ValueError("Create a simulation first")
        return self.simulation

    def commit(self, mutation):
        try:
            mutation()
            self.repo.save(self.session_id, self.simulation)
        except Exception:
            self.running = False
            self.session_id, self.simulation = self.repo.active()
            raise
        self.revision += 1

    def create(self, seed: int, assets: int, algorithm: AlgorithmConfig):
        with self.lock:
            new, key = SimulationSession(seed, assets, algorithm), str(uuid4())
            self.repo.save(key, new, new=True)
            self.session_id, self.simulation = key, new
            self.running, self.error = False, None
            self.revision += 1
            return self.status()

    def status(self):
        with self.lock:
            result = self.current().status()
            alerts = self.repo.alerts(self.session_id)
            return {**result, "session_id": self.session_id, "running": self.running, "speed": self.speed,
                    "revision": self.revision, "unresolved_alerts": sum(a["status"] != "resolved" for a in alerts),
                    "storage": self.repo.engine.dialect.name, "playback_error": self.error}

    def activate(self, session_id: str):
        with self.lock:
            simulation = self.repo.activate(session_id)
            self.session_id, self.simulation = session_id, simulation
            self.running, self.error = False, None
            self.revision += 1
            return self.status()

    def advance(self, minutes: int, playback=False):
        with self.lock:
            self.current()
            if self.running and not playback:
                raise ValueError("Pause playback before stepping time")
            self.commit(lambda: self.simulation.advance(minutes))
            if self.simulation.status()["completed"]:
                self.running = False
            return self.status()

    def inject(self, asset_id, scenario, duration):
        with self.lock:
            simulation = self.current()
            if asset_id not in simulation.twins:
                raise KeyError("Asset not found")
            if simulation.signals[asset_id].fault is not None:
                raise ValueError("One injected scenario per asset; create a new session for another scenario")
            self.commit(lambda: simulation.inject(asset_id, scenario, duration))
            return {"asset_id": asset_id, "scenario": scenario, "onset_minute": simulation.minute}

    def playback(self, running: bool, speed: int):
        with self.lock:
            if self.current().status()["completed"] and running:
                raise ValueError("Simulation is complete; create a new session")
            self.running, self.speed, self.error = running, speed, None
            self.revision += 1
            return self.status()

    def tick(self):
        with self.lock:
            if self.running:
                self.advance(self.speed, playback=True)

    async def loop(self):
        while True:
            await asyncio.sleep(1)
            try:
                await asyncio.to_thread(self.tick)
            except Exception:
                logger.exception("Playback paused after processing failure")
                with self.lock:
                    self.running = False
                    self.error = "Playback paused after a processing or storage error. Check the API log."
                    self.revision += 1
