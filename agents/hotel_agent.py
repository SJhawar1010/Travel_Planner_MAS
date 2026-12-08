from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class HotelAgent(BaseAgent):
    """Recommends stay options aligned with budget and comfort preference."""

    def __init__(self) -> None:
        super().__init__("hotel")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Generating hotel recommendations")
        hotels = state.get("live_research", {}).get("hotels", [])
        return self.safe_update(state, hotels=hotels)
