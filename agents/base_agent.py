from __future__ import annotations
from typing import Any
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger("travel_planner.agents")

class BaseAgent(ABC):
    """Common interface for all Langgraph travel planning agents."""
    def __init__(self, name: str) -> None:
        self.name = name
        self.logger = logging.getLogger(f"travel_planner.agents.{name}")

    @abstractmethod
    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Execute agent-specific rasoning and return the updated state."""

    def safe_update(self, state: dict[str, Any], **payload: Any) -> dict[str, Any]:
        """Apply Payload to state without mutating any external references."""

        updated_state = dict(state)
        updated_state.update(payload)
        return updated_state

    def log_result(self, message: str) -> None:
        self.logger.info(message)