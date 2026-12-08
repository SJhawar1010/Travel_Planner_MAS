from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class DestinationAgent(BaseAgent):
    """Builds a destination research profile for India-only travel plans."""

    def __init__(self) -> None:
        super().__init__("destination")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Researching destination details")
        profile = state.get("live_research", {}).get("destination_info", {})
        return self.safe_update(state, destination_info=profile)
