from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


class PlannerAgent(BaseAgent):
    """Records the execution plan for the parallel domain-research stage.

    The LangGraph workflow edges (see graph.py) are what actually determine
    execution order; this agent documents that plan onto the state for
    logging/traceability rather than deciding it, so it stays deterministic.
    """

    def __init__(self) -> None:
        super().__init__("planner")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Recording the execution plan")
        planning = {
            "execution_order": [
                "requirement",
                "planner",
                "realtime_research",
                "destination",
                "budget",
                "hotel",
                "restaurant",
                "transport",
                "weather",
                "attraction",
                "itinerary",
                "review",
                "formatter",
            ],
            "parallel_groups": [
                ["destination", "budget", "hotel", "restaurant", "transport", "weather", "attraction"]
            ],
            "rationale": (
                "Real-time research runs once up front. Destination, budget, hotel, restaurant, "
                "transport, weather, and attraction stages then read from that shared research "
                "and can run independently before the itinerary is assembled."
            ),
        }
        return self.safe_update(state, planner_plan=planning)
