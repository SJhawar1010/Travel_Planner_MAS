from __future__ import annotations

import sys
from datetime import datetime

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console

from config import Config
from graph import build_graph
from tools.tavily_research import TavilyResearchError

console = Console()


def prompt_for_value(
    label: str,
    default: str | None = None,
    required: bool = True,
    validator=None,
    error_message: str = "Invalid value, please try again.",
) -> str:
    """Collect a user-facing prompt value with a sensible default and optional validation."""
    prompt_text = f"{label}"
    if default:
        prompt_text += f" [{default}]"
    prompt_text += ": "

    while True:
        value = input(prompt_text).strip()
        if not value:
            if default is not None:
                value = default
            elif not required:
                return ""
            else:
                continue

        if validator is None or validator(value):
            return value
        console.print(f"[red]{error_message}[/red]")


def prompt_for_int(label: str, default: str, minimum: int = 0) -> int:
    def _is_valid(value: str) -> bool:
        try:
            return int(value) >= minimum
        except ValueError:
            return False

    raw = prompt_for_value(
        label,
        default=default,
        validator=_is_valid,
        error_message=f"Please enter a whole number of at least {minimum}.",
    )
    return int(raw)


def prompt_for_date(label: str, default: str | None = None) -> str:
    def _is_valid(value: str) -> bool:
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    return prompt_for_value(
        label,
        default=default,
        validator=_is_valid,
        error_message="Please use the YYYY-MM-DD format, e.g. 2026-10-15.",
    )


def prompt_for_choice(label: str, choices: list[str], default: str) -> str:
    options = " / ".join(choices)
    lowered_choices = {choice.lower(): choice for choice in choices}

    def _is_valid(value: str) -> bool:
        return value.strip().lower() in lowered_choices

    raw = prompt_for_value(
        f"{label} ({options})",
        default=default,
        validator=_is_valid,
        error_message=f"Please choose one of: {options}.",
    )
    return lowered_choices[raw.strip().lower()]


def collect_user_inputs() -> dict:
    """Collect all required travel-planner inputs from the user."""
    console.print("[bold cyan]AI Multi-Agent Travel Planner[/bold cyan]")
    console.print("Please provide the following trip details (India destinations only).\n")

    state = {
        "destination": prompt_for_value("Destination (any city/region in India)"),
        "source": prompt_for_value("Source City"),
        "travel_dates": prompt_for_date("Travel Start Date (YYYY-MM-DD)"),
        "days": prompt_for_int("Number of Days", default="3", minimum=1),
        "number_of_adults": prompt_for_int("Number of Adults", default="2", minimum=1),
        "number_of_children": prompt_for_int("Number of Children", default="0", minimum=0),
        "total_budget": prompt_for_int("Total Budget (INR)", default="15000", minimum=1000),
        "food_preference": prompt_for_choice("Food Preference", ["Veg", "Non Veg", "Jain"], default="Veg"),
        "hotel_preference": prompt_for_choice(
            "Hotel Preference", ["Budget", "Luxury", "Resort", "Homestay", "Hostel"], default="Budget"
        ),
        "travel_style": prompt_for_choice(
            "Travel Style",
            ["Adventure", "Luxury", "Family", "Nature", "Backpacking", "Religious"],
            default="Family",
        ),
        "transportation_preference": prompt_for_choice(
            "Transportation Preference", ["Flight", "Train", "Bus", "Self Drive"], default="Train"
        ),
        "special_requirements": prompt_for_value(
            "Special Requirements (comma-separated, e.g. wheelchair access, pet-friendly)",
            default="None",
        ).split(","),
    }

    state["special_requirements"] = [
        item.strip().lower()
        for item in state["special_requirements"]
        if item and item.strip().lower() != "none"
    ]
    return state


def save_output(destination: str, markdown: str) -> str:
    Config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_destination = "".join(c if c.isalnum() else "_" for c in destination.strip().lower()) or "trip"
    output_path = Config.OUTPUT_DIR / f"{safe_destination}_{timestamp}.md"
    output_path.write_text(markdown, encoding="utf-8")
    return str(output_path)


def main() -> None:
    """Run the CLI workflow for the multi-agent travel-planning assistant."""
    logger = Config.configure_logging()

    console.print("\n" + "=" * 70)
    console.print("[bold cyan]AI Multi-Agent Travel Planner[/bold cyan]")
    console.print("=" * 70)

    missing_keys = Config.missing_required_keys()
    if missing_keys:
        console.print(
            f"\n[red]Missing required configuration: {', '.join(missing_keys)}.[/red]"
        )
        console.print("[red]Set these in your .env file before running the planner.[/red]")
        return

    user_state = collect_user_inputs()
    graph = build_graph()

    console.print("\n[green]Initializing the LangGraph workflow...[/green]")
    try:
        result = graph.invoke(user_state)
    except TavilyResearchError as exc:
        logger.error("Real-time research failed: %s", exc)
        console.print(f"\n[red]Could not complete real-time research: {exc}[/red]")
        return
    except ValueError as exc:
        logger.error("Invalid trip inputs: %s", exc)
        console.print(f"\n[red]{exc}[/red]")
        return
    except Exception as exc:  # pragma: no cover - top-level safety net for the CLI
        logger.exception("Unexpected failure while generating the trip plan")
        console.print(f"\n[red]Something went wrong while generating the trip plan: {exc}[/red]")
        return

    final_response = result.get("final_response", "No final response created.")
    console.print("\n[green]Trip plan generated successfully.[/green]\n")
    # Plain print (not console.print) so the itinerary's unicode characters
    # (e.g. the rupee sign) go straight through the UTF-8-reconfigured stdout
    # instead of rich's legacy Windows console renderer, which crashes on them.
    print(final_response)

    try:
        saved_path = save_output(user_state["destination"], final_response)
        console.print(f"\n[dim]Saved a copy of this itinerary to {saved_path}[/dim]")
    except OSError as exc:
        logger.warning("Could not save itinerary to disk: %s", exc)


if __name__ == "__main__":
    main()
