from typing import List, Dict

from models import AgentState


class Environment:
    def __init__(self):
        self.resources: float = 10000.0
        self.task_market: List[Dict[str, str]] = []
        self.economic_index: float = 1.0
        self.stability_index: float = 1.0

    def tick(self, agents: List[AgentState], tick: int):
        """Advance world state and return world events."""
        events = []

        # Mild cyclic economy to create changing opportunities.
        cycle = (tick % 6) / 10.0
        self.economic_index = 0.8 + cycle

        for a in agents:
            if a.alive:
                a.needs.food = max(0.0, a.needs.food - 5.0)
                a.needs.social = max(0.0, a.needs.social - 2.0)
                if a.needs.food <= 0:
                    a.alive = False
                    events.append({"type": "death", "agent": a.id, "message": f"{a.id} starved."})

        self.task_market = [
            {"type": "farm", "reward": f"{int(12 * self.economic_index)} food"},
            {"type": "trade", "reward": f"{int(18 * self.economic_index)} money"},
            {"type": "research", "reward": "8 knowledge"},
            {"type": "socialize", "reward": "12 social"},
        ]

        alive_count = sum(1 for a in agents if a.alive)
        self.stability_index = max(0.3, min(1.2, alive_count / max(1, len(agents))))

        events.append(
            {
                "type": "task_spawn",
                "message": "Task market refreshed with farm/trade/research/socialize jobs.",
            }
        )
        events.append(
            {
                "type": "macro",
                "message": f"Economy={self.economic_index:.2f}, Stability={self.stability_index:.2f}",
            }
        )
        return events
