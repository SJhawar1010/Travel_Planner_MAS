from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import Config
from tools.geo import geocode_city

logger = logging.getLogger("travel_planner.weather_api")

FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def _packing_suggestions(avg_temp_c: float, rain_probability_pct: float, travel_style: str) -> list[str]:
    suggestions: list[str] = []
    if avg_temp_c >= 30:
        suggestions.append("Light, breathable cotton clothing")
        suggestions.append("Sunscreen and a hat")
    elif avg_temp_c >= 20:
        suggestions.append("Light layers for warm days and cooler evenings")
    else:
        suggestions.append("Warm layers and a jacket for cool weather")

    if rain_probability_pct >= 40:
        suggestions.append("Compact umbrella or rain jacket")
        suggestions.append("Waterproof or quick-dry footwear")
    else:
        suggestions.append("Comfortable walking shoes")

    if travel_style.strip().lower() in {"adventure", "nature", "backpacking"}:
        suggestions.append("Reusable water bottle and a basic first-aid kit")

    return suggestions


def _closest_temp_to_hour(day_entries: list[dict[str, Any]], hour: int) -> float | None:
    best_temp = None
    best_diff = None
    for entry in day_entries:
        dt_txt = entry.get("dt_txt", "")
        try:
            entry_hour = int(dt_txt.split(" ")[1].split(":")[0])
        except (IndexError, ValueError):
            continue
        diff = abs(entry_hour - hour)
        if best_diff is None or diff < best_diff:
            best_diff = diff
            best_temp = entry.get("main", {}).get("temp")
    return round(best_temp, 1) if best_temp is not None else None


def get_weather_forecast(city: str, travel_date: str, travel_style: str = "Family") -> dict[str, Any] | None:

    if not Config.OPENWEATHER_API_KEY:
        return None
    coords = geocode_city(city)
    if not coords:
        return None
    lat, lon = coords

    url = f"{FORECAST_URL}?lat={lat}&lon={lon}&appid={Config.OPENWEATHER_API_KEY}&units=metric"
    try:
        request = Request(url, headers={"User-Agent": "travel-planner-mas/1.0"})
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, OSError, json.JSONDecodeError) as exc:
        logger.warning("OpenWeather forecast failed for %s: %s", city, exc)
        return None

    entries = payload.get("list", [])
    if not entries:
        return None

    try:
        target_date = datetime.strptime(travel_date, "%Y-%m-%d").date().isoformat()
    except ValueError:
        target_date = None

    day_entries = [entry for entry in entries if target_date and entry.get("dt_txt", "").startswith(target_date)]
    within_forecast_window = bool(day_entries)
    if not day_entries:
        day_entries = entries[:8]

    temps = [entry["main"]["temp"] for entry in day_entries if "main" in entry]
    rain_chances = [entry.get("pop", 0) * 100 for entry in day_entries]
    descriptions = [entry["weather"][0]["description"] for entry in day_entries if entry.get("weather")]

    avg_temp = sum(temps) / len(temps) if temps else 25.0
    avg_rain_pct = sum(rain_chances) / len(rain_chances) if rain_chances else 0.0
    common_description = max(set(descriptions), key=descriptions.count) if descriptions else "conditions unavailable"

    forecast_note = ""
    if not within_forecast_window:
        forecast_note = " (showing the nearest live forecast; your travel date is beyond OpenWeather's 5-day window)"

    alerts = []
    if avg_rain_pct >= 60:
        alerts.append("High chance of rain during the trip window; keep indoor backups ready.")
    if avg_temp >= 38:
        alerts.append("Very high temperatures expected; plan outdoor activities for early morning or evening.")
    if not alerts:
        alerts.append("No significant weather alerts from OpenWeather for this window.")

    return {
        "forecast": f"Expect {common_description} in {city.title()} around {travel_date}{forecast_note}.",
        "temperature_c": {
            "morning": _closest_temp_to_hour(day_entries, 8),
            "afternoon": _closest_temp_to_hour(day_entries, 14),
            "evening": _closest_temp_to_hour(day_entries, 20),
            "average": round(avg_temp, 1),
        },
        "rain_probability": f"{round(avg_rain_pct)}%",
        "packing_suggestions": _packing_suggestions(avg_temp, avg_rain_pct, travel_style),
        "alerts": alerts,
        "source": "OpenWeather 5-day forecast (live)",
    }
