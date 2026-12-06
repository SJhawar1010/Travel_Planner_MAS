from __future__ import annotations
from typing import Any
from agents.base_agent import BaseAgent
from utils.validators import validate_required_fields

class RequirementAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("requirement")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Validating Travel Inputs")
        validated = validate_required_fields(state)
        return self.safe_update(
            state,
            requirement_status = "complete",
            collected_input =validated,
        )