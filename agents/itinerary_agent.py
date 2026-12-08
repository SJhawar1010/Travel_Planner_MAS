from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent
from tools.itinerary_builder import build_itinerary


class ItineraryAgent(BaseAgent):
    """Creates the day-wise itinerary by combining all research outputs."""

    def __init__(self) -> None:
        super().__init__("itinerary")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Building itinerary")
        inputs = state.get("collected_input", {})
        destination = inputs.get("destination", "Goa")
        days = int(inputs.get("days", 3))
        trip_style = inputs.get("travel_style", "Family")

        itinerary = build_itinerary(
            destination,
            days,
            trip_style,
            attractions=state.get("attractions", []),
            restaurants=state.get("restaurants", []),
        )
        for day_item in itinerary:
            day_item["travel_style"] = trip_style

        return self.safe_update(state, itinerary=itinerary)
