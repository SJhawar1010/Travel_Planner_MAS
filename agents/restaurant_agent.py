from __future__ import annotations
from typing import Any

from agents.base_agent import BaseAgent

class RestaurantAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("restaurant")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
            self.log_result("Preparing a Restaurant Recommendation")
            restaurants = state.get("live_research", {}).get("restaurants", [])
            return self.safe_update(state, restaurants=restaurants)