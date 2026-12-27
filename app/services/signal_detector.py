from datetime import datetime, timezone
import math
from app.models.company import BusinessSignal


MANDATORY_SIGNAL_CATEGORIES = [
    "Manufacturing expansion",
    "Distribution expansion",
    "Geographic expansion",
    "Digital transformation",
    "Technology investment",
    "Supply chain modernization",
    "Cost optimization",
    "Inventory challenges",
    "Procurement transformation",
    "Sustainability initiatives",
    "Product launches",
    "Mergers and acquisitions",
    "Strategic partnerships",
    "Leadership changes",
    "Operational restructuring",
    "Financial pressure",
    "Demand changes",
    "Regulatory developments",
    "Logistics investment",
    "Capacity expansion",
]


def compute_recency_weight(event_date: datetime | None, half_life_days: int = 90, reference_date: datetime | None = None) -> float:
    """
    Compute exponential decay weight: 2 ^ (-age_in_days / half_life_days).
    Missing event dates are handled conservatively with a 0.45 weight.
    """
    if event_date is None:
        return 0.45
    ref = reference_date or datetime.now(timezone.utc)
    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (ref - event_date).total_seconds() / 86400.0)
    half_life = max(1, half_life_days)
    return float(math.pow(2.0, -age_days / half_life))


def get_decayed_signal_strength(signal: BusinessSignal, half_life_days: int = 90) -> float:
    weight = compute_recency_weight(signal.event_date, half_life_days=half_life_days)
    return round(min(100.0, signal.signal_strength * weight), 2)
