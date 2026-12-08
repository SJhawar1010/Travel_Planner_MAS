from __future__ import annotations

from typing import Any

from agents.base_agent import BaseAgent
from utils.validators import validate_required_fields


class RequirementAgent(BaseAgent):
    """Validates and normalizes the user's travel inputs deterministically.

    Validation here is a pure structural check (required fields present,
    correct types, sane ranges) with one right answer, so it runs without an
    LLM call: there is nothing for a model to usefully add, and routing the
    already-validated input through an LLM risks the model returning
    incomplete or hallucinated values that would silently overwrite it.
    """

    def __init__(self) -> None:
        super().__init__("requirement")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        self.log_result("Validating travel inputs")
        validated = validate_required_fields(state)
        return self.safe_update(
            state,
            requirement_status="complete",
            collected_input=validated,
        )
