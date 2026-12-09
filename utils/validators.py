from __future__ import annotations

from datetime import datetime


def validate_required_fields(state: dict) -> dict:
    """Validate core travel input and return normalized values.

    Note:
        Zero-valued numeric fields such as `number_of_children` are valid inputs and
        must not be treated as missing values.
    """
    required_fields = {
        "destination": state.get("destination"),
        "source": state.get("source"),
        "travel_dates": state.get("travel_dates"),
        "days": state.get("days"),
        "number_of_adults": state.get("number_of_adults"),
        "number_of_children": state.get("number_of_children"),
        "total_budget": state.get("total_budget"),
        "food_preference": state.get("food_preference"),
        "hotel_preference": state.get("hotel_preference"),
        "travel_style": state.get("travel_style"),
        "transportation_preference": state.get("transportation_preference"),
    }

    missing = [
        name
        for name, value in required_fields.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(f"Missing required travel fields: {', '.join(missing)}")

    days = int(state["days"])
    if days <= 0:
        raise ValueError("Number of days must be greater than zero.")

    if int(state["number_of_adults"]) < 1:
        raise ValueError("Number of adults must be at least 1.")

    if int(state["number_of_children"]) < 0:
        raise ValueError("Number of children cannot be negative.")

    try:
        datetime.strptime(state["travel_dates"], "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("travel_dates must be in YYYY-MM-DD format.") from exc

    normalized_state = dict(state)
    normalized_state["special_requirements"] = [
        item.strip().lower()
        for item in normalized_state.get("special_requirements", [])
        if item and item.strip().lower() != "none"
    ]
    return normalized_state
