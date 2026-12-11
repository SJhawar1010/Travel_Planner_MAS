# Travel Planner MAS

A multi-agent system (MAS) for building Indian travel itineraries, built with LangChain / LangGraph and powered by Groq-hosted LLMs, with live research via Tavily and weather data via OpenWeather.

> **Status:** Functional end-to-end. Run `python app.py` to generate an itinerary from the CLI — see [Project Status](#project-status) below.

## Architecture

Each concern is handled by a dedicated agent (`agents/`), all implementing a common `BaseAgent` interface (`run(state) -> state`):

| Agent | Responsibility |
| --- | --- |
| `requirement_agent` | Validates and normalizes user trip inputs (deterministic, no LLM call) |
| `planner_agent` | Records the parallel research execution plan onto state for traceability |
| `realtime_research_agent` | Pulls live destination/hotel/food/transport/weather research (Tavily, OpenWeather) |
| `destination_agent` | Destination overview, customs, advisories |
| `hotel_agent` | Hotel recommendations |
| `restaurant_agent` | Meal/restaurant recommendations |
| `attraction_agent` | Attraction recommendations |
| `transport_agent` | Intercity/local transport plan |
| `weather_agent` | Weather summary for travel dates |
| `budget_agent` | Budget breakdown by category |
| `itinerary_agent` | Assembles the day-wise itinerary from attractions/restaurants |
| `reviewer_agent` | Sanity-checks the assembled itinerary (budget, timing, distances, coverage) |
| `formatter_agent` | Renders the final itinerary as Markdown |

The workflow is wired as a LangGraph graph (`graph.py`, `build_graph()`): `requirement -> planner -> realtime_research -> parallel_execution (destination/budget/hotel/restaurant/transport/weather/attraction, run concurrently via a thread pool) -> itinerary -> review -> formatter`. All agents share a single `TripState` dict (`state.py`) that accumulates each agent's output.

## Project status

All core pieces are implemented:

- All agents (`agents/`) and the `graph.py` wiring
- `state.py` (`TripState`)
- `tools/budget.py`, `tools/geo.py`, `tools/tavily_research.py`, `tools/weather_api.py`, `tools/itinerary_builder.py`
- `utils/validators.py`, `utils/llm.py`
- `app.py` — the CLI entry point that collects trip inputs, invokes `build_graph()`, and saves the generated itinerary to `output/`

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

## Usage

Run the CLI and answer the prompts (destination, dates, budget, preferences, etc.):

```bash
python app.py
```

The generated itinerary is printed to the console and saved as Markdown under `output/`.

## Configuration

Runtime configuration lives in `config.py` (`Config` class): log/output directories, required API keys, default country/currency, and logging setup.

## Tech stack

- [LangChain](https://python.langchain.com/) / [LangGraph](https://langchain-ai.github.io/langgraph/)
- [langchain-groq](https://python.langchain.com/docs/integrations/chat/groq/) for LLM inference
- [Tavily](https://tavily.com/) for real-time web research
- [Pydantic](https://docs.pydantic.dev/) for data validation
- [Rich](https://rich.readthedocs.io/) for console output
