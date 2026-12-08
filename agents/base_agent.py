from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger("travel_planner.agents")


class BaseAgent(ABC):
    """Common interface for all LangGraph travel-planning agents."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.logger = logging.getLogger(f"travel_planner.agents.{name}")

    @abstractmethod
    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Execute agent-specific reasoning and return updated state."""

    def safe_update(self, state: dict[str, Any], **payload: Any) -> dict[str, Any]:
        """Apply a payload to the state without mutating external references."""
        updated_state = dict(state)
        updated_state.update(payload)
        return updated_state

    def log_result(self, message: str) -> None:
        self.logger.info(message)
