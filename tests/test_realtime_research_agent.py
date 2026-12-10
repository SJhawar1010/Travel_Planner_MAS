import unittest

import agents.realtime_research_agent as research_agent_module
from agents.realtime_research_agent import RealtimeResearchAgent


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeLLM:
    def bind(self, **kwargs):
        return self

    def invoke(self, prompt):
        return FakeResponse('{"destination_info": {"overview": "Kaziranga is a national park."}}')


class RealtimeResearchAgentTests(unittest.TestCase):
    def setUp(self):
        # Keep this test hermetic: no real network calls to Tavily/geocoding/weather.
        research_agent_module.research_indian_destination = lambda destination, source, dates: {
            "destination": {
                "answer": "Kaziranga is a UNESCO World Heritage Site in Assam.",
                "results": [
                    {"title": "Kaziranga National Park", "url": "https://example.com/kaziranga", "content": "Known for one-horned rhinoceroses and elephant corridors."},
                    {"title": "Kaziranga Orchid Park", "url": "https://example.com/orchid", "content": "A botanical park near the reserve."},
                ],
            },
            "stays": {
                "answer": "",
                "results": [{"title": "Kaziranga Forest Resort", "url": "https://example.com/resort", "content": "Eco lodges near the park."}],
            },
            "food": {"answer": "", "results": []},
            "transport": {"answer": "", "results": []},
            "conditions": {"answer": "", "results": []},
            "best_time": {"answer": "November to April is ideal.", "results": []},
        }
        research_agent_module.get_llm = lambda **kwargs: FakeLLM()
        research_agent_module.estimate_route = lambda source, destination, mode: None
        research_agent_module.get_weather_forecast = lambda destination, travel_date, travel_style: None

    def test_run_produces_all_required_sections(self):
        agent = RealtimeResearchAgent()
        state = {"collected_input": {"destination": "kaziranga", "source": "delhi", "travel_dates": "2026-10-10", "travel_style": "Nature", "transportation_preference": "Train"}}

        result = agent.run(state)

        self.assertIn("live_research", result)
        research = result["live_research"]
        for key in ("destination_info", "hotels", "restaurants", "attractions", "transport", "weather"):
            self.assertIn(key, research)

    def test_generic_source_titles_never_become_venue_names(self):
        research_agent_module.get_llm = lambda **kwargs: None  # force the deterministic fallback path
        agent = RealtimeResearchAgent()
        state = {"collected_input": {"destination": "kaziranga", "source": "delhi", "travel_dates": "2026-10-10", "travel_style": "Nature", "transportation_preference": "Train"}}

        result = agent.run(state)
        research = result["live_research"]

        junk_labels = {"tavily summary", "source", "untitled source", "untitled", ""}
        for hotel in research["hotels"]:
            self.assertNotIn(hotel["name"].strip().lower(), junk_labels)
        for attraction in research["attractions"]:
            self.assertNotIn(attraction["name"].strip().lower(), junk_labels)


if __name__ == "__main__":
    unittest.main()
