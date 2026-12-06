# Travel Planner MAS

A multi-agent system (MAS) for building Indian travel itineraries, built with LangChain / LangGraph and powered by Groq-hosted LLMs, with live research via Tavily and weather data via OpenWeather.

> **Status:** Work in progress. The agent graph, tools, and validators are still being built out — see [Project Status](#project-status) below.

## Architecture

Each concern is handled by a dedicated agent (`agents/`), all implementing a common `BaseAgent` interface (`run(state) -> state`):

| Agent | Responsibility |
| --- | --- |
| `requirement_agent` | Validates and normalizes user trip inputs |
| `realtime_research_agent` | Pulls live destination/hotel/food/transport/weather research (Tavily, OpenWeather) |
| `destination_agent` | Destination overview, customs, advisories |
| `hotel_agent` | Hotel recommendations |
| `restaurant_agent` | Meal/restaurant recommendations |
| `attraction_agent` | Attraction recommendations |
| `transport_agent` | Intercity/local transport plan |
| `weather_agent` | Weather summary for travel dates |
| `budget_agent` | Budget breakdown by category |
| `reviewer_agent` | Sanity-checks the assembled itinerary (budget, timing, distances, coverage) |

Agents are intended to be orchestrated as a LangGraph graph, sharing a single `state` dict that accumulates each agent's output.

## Project status

The following pieces are referenced by the agents but not yet implemented in this repo:

- `tools/geo.py` (`estimate_route`)
- `tools/tavily_research.py` (`research_indian_destination`)
- `tools/weather_api.py` (`get_weather_forecast`)
- `tools/budget.py` (`get_budget_breakdown`)
- `utils/validators.py` (`validate_required_fields`)
- A top-level entry point / LangGraph graph wiring the agents together

## Setup

1. Clone the repo and create a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   source .venv/bin/activate  # macOS/Linux
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your API keys:

   ```bash
   cp .env.example .env
   ```

   Required keys:
   - `GROQ_API_KEY` — [Groq Console](https://console.groq.com/)
   - `TAVILY_API_KEY` — [Tavily](https://tavily.com/)
   - `OPENWEATHER_API_KEY` — [OpenWeatherMap](https://openweathermap.org/api)
   - `MODEL_NAME` — defaults to `openai/gpt-oss-120b`

## Configuration

Runtime configuration lives in `config.py` (`Config` class): log/output directories, required API keys, default country/currency, and logging setup.

## Tech stack

- [LangChain](https://python.langchain.com/) / [LangGraph](https://langchain-ai.github.io/langgraph/)
- [langchain-groq](https://python.langchain.com/docs/integrations/chat/groq/) for LLM inference
- [Tavily](https://tavily.com/) for real-time web research
- [Pydantic](https://docs.pydantic.dev/) for data validation
- [Rich](https://rich.readthedocs.io/) for console output
