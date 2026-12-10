from __future__ import annotations

import json
import logging
import math
import threading
import time
from functools import lru_cache
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from config import Config

logger = logging.getLogger("travel_planner.geo")

OPENWEATHER_GEOCODE_URL = "http://api.openweathermap.org/geo/1.0/direct"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_USER_AGENT = "travel-planner-mas/1.0 (india travel planner CLI)"

_nominatim_lock = threading.Lock()
_last_nominatim_call = 0.0


def _respect_nominatim_rate_limit() -> None:
    """Nominatim's usage policy caps requests at ~1/second; enforce that."""
    global _last_nominatim_call
    with _nominatim_lock:
        elapsed = time.monotonic() - _last_nominatim_call
        if elapsed < 1.1:
            time.sleep(1.1 - elapsed)
        _last_nominatim_call = time.monotonic()


def _geocode_via_nominatim(city: str, country_code: str) -> tuple[float, float] | None:
    _respect_nominatim_rate_limit()
    url = f"{NOMINATIM_URL}?q={quote(city)}&countrycodes={country_code.lower()}&format=json&limit=1"
    try:
        request = Request(url, headers={"User-Agent": NOMINATIM_USER_AGENT})
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, OSError, json.JSONDecodeError) as exc:
        logger.warning("Nominatim geocoding failed for %s: %s", city, exc)
        return None
    if not payload:
        return None
    try:
        return float(payload[0]["lat"]), float(payload[0]["lon"])
    except (KeyError, TypeError, ValueError):
        return None


def _geocode_via_openweather(city: str, country_code: str) -> tuple[float, float] | None:
    if not Config.OPENWEATHER_API_KEY:
        return None
    query = f"{city.strip()},{country_code}"
    url = f"{OPENWEATHER_GEOCODE_URL}?q={quote(query)}&limit=1&appid={Config.OPENWEATHER_API_KEY}"
    try:
        request = Request(url, headers={"User-Agent": "travel-planner-mas/1.0"})
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, OSError, json.JSONDecodeError) as exc:
        logger.warning("OpenWeather geocoding failed for %s: %s", city, exc)
        return None
    if not payload:
        return None
    try:
        return float(payload[0]["lat"]), float(payload[0]["lon"])
    except (KeyError, TypeError, ValueError):
        return None

# Average effective speeds (km/h), used only to turn a real computed distance
# into a travel-time estimate -- these are not live schedules or fares.
_MODE_SPEED_KMH = {
    "flight": 550.0,
    "train": 55.0,
    "bus": 45.0,
    "self drive": 50.0,
}
# Rough per-km cost bands (INR/person) used to scale fare estimates to the
# actual route distance instead of quoting one fixed number for every trip.
_MODE_COST_PER_KM = {
    "flight": (4.5, 7.5),
    "train": (0.9, 2.2),
    "bus": (1.0, 1.8),
    "self drive": (6.0, 9.0),
}


@lru_cache(maxsize=256)
def geocode_city(city: str, country_code: str = "IN") -> tuple[float, float] | None:

    coords = _geocode_via_nominatim(city, country_code)
    if coords:
        return coords
    return _geocode_via_openweather(city, country_code)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_route(source: str, destination: str, preferred_mode: str) -> dict[str, Any] | None:

    source_coords = geocode_city(source)
    destination_coords = geocode_city(destination)
    if not source_coords or not destination_coords:
        return None

    straight_line_km = haversine_km(*source_coords, *destination_coords)
    # Roads and rail rarely follow a straight line; apply a routing factor.
    road_km = max(round(straight_line_km * 1.25), 1)

    def _mode_estimate(mode: str) -> dict[str, Any]:
        speed = _MODE_SPEED_KMH[mode]
        low_rate, high_rate = _MODE_COST_PER_KM[mode]
        airport_buffer = 1.5 if mode == "flight" else 0.0
        duration_hours = round(road_km / speed + airport_buffer, 1)
        low_cost = max(round(road_km * low_rate, -1), 100)
        high_cost = max(round(road_km * high_rate, -1), low_cost + 100)
        return {
            "distance_km": road_km,
            "duration_hours": duration_hours,
            "estimated_cost_range_inr": [int(low_cost), int(high_cost)],
        }

    modes = {mode: _mode_estimate(mode) for mode in _MODE_SPEED_KMH}
    preferred_key = preferred_mode.strip().lower()
    if preferred_key not in modes:
        preferred_key = "train"

    return {
        "distance_km": road_km,
        "straight_line_km": round(straight_line_km),
        "preferred_mode": preferred_mode,
        "preferred_mode_estimate": modes[preferred_key],
        "modes": modes,
    }
