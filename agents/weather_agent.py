from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class WeatherAgent(BaseAgent):
    """Adds weather context and packing advice to the trip plan."""

    def __init__(self) -> None:
        super().__init__("weather")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Preparing weather summary")
        weather = state.get("live_research", {}).get("weather", {})
        return self.safe_update(state, weather=weather)
