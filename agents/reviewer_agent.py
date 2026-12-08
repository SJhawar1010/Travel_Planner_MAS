from __future__ import annotations

from datetime import datetime
from typing import Any

from agents.base_agent import BaseAgent


def _parse_time(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, "%H:%M")
    except (ValueError, TypeError):
        return None


class ReviewerAgent(BaseAgent):
    """Validates the assembled itinerary against budget, timing, and coverage rules."""

    def __init__(self) -> None:
        super().__init__("reviewer")

    def _check_budget(self, state: dict[str, Any], issues: list[str]) -> bool:
        inputs = state.get("collected_input", {})
        budget = state.get("budget_breakdown", {})
        requested_budget = int(inputs.get("total_budget", 0))
        planned_total = int(budget.get("total", 0))

        if requested_budget and requested_budget < 1000:
            issues.append(
                f"Requested budget of Rs.{requested_budget} is below a workable minimum; "
                "the plan uses Rs.1000 as a floor for per-person daily costs."
            )
            return False
        if requested_budget and planned_total > requested_budget * 1.05:
            issues.append(
                f"Planned budget (Rs.{planned_total}) exceeds your requested budget "
                f"(Rs.{requested_budget}); consider a shorter trip or a lower hotel/food tier."
            )
            return False
        return True

    def _check_timing(self, state: dict[str, Any], issues: list[str]) -> tuple[bool, bool]:
        itinerary = state.get("itinerary", [])
        timing_valid = True
        no_overlaps = True
        for day in itinerary:
            times = [_parse_time(slot.get("time", "")) for slot in day.get("schedule", [])]
            if any(t is None for t in times):
                timing_valid = False
                issues.append(f"Day {day.get('day')} has a schedule entry with an unrecognized time format.")
                continue
            for earlier, later in zip(times, times[1:]):
                if later <= earlier:
                    no_overlaps = False
                    issues.append(f"Day {day.get('day')} has schedule entries that are not in strict chronological order.")
                    break
        return timing_valid, no_overlaps

    def _check_distances(self, state: dict[str, Any], issues: list[str]) -> bool:
        transport = state.get("transport", {})
        distance = transport.get("source_to_destination", {}).get("distance_km")
        if not isinstance(distance, (int, float)) or distance <= 0:
            issues.append("Could not confirm a route distance between source and destination; verify travel options manually.")
            return False
        return True

    def _check_hotels(self, state: dict[str, Any], issues: list[str]) -> bool:
        hotels = state.get("hotels", [])
        if not hotels or not all(hotel.get("name") for hotel in hotels):
            issues.append("No verified hotel recommendations were found for this destination; search a booking platform directly.")
            return False
        return True

    def _check_restaurants(self, state: dict[str, Any], issues: list[str]) -> bool:
        restaurants = state.get("restaurants", [])
        meal_types = {str(item.get("meal_type", "")).strip().lower() for item in restaurants}
        if len(meal_types - {""}) < 2:
            issues.append("Restaurant coverage is thin (fewer than two distinct meal types found); confirm dining options locally.")
            return False
        return True

    def _check_weather(self, state: dict[str, Any], issues: list[str]) -> bool:
        weather = state.get("weather", {})
        if not weather.get("forecast"):
            issues.append("No weather forecast could be confirmed for the travel dates; check closer to departure.")
            return False
        return True

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Reviewing itinerary for feasibility")
        issues: list[str] = []

        budget_valid = self._check_budget(state, issues)
        timing_valid, no_overlaps = self._check_timing(state, issues)
        distances_valid = self._check_distances(state, issues)
        hotel_location_ok = self._check_hotels(state, issues)
        restaurant_feasibility_ok = self._check_restaurants(state, issues)
        weather_suitability_ok = self._check_weather(state, issues)

        review = {
            "budget_valid": budget_valid,
            "timing_valid": timing_valid,
            "distances_valid": distances_valid,
            "no_overlaps": no_overlaps,
            "hotel_location_ok": hotel_location_ok,
            "restaurant_feasibility_ok": restaurant_feasibility_ok,
            "weather_suitability_ok": weather_suitability_ok,
            "issues": issues,
        }
        return self.safe_update(state, review=review)
