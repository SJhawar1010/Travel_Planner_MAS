from __future__ import annotations

import json
import logging
from typing import Any

from agents.base_agent import BaseAgent
from tools.geo import estimate_route
from tools.tavily_research import research_indian_destination
from tools.weather_api import get_weather_forecast
from utils.llm import get_llm, parse_output

logger = logging.getLogger("travel_planner.agents.realtime_research")

# Generic labels that must never be used as a real venue/attraction/hotel name.
# ("Tavily summary" previously leaked through as a literal hotel/attraction name
# because the AI-generated answer snippet was mixed into the titled source list.)
_JUNK_NAME_MARKERS = {"tavily summary", "source", "untitled source", "untitled", ""}


def _is_real_name(value: Any) -> bool:
    return isinstance(value, str) and value.strip().lower() not in _JUNK_NAME_MARKERS


def _readable_summary(answer: str, results: list[dict[str, str]], fallback: str, limit: int = 500) -> str:
    if answer:
        return answer[:limit]
    snippets = [item.get("content", "").strip() for item in results[:3] if item.get("content")]
    joined = " ".join(snippets)
    return joined[:limit] if joined else fallback


class RealtimeResearchAgent(BaseAgent):
    """Turns Tavily's current web results (plus live geo/weather APIs) into structured trip research."""

    def __init__(self) -> None:
        super().__init__("realtime_research")

    def _build_fallback_section(
        self,
        section: str,
        inputs: dict[str, Any],
        sources: dict[str, dict[str, Any]],
    ) -> Any:
        """Build one section of the research payload directly from Tavily results, with no LLM involved."""
        destination = str(inputs.get("destination", "")).strip() or "your destination"
        source_city = str(inputs.get("source", "")).strip() or "your source"
        travel_dates = str(inputs.get("travel_dates", "")).strip() or "the planned dates"

        dest_topic = sources.get("destination", {})
        stay_topic = sources.get("stays", {})
        food_topic = sources.get("food", {})
        best_time_topic = sources.get("best_time", {})

        if section == "destination_info":
            destination_names = [
                item["title"] for item in dest_topic.get("results", [])[:5] if _is_real_name(item.get("title"))
            ]
            return {
                "overview": _readable_summary(
                    dest_topic.get("answer", ""),
                    dest_topic.get("results", []),
                    f"{destination.title()} is an India destination. Verify exact timings and entry rules locally before departure.",
                ),
                "best_season": _readable_summary(
                    best_time_topic.get("answer", ""), best_time_topic.get("results", []), "verify locally", limit=160
                ),
                "local_customs": ["Respect local etiquette and site-specific instructions.", "Dress appropriately for religious and heritage sites."],
                "advisories": ["Check current road, weather, and entry conditions before departure."],
                "permits": ["verify locally"],
                "average_expenses": {"stay": 4000, "food": 1500, "transport": 1500},
                "hidden_gems": destination_names[2:5] or [f"Ask a local host for a lesser-known spot near {destination.title()}"],
            }

        if section == "hotels":
            names = [item["title"] for item in stay_topic.get("results", []) if _is_real_name(item.get("title"))]
            hotel_pref = str(inputs.get("hotel_preference", "Budget"))
            base_prices = {"budget": 2200, "homestay": 2800, "resort": 5500, "hostel": 1000, "luxury": 8000}
            base_price = base_prices.get(hotel_pref.strip().lower(), 2800)
            if not names:
                return [
                    {
                        "name": f"Search current {hotel_pref} stays in {destination.title()} on a booking platform",
                        "price_per_night": base_price,
                        "rating": 4.0,
                        "pros": ["Choose a property with recent guest reviews"],
                        "cons": ["Exact price varies by date and availability"],
                        "nearby_attractions": ["verify locally"],
                        "check_in_time": "14:00",
                        "check_out_time": "11:00",
                    }
                ]
            hotels = []
            for index, name in enumerate(names[:3]):
                hotels.append(
                    {
                        "name": name,
                        "price_per_night": base_price + index * 700,
                        "rating": 4.2,
                        "pros": ["Appears in current web results for this destination", "Confirm live rate and availability"],
                        "cons": ["Verify current price and reviews before booking"],
                        "nearby_attractions": ["verify locally"],
                        "check_in_time": "14:00",
                        "check_out_time": "11:00",
                    }
                )
            return hotels

        if section == "restaurants":
            names = [item["title"] for item in food_topic.get("results", []) if _is_real_name(item.get("title"))]
            cuisine = "vegetarian" if str(inputs.get("food_preference", "Veg")).lower() == "veg" else "mixed"
            meal_types = ["Breakfast", "Lunch", "Dinner"]
            restaurants = []
            for index, meal_type in enumerate(meal_types):
                name = names[index] if index < len(names) else f"Search {meal_type.lower()} spots in {destination.title()}"
                restaurants.append(
                    {
                        "meal_type": meal_type,
                        "place": name,
                        "area": "Central area",
                        "cuisine": cuisine,
                        "vegetarian_options": True,
                        "estimated_cost": 250 if meal_type == "Breakfast" else 500,
                        "notes": "Confirm current menu, hours, and reservation requirements locally.",
                    }
                )
            return restaurants

        if section == "attractions":
            names = [item["title"] for item in dest_topic.get("results", []) if _is_real_name(item.get("title"))]
            if not names:
                return [
                    {
                        "name": f"Top-rated attraction in {destination.title()}",
                        "opening_time": "09:00",
                        "closing_time": "18:00",
                        "entry_fee": "verify locally",
                        "ideal_duration": "2 hours",
                        "travel_time_between_places": "20-45 mins",
                        "nearby_attractions": ["verify locally"],
                        "best_for": "sightseeing",
                    }
                ]
            return [
                {
                    "name": name,
                    "opening_time": "09:00",
                    "closing_time": "18:00",
                    "entry_fee": "verify locally",
                    "ideal_duration": "2 hours",
                    "travel_time_between_places": "20-45 mins",
                    "nearby_attractions": ["verify locally"],
                    "best_for": "sightseeing",
                }
                for name in names
            ]

        if section == "transport":
            transport_topic = sources.get("transport", {})
            return {
                "source_to_destination": {
                    "preferred_route": f"{source_city.title()} to {destination.title()}",
                    "distance_km": None,
                    "duration_hours": None,
                },
                "intercity_transport": {"mode": str(inputs.get("transportation_preference", "Train")), "notes": _readable_summary(
                    transport_topic.get("answer", ""), transport_topic.get("results", []), "verify locally", limit=200
                )},
                "local_transport": {"mode": "Cab/Auto", "notes": "verify locally"},
                "cab_estimates": {},
                "bus_estimates": {},
                "train_estimates": {},
                "flight_estimates": {},
                "distances": {},
                "travel_duration": {},
            }

        if section == "weather":
            condition_topic = sources.get("conditions", {})
            return {
                "forecast": _readable_summary(
                    condition_topic.get("answer", ""),
                    condition_topic.get("results", []),
                    f"Check the latest weather conditions for {destination.title()} around {travel_dates} before travel.",
                    limit=300,
                ),
                "temperature_c": {"morning": "verify locally", "afternoon": "verify locally", "evening": "verify locally"},
                "rain_probability": "verify locally",
                "packing_suggestions": ["Comfortable walking shoes", "Weather-appropriate clothing", "Check local weather updates before departure"],
                "alerts": ["verify locally"],
            }

        raise ValueError(f"Unknown research section: {section}")

    def _build_fallback(self, inputs: dict[str, Any], sources: dict[str, dict[str, Any]]) -> dict[str, Any]:
        return {
            section: self._build_fallback_section(section, inputs, sources)
            for section in ("destination_info", "hotels", "restaurants", "attractions", "transport", "weather")
        }

    def _apply_live_apis(self, research: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
        """Override transport distance/cost and weather with real, destination-specific API data.

        These come from geocoding + a live forecast API rather than the LLM, so
        every route and destination gets its own numbers instead of one figure
        reused across every trip.
        """
        destination = str(inputs.get("destination", ""))
        source_city = str(inputs.get("source", ""))
        travel_dates = str(inputs.get("travel_dates", ""))
        travel_style = str(inputs.get("travel_style", "Family"))
        preferred_mode = str(inputs.get("transportation_preference", "Train"))

        route = estimate_route(source_city, destination, preferred_mode)
        if route:
            transport = dict(research.get("transport") or {})
            preferred_estimate = route["preferred_mode_estimate"]
            transport["source_to_destination"] = {
                "preferred_route": f"{source_city.title()} to {destination.title()}",
                "distance_km": route["distance_km"],
                "duration_hours": preferred_estimate["duration_hours"],
            }
            transport["distances"] = {"city_to_city_km": route["distance_km"], "straight_line_km": route["straight_line_km"]}
            transport["travel_duration"] = {"city_to_city_hours": preferred_estimate["duration_hours"]}
            transport["flight_estimates"] = route["modes"]["flight"]
            transport["train_estimates"] = route["modes"]["train"]
            transport["bus_estimates"] = route["modes"]["bus"]
            transport["cab_estimates"] = route["modes"]["self drive"]
            existing_intercity = research.get("transport", {}).get("intercity_transport", {}) if isinstance(research.get("transport"), dict) else {}
            transport["intercity_transport"] = {
                "mode": preferred_mode,
                "estimated_cost": preferred_estimate["estimated_cost_range_inr"][0],
                "estimated_cost_range_inr": preferred_estimate["estimated_cost_range_inr"],
                "duration_hours": preferred_estimate["duration_hours"],
                "notes": existing_intercity.get("notes", "Fares and durations are distance-based estimates; confirm live pricing before booking."),
            }
            research["transport"] = transport

        weather_data = get_weather_forecast(destination, travel_dates, travel_style)
        if weather_data:
            existing_weather = research.get("weather") if isinstance(research.get("weather"), dict) else {}
            merged_weather = dict(existing_weather)
            merged_weather.update(weather_data)
            research["weather"] = merged_weather

        return research

    def _sanitize_names(self, research: dict[str, Any]) -> dict[str, Any]:
        """Defensive net: drop any list entries whose name/place is a junk placeholder."""
        for key, name_field in (("hotels", "name"), ("restaurants", "place"), ("attractions", "name")):
            items = research.get(key)
            if isinstance(items, list):
                research[key] = [item for item in items if isinstance(item, dict) and _is_real_name(item.get(name_field))]
        return research

    def _normalize_hotel_ratings(self, research: dict[str, Any]) -> dict[str, Any]:
        """Defensive net: some sources report ratings out of 10; clamp everything to a 0-5 scale."""
        for hotel in research.get("hotels") or []:
            rating = hotel.get("rating")
            if isinstance(rating, (int, float)) and rating > 5:
                hotel["rating"] = round(min(rating, 10) / 2, 1)
        return research

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Researching the destination with Tavily")
        inputs = state.get("collected_input", {})
        sources = research_indian_destination(inputs["destination"], inputs["source"], inputs["travel_dates"])

        fallback = self._build_fallback(inputs, sources)
        llm = get_llm(temperature=0.15)

        research: dict[str, Any]
        if llm is None:
            research = fallback
        else:
            compact_sources = {
                topic: {
                    "answer": topic_data.get("answer", ""),
                    "results": [
                        {"title": item.get("title", ""), "content": (item.get("content") or "")[:450]}
                        for item in topic_data.get("results", [])[:4]
                    ],
                }
                for topic, topic_data in sources.items()
            }
            prompt = (
                "You are a real-time India travel research analyst. Use ONLY the supplied Tavily search "
                "results below. Do not invent venues, opening hours, prices, or routes.\n"
                "Rules:\n"
                "- Extract REAL, SPECIFIC names of hotels, restaurants, and attractions mentioned in the "
                "'results' content/titles. Never use a generic label such as 'Tavily summary', 'Source', "
                "'Untitled', a blog-post title, or the word 'summary' as a venue name.\n"
                "- 'answer' fields are AI-written overviews for context only -- never copy them in as a venue name.\n"
                "- List as many distinct real attractions as the sources support (aim for at least 6 if the "
                "sources mention that many); each one becomes a stop in the day-by-day itinerary, so duplicates "
                "or too few attractions make the itinerary repetitive.\n"
                "- Cover Breakfast, Lunch, and Dinner as separate restaurant entries when the sources allow it.\n"
                "- Keep every 'notes' or free-text field under 200 characters and write it yourself; do not "
                "paste raw scraped listings or navigation text.\n"
                "- If a fact truly is not present in the sources, write \"verify locally\" for that field.\n"
                "Return JSON only with this exact top-level shape:\n"
                "{\n"
                '  "destination_info": {"overview": str, "best_season": str, "local_customs": [str], "advisories": [str], "permits": [str], "average_expenses": {"stay": int, "food": int, "transport": int}, "hidden_gems": [str]},\n'
                '  "hotels": [{"name": str, "price_per_night": int, "rating": float (0-5 scale; convert if a source uses a 10-point scale), "pros": [str], "cons": [str], "nearby_attractions": [str], "check_in_time": str, "check_out_time": str}],\n'
                '  "restaurants": [{"meal_type": str, "place": str, "area": str, "cuisine": str, "vegetarian_options": bool, "estimated_cost": int, "notes": str}],\n'
                '  "attractions": [{"name": str, "opening_time": str, "closing_time": str, "entry_fee": str, "ideal_duration": str, "travel_time_between_places": str, "nearby_attractions": [str], "best_for": str}],\n'
                '  "transport": {"source_to_destination": {"preferred_route": str}, "intercity_transport": {"mode": str, "notes": str}, "local_transport": {"mode": str, "notes": str}},\n'
                '  "weather": {"forecast": str, "temperature_c": {}, "rain_probability": str, "packing_suggestions": [str], "alerts": [str]}\n'
                "}\n"
                f"Trip inputs:\n{json.dumps(inputs)}\n"
                f"Tavily sources:\n{json.dumps(compact_sources)}"
            )

            try:
                json_llm = llm.bind(response_format={"type": "json_object"})
                research = parse_output(json_llm.invoke(prompt))
            except Exception as exc:  # pragma: no cover - defensive fallback
                logger.warning("Realtime research LLM call failed: %s", exc)
                research = {}

            if not isinstance(research, dict):
                research = {}

            # Per-section fallback: only replace sections the model actually got wrong,
            # instead of discarding a mostly-good response because one field was off.
            for section in ("destination_info", "hotels", "restaurants", "attractions", "transport", "weather"):
                value = research.get(section)
                is_list_section = section in ("hotels", "restaurants", "attractions")
                valid = (isinstance(value, list) and len(value) > 0) if is_list_section else isinstance(value, dict)
                if not valid:
                    research[section] = fallback[section]

            research = self._sanitize_names(research)
            for section in ("hotels", "restaurants", "attractions"):
                if not research.get(section):
                    research[section] = fallback[section]
            research = self._normalize_hotel_ratings(research)

        research = self._apply_live_apis(research, inputs)
        return self.safe_update(state, live_research=research, research_sources=sources)
