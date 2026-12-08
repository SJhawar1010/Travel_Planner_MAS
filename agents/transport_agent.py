from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class TransportAgent(BaseAgent):
    """Builds practical transport recommendations for the trip."""

    def __init__(self) -> None:
        super().__init__("transport")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Preparing transport plan")
        transport = state.get("live_research", {}).get("transport", {})
        return self.safe_update(state, transport=transport)
