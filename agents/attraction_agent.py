from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class AttractionAgent(BaseAgent):
    """Collects the top attractions and their practical visiting details."""

    def __init__(self) -> None:
        super().__init__("attraction")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Selecting attractions")
        attractions = state.get("live_research", {}).get("attractions", [])
        return self.safe_update(state, attractions=attractions)
