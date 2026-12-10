from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import Config

logger = logging.getLogger("travel_planner.tavily")

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
REQUEST_TIMEOUT_SECONDS = 20
MAX_ATTEMPTS = 3


class TavilyResearchError(RuntimeError):
    """Raised when real-time destination research cannot be completed for any topic."""


class TavilyMissingApiKeyError(TavilyResearchError):
    """Raised when no TAVILY_API_KEY is configured; retrying will not help."""


def _search_once(query: str, max_results: int) -> dict[str, Any]:
    request = Request(
        TAVILY_SEARCH_URL,
        data=json.dumps(
            {
                "api_key": Config.TAVILY_API_KEY,
                "query": query,
                "search_depth": "advanced",
                "max_results": max_results,
                "include_answer": True,
            }
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))

    results: list[dict[str, str]] = []
    for result in payload.get("results", [])[:max_results]:
        content = str(result.get("content", ""))
        if len(content) > 700:
            content = content[:700]
        title = str(result.get("title") or "").strip()
        if not title:
            continue
        results.append({"title": title, "url": str(result.get("url", "")), "content": content})

    answer = str(payload.get("answer") or "").strip()
    return {"answer": answer[:800], "results": results}


def _search(query: str, max_results: int = 5) -> dict[str, Any]:

    if not Config.TAVILY_API_KEY:
        raise TavilyMissingApiKeyError("TAVILY_API_KEY is required for real-time travel research.")

    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return _search_once(query, max_results)
        except (HTTPError, URLError, OSError, json.JSONDecodeError) as exc:
            last_error = exc
            logger.warning("Tavily search attempt %d/%d failed for %r: %s", attempt, MAX_ATTEMPTS, query, exc)
            if attempt < MAX_ATTEMPTS:
                time.sleep(1.5 * attempt)

    raise TavilyResearchError(f"Tavily search failed after {MAX_ATTEMPTS} attempts: {last_error}") from last_error


def research_indian_destination(destination: str, source: str, travel_dates: str) -> dict[str, dict[str, Any]]:

    place = destination.strip()
    queries = {
        "destination": f"top attractions and things to do in {place} India with opening hours and entry fees",
        "stays": f"best {place} India hotels homestays resorts current guest reviews",
        "food": f"best local restaurants cafes in {place} India vegetarian food",
        "transport": f"how to travel from {source} to {place} India transport options distance duration fares",
        "conditions": f"{place} India weather forecast {travel_dates} travel advisory permits road conditions",
        "best_time": f"best time to visit {place} India ideal season weather",
    }

    results: dict[str, dict[str, Any]] = {}
    errors: dict[str, Exception] = {}
    with ThreadPoolExecutor(max_workers=len(queries)) as executor:
        future_to_topic = {executor.submit(_search, query): topic for topic, query in queries.items()}
        for future in future_to_topic:
            topic = future_to_topic[future]
            try:
                results[topic] = future.result()
            except TavilyMissingApiKeyError:
                raise
            except Exception as exc:  # noqa: BLE001 - collected below, not fatal per-topic
                errors[topic] = exc
                results[topic] = {"answer": "", "results": []}

    if errors:
        logger.warning("Tavily research had %d/%d failing topics: %s", len(errors), len(queries), list(errors))
    if len(errors) == len(queries):
        raise TavilyResearchError(
            f"All real-time research queries failed for {place}: {next(iter(errors.values()))}"
        )

    return results
