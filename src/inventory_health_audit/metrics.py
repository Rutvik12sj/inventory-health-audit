"""Core inventory health calculations.

Every function takes plain counts and rates so the numbers behind a
result stay visible and easy to check by hand.
"""

from typing import Dict, List, Optional


def days_of_supply(on_hand: float, avg_daily_demand: float) -> Optional[float]:
    """How many days current stock lasts at the average daily demand.

    Returns None when there is no demand, because stock with no demand
    does not run out on any schedule. That case is dead stock, and the
    audit flags it separately instead of printing a huge number.
    """
    if on_hand < 0:
        raise ValueError("on_hand cannot be negative")
    if avg_daily_demand < 0:
        raise ValueError("avg_daily_demand cannot be negative")
    if avg_daily_demand == 0:
        return None
    return on_hand / avg_daily_demand


def inventory_value(on_hand: float, unit_cost: float) -> float:
    """Money tied up in stock on hand for one SKU."""
    if on_hand < 0:
        raise ValueError("on_hand cannot be negative")
    if unit_cost < 0:
        raise ValueError("unit_cost cannot be negative")
    return on_hand * unit_cost


def annual_usage_value(avg_daily_demand: float, unit_cost: float) -> float:
    """Value of a year of demand. This is the ABC ranking measure."""
    if avg_daily_demand < 0:
        raise ValueError("avg_daily_demand cannot be negative")
    if unit_cost < 0:
        raise ValueError("unit_cost cannot be negative")
    return avg_daily_demand * 365 * unit_cost


def excess_units(on_hand: float, avg_daily_demand: float, target_days: float) -> float:
    """Units held beyond the target days of supply.

    With no demand, every unit on hand is beyond target.
    """
    if target_days < 0:
        raise ValueError("target_days cannot be negative")
    allowed = avg_daily_demand * target_days
    return max(0.0, on_hand - allowed)


def abc_classes(annual_values: Dict[str, float]) -> Dict[str, str]:
    """ABC class per SKU by annual usage value.

    SKUs are ranked by annual usage value, highest first. Class A
    covers the first 80 percent of total annual value, class B the
    next 15 percent, and class C the rest. The SKU that crosses a
    boundary belongs to the class it crosses into completion, so a
    single dominant SKU is class A even if it alone is over 80
    percent. When total annual value is zero, every SKU is class C.
    """
    total = sum(annual_values.values())
    if total <= 0:
        return {sku: "C" for sku in annual_values}
    ranked: List[str] = sorted(
        annual_values, key=lambda sku: (-annual_values[sku], sku)
    )
    classes: Dict[str, str] = {}
    cumulative = 0.0
    for sku in ranked:
        share_before = cumulative / total
        cumulative += annual_values[sku]
        if share_before < 0.80:
            classes[sku] = "A"
        elif share_before < 0.95:
            classes[sku] = "B"
        else:
            classes[sku] = "C"
    return classes
