from __future__ import annotations

from typing import Any
import json
import logging

from agents.base_agent import BaseAgent
from tools.geo import estimate_route
from tools.tavily_research import research_indian_destination
from tools.weather_api import get_weather_forecast

logger = logging.getLogger("travel_planner.agents.realtime_research")

_JUNK_NAME_MARKERS = {"tavily summary", "source", "untitiled source", "untitled", ""}

def _is_real_name(value: Any) -> bool:
    return isinstance(value, str) and value.strip().lower() not in _JUNK_NAME_MARKERS

def _readable_summar(answer: str, results: list[dict[str, str]], fallback: str, limit: int = 500) -> str:
    if answer:
        return answer[:limit]
    snippets = [item.get("content", "").strip() for item in results[:3] if item.get("context")]
    joined = " ".join(snippets)
    return joined[:limit] if joined else fallback

class RealtimeResearchAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("realtime_research")

    def _build_fallback_section(
            self,
            section: str,
            inputs: dict[str, Any],
            sources: dict[str, dict[str, Any]],
    ) -> Any:
        destination = str(inputs.get("destination", "")).strip() or "your destination"
        source_city = str(inputs.get("source", "")).strip() or "your source"
        travel_dates = str(inputs.get("travel_dates", "")).strip() or "your travel dates"

        dest_topic = sources.get("destination", {})
        stay_topic = sources.get("stays", {})
        foody_topic = sources.get("food", {})
        best_time_topic = sources.get("best_time", {})

        if section == "destination_info":
            destination_names = [
                item["title"] for item in dest_topic.get("results", [])[:5] if _is_real_name(item.get("title"))
            ]
            return{
                "overview": _readable_summary(
                    dest_topic.get("answer", ""),
                    dest_topic.get("results", []),
                    f"{destination.title()} is an Indian destination. Verify exact timings and entry rules locally before departure.",
                ),
                "best_season": _readable_summary(
                    best_time_topic.get("answer"),
                    best_time_topic.get("results", []),
                    "Verify Locally",
                    limit = 160
                ),
                "local_customs": ["Respect local etiquette and site-specific instructions.", "Dress appropriately for religious and heritage sites."],
                "advisories": ["Check current road, weather, and entry conditions before departure."],
                "permits": ["verify locally"],
                "average_expenses": {"stay": 4000, "food": 1500, "transport": 1500},
                "hidden_gems": destination_names[2:5] or [f"Ask a local host for a lesser-known spot near {destination.title()}"],
              
            }

        if section =="hotels":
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