from __future__ import annotations


def get_budget_breakdown(total_budget: int, people: int, travel_style: str) -> dict:
    """Allocate the supplied total budget; this is destination-independent planning logic."""
    budget = max(total_budget, 1000)
    shares = {"hotels": 0.38, "food": 0.18, "transportation": 0.18, "activities": 0.14, "emergency": 0.06, "shopping": 0.06}
    if travel_style.lower() == "luxury":
        shares.update({"hotels": 0.46, "food": 0.18, "transportation": 0.17, "activities": 0.10})
    elif travel_style.lower() == "backpacking":
        shares.update({"hotels": 0.24, "food": 0.20, "transportation": 0.22, "activities": 0.17})
    allocation = {category: int(budget * share) for category, share in shares.items()}
    allocation["total"] = sum(allocation.values())
    allocation["optimization_notes"] = ["Use off-peak hotel rates when possible.", "Pre-book intercity transport when possible.", "Keep an emergency buffer separate from daily spending."]
    return allocation
