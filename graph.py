from __future__ import annotations

import copy
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from langgraph.graph import END, START, StateGraph

from agents.attraction_agent import AttractionAgent
from agents.budget_agent import BudgetAgent
from agents.destination_agent import DestinationAgent
from agents.formatter_agent import FormatterAgent
from agents.hotel_agent import HotelAgent
from agents.itinerary_agent import ItineraryAgent
from agents.planner_agent import PlannerAgent
from agents.requirement_agent import RequirementAgent
from agents.realtime_research_agent import RealtimeResearchAgent
from agents.restaurant_agent import RestaurantAgent
from agents.reviewer_agent import ReviewerAgent
from agents.transport_agent import TransportAgent
from agents.weather_agent import WeatherAgent
from state import TripState

logger = logging.getLogger("travel_planner.graph")


def _parallel_execution(state: dict[str, Any]) -> dict[str, Any]:
    """Execute research agents in parallel using independent state copies."""
    logger.info("Executing parallel research agents")

    agent_instances = [
        DestinationAgent(),
        BudgetAgent(),
        HotelAgent(),
        RestaurantAgent(),
        TransportAgent(),
        WeatherAgent(),
        AttractionAgent(),
    ]

    merged_state = dict(state)
    with ThreadPoolExecutor(max_workers=len(agent_instances)) as executor:
        futures = [executor.submit(agent.run, copy.deepcopy(merged_state)) for agent in agent_instances]
        for future in futures:
            result = future.result()
            merged_state.update(result)

    return merged_state


def build_graph():
    """Create and compile the LangGraph workflow for the travel-planner system."""
    workflow = StateGraph(TripState)

    requirement_agent = RequirementAgent()
    planner_agent = PlannerAgent()
    realtime_research_agent = RealtimeResearchAgent()
    itinerary_agent = ItineraryAgent()
    reviewer_agent = ReviewerAgent()
    formatter_agent = FormatterAgent()

    workflow.add_node("requirement", requirement_agent.run)
    workflow.add_node("planner", planner_agent.run)
    workflow.add_node("realtime_research", realtime_research_agent.run)
    workflow.add_node("parallel_execution", _parallel_execution)
    workflow.add_node("itinerary", itinerary_agent.run)
    workflow.add_node("review", reviewer_agent.run)
    workflow.add_node("formatter", formatter_agent.run)

    workflow.add_edge(START, "requirement")
    workflow.add_edge("requirement", "planner")
    workflow.add_edge("planner", "realtime_research")
    workflow.add_edge("realtime_research", "parallel_execution")
    workflow.add_edge("parallel_execution", "itinerary")
    workflow.add_edge("itinerary", "review")
    workflow.add_edge("review", "formatter")
    workflow.add_edge("formatter", END)

    return workflow.compile()
