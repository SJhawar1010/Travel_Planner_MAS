from __future__ import annotations
from typing import Any

from agents.base_agent import BaseAgent

class WeatherAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("weather")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
            self.log_result("Preparing a Weather Summary Report")
            weather = state.get("live_research", {}).get("weather", {})
            return self.safe_update(state, weather=weather)