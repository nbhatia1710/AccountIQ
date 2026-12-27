from datetime import datetime, timedelta, timezone
import pytest
from app.ai.validators import validate_outreach_quality
from app.services.cache_manager import build_ai_cache_key
from app.services.scoring_engine import determine_tier, validate_weights
from app.services.signal_detector import compute_recency_weight


def test_weight_validation():
    validate_weights({"a": 0.30, "b": 0.25, "c": 0.20, "d": 0.15, "e": 0.10})
    with pytest.raises(ValueError):
        validate_weights({"a": 0.50, "b": 0.20})


def test_tier_thresholds():
    assert determine_tier(85.0) == "A"
    assert determine_tier(80.0) == "A"
    assert determine_tier(79.99) == "B"
    assert determine_tier(60.0) == "B"
    assert determine_tier(45.0) == "C"
    assert determine_tier(39.99) == "D"


def test_signal_exponential_decay():
    now = datetime.now(timezone.utc)
    assert compute_recency_weight(now, half_life_days=90, reference_date=now) == pytest.approx(1.0, abs=0.01)
    assert compute_recency_weight(now - timedelta(days=90), half_life_days=90, reference_date=now) == pytest.approx(0.5, abs=0.01)
    assert compute_recency_weight(None, half_life_days=90, reference_date=now) == 0.45


def test_outreach_quality_validation():
    body = (
        "Hello, following Nestlé India's recent operational updates, teams scaling multi-category CPG networks "
        "often prioritize demand forecasting and supply chain visibility across regional distribution hubs. "
        "At SupplySync Analytics, we help operations leaders connect these signals cleanly. "
        "Would you be open to a brief 15-minute conversation next week?"
    )
    score, bd, issues = validate_outreach_quality(
        body,
        "Nestlé India",
        [1, 2],
        ["Demand forecasting", "Supply chain visibility"],
    )
    assert score >= 75.0
    assert not issues

    low_score, _, low_issues = validate_outreach_quality(
        "We guarantee 50% savings for {{company}}.",
        "Nestlé India",
        [],
        ["Demand forecasting"],
    )
    assert low_score < 60.0
    assert len(low_issues) >= 3


def test_cache_key_determinism():
    k1 = build_ai_cache_key("demo", "m1", "v1.0", "hello", 1, {"t": 0.2})
    k2 = build_ai_cache_key("demo", "m1", "v1.0", "hello", 1, {"t": 0.2})
    k3 = build_ai_cache_key("demo", "m1", "v1.0", "hello", 2, {"t": 0.2})
    assert k1 == k2
    assert k1 != k3
