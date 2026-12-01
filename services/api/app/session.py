from engine.contracts import AlgorithmConfig
from engine.pipeline import Twin
from engine.simulator import CALIBRATION_MINUTES, HORIZON_MINUTES, Fault, Scenario, apply_fault, generate


class SimulationSession:
    """Explicit virtual clock; paused between advance requests. Not a wall-clock worker."""

    def __init__(self, seed: int, assets: int, config: AlgorithmConfig):
        self.seed = seed
        self.config = config
        self.signals = {s.asset.id: s for s in generate(seed, assets, faulty=0)}
        self.twins = {key: Twin(signal.asset, signal.values[:CALIBRATION_MINUTES], config)
                      for key, signal in self.signals.items()}
        self.minute = CALIBRATION_MINUTES
        self.next_due = {key: self.minute for key in self.signals}
        self.messages = 0
        self.fixed_rate_opportunities = 0
        self.pending = []

    def advance(self, minutes: int) -> dict:
        stop = min(self.minute + minutes, HORIZON_MINUTES)
        while self.minute < stop:
            for key, signal in self.signals.items():
                if self.minute >= signal.offline_at:
                    continue
                self.fixed_rate_opportunities += 1
                if self.minute >= self.next_due[key]:
                    obs = self.twins[key].ingest(signal.telemetry(self.minute))
                    self.pending.append((self.minute, obs))
                    self.messages += 1
                    self.next_due[key] = self.minute + obs.state.interval_minutes
            self.minute += 1
        return self.status()

    def inject(self, asset_id: str, scenario: Scenario, duration: int):
        signal = self.signals[asset_id]
        if signal.fault is not None:
            raise ValueError("one injected scenario per asset; reset for an independent scenario")
        fault = Fault(scenario, self.minute, duration)
        apply_fault(signal.values, fault)
        signal.fault = fault

    def status(self) -> dict:
        return {
            "seed": self.seed, "minute": self.minute,
            "completed": self.minute >= HORIZON_MINUTES,
            "assets": len(self.twins), "messages": self.messages,
            "fixed_rate_opportunities": self.fixed_rate_opportunities,
            "communication_reduction_percent": (
                100 * (1 - self.messages / self.fixed_rate_opportunities)
                if self.fixed_rate_opportunities else None
            ),
            "active_alerts": sum(t.monitor.alert_active for t in self.twins.values()),
            "mode": "virtual_clock", "storage": "database",
            "algorithm": self.config.model_dump(),
        }

    def checkpoint(self) -> dict:
        return {
            "version": 1, "seed": self.seed, "assets": len(self.twins),
            "config": self.config.model_dump(mode="json"), "minute": self.minute,
            "next_due": self.next_due.copy(), "messages": self.messages,
            "fixed_rate_opportunities": self.fixed_rate_opportunities,
            "faults": {key: {"scenario": s.fault.scenario.value, "onset": s.fault.onset,
                              "duration": s.fault.duration}
                       for key, s in self.signals.items() if s.fault},
        }

    @classmethod
    def restore(cls, checkpoint: dict, twins: list[dict]) -> "SimulationSession":
        from engine.contracts import Alert, Asset, Observation

        if checkpoint["version"] != 1:
            raise ValueError("unsupported simulation checkpoint version")
        result = cls(checkpoint["seed"], checkpoint["assets"], AlgorithmConfig(**checkpoint["config"]))
        for key, raw in checkpoint["faults"].items():
            fault = Fault(Scenario(raw["scenario"]), raw["onset"], raw["duration"])
            apply_fault(result.signals[key].values, fault)
            result.signals[key].fault = fault
        for record in twins:
            target = result.twins[record["asset_id"]]
            target.asset = Asset(**record['snapshot']['asset'])
            result.signals[record['asset_id']].asset = target.asset
            state = record["runtime"]
            target.monitor.smoothed_risk = state["smoothed_risk"]
            target.monitor.streak = state["streak"]
            target.monitor.alert_active = state["alert_active"]
            target.alerts = [Alert(**a) for a in state["alerts"]]
            if record["snapshot"]["latest"]:
                target.history.append(Observation(**record["snapshot"]["latest"]))
        result.minute = checkpoint["minute"]
        result.next_due = checkpoint["next_due"]
        result.messages = checkpoint["messages"]
        result.fixed_rate_opportunities = checkpoint["fixed_rate_opportunities"]
        return result
