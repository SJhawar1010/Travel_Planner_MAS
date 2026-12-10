from __future__ import annotations

from typing import Any

# Used only to vary the wording when the attraction pool is smaller than the
# number of days, so repeat visits don't render as byte-identical days.
_REVISIT_ANGLES = [
    "Take a slower look around {label} -- a different section, viewpoint, or the streets nearby",
    "Return near {label} at a different time of day for a fresh perspective and better photos",
    "Use this slot for shopping, a cafe break, or a short walk near {label} instead of repeating the visit",
    "Keep this slot flexible near {label} -- rest, journal, or explore the side lanes at your own pace",
]


def _meals_by_type(restaurants: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in restaurants:
        meal_type = str(item.get("meal_type", "")).strip().lower()
        if meal_type and item.get("place"):
            grouped.setdefault(meal_type, []).append(item)
    return grouped


def build_itinerary(
    destination: str,
    days: int,
    travel_style: str,
    attractions: list[dict[str, Any]],
    restaurants: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    if not attractions:
        raise ValueError("Real-time research did not return any attractions for this destination.")

    meals_by_type = _meals_by_type(restaurants)

    def meal_activity(meal_type: str, day_index: int, fallback: str) -> str:
        options = meals_by_type.get(meal_type)
        if not options:
            return fallback
        meal = options[day_index % len(options)]
        return f"{meal_type.title()} at {meal['place']} ({meal.get('area', 'nearby')})"

    attraction_count = len(attractions)
    stops_per_day = 2 if attraction_count > 1 else 1
    slot_times = ["09:30", "14:30"]

    plans = []
    cursor = 0
    for day_index in range(days):
        schedule = [{"time": "08:00", "activity": meal_activity("breakfast", day_index, "Breakfast near the hotel")}]

        for slot_index in range(stops_per_day):
            attraction = attractions[cursor % attraction_count]
            cycle_number = cursor // attraction_count
            cursor += 1

            label = attraction.get("name", "the local attraction")
            duration = attraction.get("ideal_duration", "verify locally")
            if cycle_number > 0:
                angle = _REVISIT_ANGLES[(day_index + slot_index) % len(_REVISIT_ANGLES)]
                activity = angle.format(label=label)
            else:
                activity = f"Visit {label} ({duration})"

            schedule.append({"time": slot_times[slot_index], "activity": activity})
            if slot_index == 0:
                schedule.append({"time": "13:00", "activity": meal_activity("lunch", day_index, "Lunch featuring local cuisine")})

        if stops_per_day == 1:
            schedule.append({"time": "15:30", "activity": "Local market visit, cafe break, or leisure time -- pace this day around the single confirmed attraction"})

        schedule.append({"time": "18:00", "activity": "Return via a nearby market or scenic stop; keep this slot flexible for weather"})
        schedule.append({"time": "20:00", "activity": meal_activity("dinner", day_index, "Dinner and overnight stay")})

        plans.append(
            {
                "day": day_index + 1,
                "title": f"Day {day_index + 1}: {destination.title()} {travel_style.title()} route",
                "schedule": schedule,
            }
        )
    return plans
