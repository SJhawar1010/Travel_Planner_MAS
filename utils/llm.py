from __future__ import annotations

import logging
import json
from typing import Any

from langchain_groq import ChatGroq
from pydantic import BaseModel

from config import Config

logger = logging.getLogger("travel_planner.utils.llm")


def get_llm(model_name: str | None = None, temperature: float = 0.2) -> ChatGroq | None:

    if not Config.GROQ_API_KEY:
        logger.warning("GROQ_API_KEY is not configured. Falling back to local deterministic logic.")
        return None

    resolved_name = model_name or Config.MODEL_NAME
    return ChatGroq(
        model=resolved_name,
        api_key=Config.GROQ_API_KEY,
        temperature=temperature,
    )


def parse_output(response: Any, output_schema: type[BaseModel] | None = None) -> dict[str, Any]:

    if isinstance(response, dict):
        return response

    if hasattr(response, "content"):
        content = response.content
        if isinstance(content, str):
            cleaned = content.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                logger.warning("LLM response was not valid JSON; returning raw content instead.")
                return {"content": content}
        return {"content": str(content)}

    if hasattr(response, "model_dump"):
        return response.model_dump()

    if hasattr(response, "dict"):
        try:
            return response.dict()
        except Exception:
            pass

    return {"content": str(response)}
