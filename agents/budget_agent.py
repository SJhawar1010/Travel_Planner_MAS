from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent
from tools.budget import get_budget_breakdown


class BudgetAgent(BaseAgent):
    """Creates a realistic budget allocation for the itinerary."""

    def __init__(self) -> None:
        super().__init__("budget")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Splitting budget across trip components")
        inputs = state.get("collected_input", {})
        total_budget = int(inputs.get("total_budget", 15000))
        people = int(inputs.get("number_of_adults", 1)) + int(inputs.get("number_of_children", 0))
        travel_style = inputs.get("travel_style", "Family")
        breakdown = get_budget_breakdown(total_budget, people, travel_style)
        return self.safe_update(state, budget_breakdown=breakdown)
