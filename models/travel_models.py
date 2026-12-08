from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class TravelInput(BaseModel):
    destination: str = Field(..., min_length=2)
    source: str = Field(..., min_length=2)
    travel_dates: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    days: int = Field(..., ge=1)
    number_of_adults: int = Field(..., ge=1)
    number_of_children: int = Field(..., ge=0)
    total_budget: int = Field(..., ge=1)
    food_preference: Literal["Veg", "Non Veg", "Jain"]
    hotel_preference: Literal["Budget", "Luxury", "Resort", "Homestay", "Hostel"]
    travel_style: Literal["Adventure", "Luxury", "Family", "Nature", "Backpacking", "Religious"]
    transportation_preference: Literal["Flight", "Train", "Bus", "Self Drive"]
    special_requirements: list[str] = Field(default_factory=list)


class DestinationResearch(BaseModel):
    overview: str
    best_season: str
    local_customs: list[str]
    advisories: list[str]
    permits: list[str]
    average_expenses: dict[str, Any]
    hidden_gems: list[str]


class BudgetBreakdown(BaseModel):
    hotels: int
    food: int
    transportation: int
    activities: int
    emergency: int
    shopping: int
    total: int
    optimization_notes: list[str]


class HotelRecommendation(BaseModel):
    name: str
    price_per_night: int
    rating: float
    pros: list[str]
    cons: list[str]
    nearby_attractions: list[str]
    check_in_time: str
    check_out_time: str


class RestaurantRecommendation(BaseModel):
    meal_type: str
    place: str
    area: str
    cuisine: str
    vegetarian_options: bool
    estimated_cost: int
    notes: str


class Attraction(BaseModel):
    name: str
    opening_time: str
    closing_time: str
    entry_fee: str
    ideal_duration: str
    travel_time_between_places: str
    nearby_attractions: list[str]


class TransportPlan(BaseModel):
    source_to_destination: dict[str, Any]
    intercity_transport: dict[str, Any]
    local_transport: dict[str, Any]
    cab_estimates: dict[str, Any]
    bus_estimates: dict[str, Any]
    train_estimates: dict[str, Any]
    flight_estimates: dict[str, Any]
    distances: dict[str, Any]
    travel_duration: dict[str, Any]


class WeatherInfo(BaseModel):
    forecast: str
    temperature_c: dict[str, Any]
    rain_probability: str
    packing_suggestions: list[str]
    alerts: list[str]


class ReviewCheck(BaseModel):
    budget_valid: bool
    timing_valid: bool
    distances_valid: bool
    no_overlaps: bool
    hotel_location_ok: bool
    restaurant_feasibility_ok: bool
    weather_suitability_ok: bool
    issues: list[str]


class FinalPlan(BaseModel):
    summary: str
    budget: dict[str, Any]
    packing_list: list[str]
    emergency_contacts: list[str]
    itinerary: list[dict[str, Any]]
    travel_tips: list[str]
    restaurant_recommendations: list[dict[str, Any]]
    hotel_recommendations: list[dict[str, Any]]
    maps_links_placeholders: list[str]
