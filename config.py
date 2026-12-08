import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration and environment defaults for the travel planner."""

    BASE_DIR = Path(__file__).resolve().parent
    LOG_DIR = BASE_DIR / "logs"
    OUTPUT_DIR = BASE_DIR / "output"

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    MODEL_NAME = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")

    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

    COUNTRY = "India"
    DEFAULT_CURRENCY = "INR"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    JSON_INDENT = 2

    @classmethod
    def missing_required_keys(cls) -> list[str]:
        """Return the names of required API keys that are not configured."""
        required = {
            "TAVILY_API_KEY": cls.TAVILY_API_KEY,
            "GROQ_API_KEY": cls.GROQ_API_KEY,
        }
        return [name for name, value in required.items() if not value]

    @classmethod
    def configure_logging(cls) -> logging.Logger:
        cls.LOG_DIR.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            level=getattr(logging, cls.LOG_LEVEL.upper(), logging.INFO),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(cls.LOG_DIR / "travel_planner.log", encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )
        return logging.getLogger("travel_planner")