from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent


def _money(value: Any) -> str:
    try:
        return f"Rs.{int(value):,}"
    except (TypeError, ValueError):
        return "Rs.verify locally"


class FormatterAgent(BaseAgent):
    """Formats the final travel response into a detailed Markdown itinerary."""

    def __init__(self) -> None:
        super().__init__("formatter")

    def _format_header(self, inputs: dict[str, Any], destination_info: dict[str, Any]) -> list[str]:
        travelers = int(inputs.get("number_of_adults", 0)) + int(inputs.get("number_of_children", 0))
        return [
            "# India Travel Itinerary",
            "",
            f"**Destination:** {inputs.get('destination', 'N/A')}",
            f"**Source:** {inputs.get('source', 'N/A')}",
            f"**Dates:** {inputs.get('travel_dates', 'N/A')} for {inputs.get('days', 'N/A')} day(s)",
            f"**Travelers:** {inputs.get('number_of_adults', 0)} adult(s), {inputs.get('number_of_children', 0)} child(ren) ({travelers} total)",
            f"**Travel Style:** {inputs.get('travel_style', 'N/A')} | **Food:** {inputs.get('food_preference', 'N/A')} | **Stay:** {inputs.get('hotel_preference', 'N/A')}",
            f"**Best Season to Visit:** {destination_info.get('best_season', 'verify locally')}",
        ]

    def _format_summary(self, inputs: dict[str, Any], destination_info: dict[str, Any], transport: dict[str, Any]) -> list[str]:
        overview = destination_info.get(
            "overview",
            f"Explore {inputs.get('destination', 'the destination')} with a {inputs.get('travel_style', 'balanced')} itinerary.",
        )
        preferred_mode = transport.get("intercity_transport", {}).get("mode", inputs.get("transportation_preference", "Train"))
        customs = destination_info.get("local_customs", [])
        lines = [
            "",
            "## Summary",
            "",
            f"- {overview}",
            f"- Recommended intercity mode: {preferred_mode}.",
            f"- Local etiquette: {', '.join(customs[:2]) if customs else 'Respect local customs and travel advisories.'}",
        ]
        advisories = destination_info.get("advisories", [])
        if advisories:
            lines.append(f"- Advisories: {', '.join(advisories[:2])}")
        permits = [p for p in destination_info.get("permits", []) if p and p.lower() != "verify locally"]
        if permits:
            lines.append(f"- Permits: {', '.join(permits[:2])}")
        hidden_gems = destination_info.get("hidden_gems", [])
        if hidden_gems:
            lines.append(f"- Off-the-beaten-path picks: {', '.join(hidden_gems[:3])}")
        special_requirements = inputs.get("special_requirements", [])
        if special_requirements:
            lines.append(
                f"- Special requirements noted ({', '.join(special_requirements)}): "
                "confirm directly with hotels, restaurants, and attractions before booking, as this was not independently verified."
            )
        return lines

    def _format_weather(self, weather: dict[str, Any]) -> list[str]:
        if not weather:
            return []
        temps = weather.get("temperature_c", {})
        temp_line = ", ".join(
            f"{period}: {value}°C" if isinstance(value, (int, float)) else f"{period}: {value}"
            for period, value in temps.items()
            if value is not None
        )
        lines = [
            "",
            "## Weather Forecast",
            "",
            f"- {weather.get('forecast', 'verify locally')}",
        ]
        if temp_line:
            lines.append(f"- Temperatures: {temp_line}")
        lines.append(f"- Rain probability: {weather.get('rain_probability', 'verify locally')}")
        alerts = [a for a in weather.get("alerts", []) if a]
        if alerts:
            lines.append(f"- Alerts: {', '.join(alerts)}")
        packing = weather.get("packing_suggestions", [])
        if packing:
            lines.extend(["", "**Packing suggestions:**", ""])
            lines.extend(f"- {item}" for item in packing)
        return lines

    def _format_budget(self, inputs: dict[str, Any], budget: dict[str, Any]) -> list[str]:
        travelers = max(int(inputs.get("number_of_adults", 0)) + int(inputs.get("number_of_children", 0)), 1)
        total = int(budget.get("total", 0))
        lines = [
            "",
            "## Budget Summary",
            "",
            f"- Hotels: {_money(budget.get('hotels', 0))}",
            f"- Food: {_money(budget.get('food', 0))}",
            f"- Transportation: {_money(budget.get('transportation', 0))}",
            f"- Activities: {_money(budget.get('activities', 0))}",
            f"- Emergency buffer: {_money(budget.get('emergency', 0))}",
            f"- Shopping: {_money(budget.get('shopping', 0))}",
            f"- **Total: {_money(total)}** (requested: {_money(inputs.get('total_budget', 0))}, ~{_money(total // travelers)} per person)",
        ]
        notes = budget.get("optimization_notes", [])
        if notes:
            lines.extend(["", "**Ways to optimize:**", ""])
            lines.extend(f"- {note}" for note in notes)
        return lines

    def _format_hotels(self, hotels: list[dict[str, Any]]) -> list[str]:
        lines = ["", "## Recommended Hotels", ""]
        if not hotels:
            lines.append("- No verified hotel data was available; search a booking platform directly for this destination.")
            return lines
        for hotel in hotels:
            lines.append(f"- **{hotel.get('name')}** | Rating: {hotel.get('rating', 'N/A')} | Price/Night: {_money(hotel.get('price_per_night', 0))}")
            lines.append(f"  - Check-in/out: {hotel.get('check_in_time', '14:00')} / {hotel.get('check_out_time', '11:00')}")
            if hotel.get("nearby_attractions"):
                lines.append(f"  - Nearby: {', '.join(hotel.get('nearby_attractions', []))}")
            if hotel.get("pros"):
                lines.append(f"  - Pros: {', '.join(hotel.get('pros', []))}")
            if hotel.get("cons"):
                lines.append(f"  - Cons: {', '.join(hotel.get('cons', []))}")
        return lines

    def _format_restaurants(self, restaurants: list[dict[str, Any]]) -> list[str]:
        lines = ["", "## Restaurant Suggestions", ""]
        if not restaurants:
            lines.append("- No verified restaurant data was available; check local reviews on arrival.")
            return lines
        for restaurant in restaurants:
            lines.append(
                f"- **{restaurant.get('meal_type')}:** {restaurant.get('place')} ({restaurant.get('area', 'nearby')}) "
                f"| Est. cost: {_money(restaurant.get('estimated_cost', 0))}"
            )
            if restaurant.get("notes"):
                lines.append(f"  - {restaurant.get('notes')}")
        return lines

    def _format_attractions(self, attractions: list[dict[str, Any]]) -> list[str]:
        lines = ["", "## Attractions Overview", ""]
        if not attractions:
            lines.append("- No verified attraction data was available for this destination.")
            return lines
        for attraction in attractions:
            hours = f"{attraction.get('opening_time', '09:00')} - {attraction.get('closing_time', '18:00')}"
            lines.append(
                f"- **{attraction.get('name')}** | Hours: {hours} | Entry: {attraction.get('entry_fee', 'verify locally')} "
                f"| Suggested time: {attraction.get('ideal_duration', 'verify locally')}"
            )
        return lines

    def _format_itinerary(self, itinerary: list[dict[str, Any]]) -> list[str]:
        lines = ["", "## Day-wise Itinerary", ""]
        for item in itinerary:
            lines.append(f"### {item.get('title')}")
            for slot in item.get("schedule", []):
                lines.append(f"- {slot.get('time')}: {slot.get('activity')}")
            lines.append("")
        return lines

    def _format_transport(self, transport: dict[str, Any]) -> list[str]:
        route = transport.get("source_to_destination", {})
        lines = ["", "## Transport Plan", ""]
        distance = route.get("distance_km")
        duration = route.get("duration_hours")
        if distance:
            lines.append(f"- Route: {route.get('preferred_route', 'N/A')} (~{distance} km, ~{duration} hrs by the preferred mode)")
        intercity = transport.get("intercity_transport", {})
        if intercity:
            cost_range = intercity.get("estimated_cost_range_inr")
            cost_text = f"{_money(cost_range[0])}-{_money(cost_range[1])}" if cost_range else _money(intercity.get("estimated_cost", 0))
            lines.append(f"- Preferred mode ({intercity.get('mode', 'N/A')}): est. {cost_text} per person, ~{intercity.get('duration_hours', 'verify locally')} hrs")
        for mode_key, mode_label in (("flight_estimates", "Flight"), ("train_estimates", "Train"), ("bus_estimates", "Bus"), ("cab_estimates", "Self-drive/Cab")):
            mode_data = transport.get(mode_key)
            if isinstance(mode_data, dict) and mode_data.get("estimated_cost_range_inr"):
                low, high = mode_data["estimated_cost_range_inr"]
                lines.append(f"  - {mode_label}: ~{mode_data.get('duration_hours', 'N/A')} hrs, {_money(low)}-{_money(high)}")
        local_transport = transport.get("local_transport", {})
        if local_transport:
            lines.append(f"- Local transport: {local_transport.get('mode', 'Cab/Auto')} ({local_transport.get('notes', 'verify locally')})")
        return lines

    def _format_review(self, review: dict[str, Any]) -> list[str]:
        issues = review.get("issues", [])
        if not issues:
            return ["", "## Plan Review", "", "- No issues found: budget, timing, and coverage checks all passed."]
        lines = ["", "## Plan Review -- Please Verify", ""]
        lines.extend(f"- {issue}" for issue in issues)
        return lines

    def _format_sources(self, research_sources: dict[str, Any]) -> list[str]:
        source_links = []
        for topic, topic_data in research_sources.items():
            results = topic_data.get("results", []) if isinstance(topic_data, dict) else []
            for source in results:
                url = source.get("url")
                if url:
                    source_links.append(f"- {topic.replace('_', ' ').title()}: [{source.get('title', 'Source')}]({url})")
        if not source_links:
            return []
        return ["", "## Real-time Research Sources", "", *source_links[:15]]

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Formatting the final response")
        inputs = state.get("collected_input", {})
        itinerary = state.get("itinerary", [])
        budget = state.get("budget_breakdown", {})
        hotels = state.get("hotels", [])
        restaurants = state.get("restaurants", [])
        attractions = state.get("attractions", [])
        transport = state.get("transport", {})
        weather = state.get("weather", {})
        destination_info = state.get("destination_info", {})
        review = state.get("review", {})
        research_sources = state.get("research_sources", {})

        markdown_lines: list[str] = []
        markdown_lines += self._format_header(inputs, destination_info)
        markdown_lines += self._format_summary(inputs, destination_info, transport)
        markdown_lines += self._format_weather(weather)
        markdown_lines += self._format_budget(inputs, budget)
        markdown_lines += self._format_hotels(hotels)
        markdown_lines += self._format_restaurants(restaurants)
        markdown_lines += self._format_attractions(attractions)
        markdown_lines += self._format_itinerary(itinerary)
        markdown_lines += self._format_transport(transport)
        markdown_lines += self._format_review(review)
        markdown_lines += [
            "",
            "## Travel Tips",
            "",
            "- Keep digital copies of tickets and ID proofs.",
            "- Carry weather-appropriate clothing based on the forecast above.",
            "- Stay hydrated and wear comfortable walking shoes.",
            "- Start early for forts, monuments, and nature spots to avoid heat and crowds.",
            "- Keep one slot flexible each day for weather or energy levels.",
        ]
        markdown_lines += self._format_sources(research_sources)

        return self.safe_update(state, final_response="\n".join(markdown_lines))
