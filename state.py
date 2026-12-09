from typing import Any, Dict, List, TypedDict


class TripState(TypedDict):
    """Shared state exchanged between the LangGraph travel-planning agents."""

    destination: str
    source: str
    travel_dates: str
    days: int
    number_of_adults: int
    number_of_children: int
    total_budget: int
    food_preference: str
    hotel_preference: str
    travel_style: str
    transportation_preference: str
    special_requirements: List[str]

    requirement_status: str
    collected_input: Dict[str, Any]
    live_research: Dict[str, Any]
    research_sources: Dict[str, Any]

    destination_info: Dict[str, Any]
    budget_breakdown: Dict[str, Any]
    hotels: List[Dict[str, Any]]
    restaurants: List[Dict[str, Any]]
    attractions: List[Dict[str, Any]]
    transport: Dict[str, Any]
    weather: Dict[str, Any]
    itinerary: List[Dict[str, Any]]
    review: Dict[str, Any]
    final_response: str
