from datetime import datetime, timezone
from app.models.company import Evidence, Source


QUALITY_SCORES = {"high": 90.0, "medium": 65.0, "low": 35.0}


def calculate_confidence(
    sources: list[Source],
    evidence_items: list[Evidence],
    w_quality: float = 0.30,
    w_coverage: float = 0.30,
    w_corroboration: float = 0.20,
    w_freshness: float = 0.20,
) -> tuple[float, bool, list[str]]:
    """
    Calculate evidence confidence separately from opportunity score.
    Returns (confidence_score, requires_further_research, missing_info_indicators).
    """
    missing: list[str] = []
    usable_sources = [s for s in sources if not s.is_duplicate and s.extraction_status in ("success", "partial")]

    if not usable_sources or not evidence_items:
        missing.append("No usable public research sources or extracted evidence.")
        return 15.0, True, missing

    # 1. Source quality (0-100)
    q_vals = [QUALITY_SCORES.get(s.source_quality, 50.0) for s in usable_sources]
    source_quality_score = sum(q_vals) / len(q_vals)

    # 2. Evidence coverage (0-100): target >= 4 distinct evidence items
    coverage_score = min(100.0, (len(evidence_items) / 4.0) * 100.0)
    if len(evidence_items) < 3:
        missing.append("Limited evidence coverage (<3 verified claims).")

    # 3. Corroboration (0-100): distinct non-duplicate publishers
    publishers = {s.publisher or s.canonical_url for s in usable_sources}
    corroboration_score = min(100.0, (len(publishers) / 3.0) * 100.0)
    if len(publishers) < 2:
        missing.append("Single-source evidence; lacks independent corroboration.")

    # 4. Freshness (0-100)
    now = datetime.now(timezone.utc)
    dated_sources = [s.publication_date for s in usable_sources if s.publication_date is not None]
    if not dated_sources:
        freshness_score = 40.0
        missing.append("Publication dates missing on collected sources.")
    else:
        ages = []
        for dt in dated_sources:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            ages.append(max(0.0, (now - dt).total_seconds() / 86400.0))
        min_age = min(ages)
        if min_age <= 30:
            freshness_score = 95.0
        elif min_age <= 90:
            freshness_score = 80.0
        elif min_age <= 180:
            freshness_score = 60.0
        else:
            freshness_score = 35.0
            missing.append("Most recent source is over 180 days old.")

    confidence = (
        w_quality * source_quality_score
        + w_coverage * coverage_score
        + w_corroboration * corroboration_score
        + w_freshness * freshness_score
    )
    confidence = round(max(0.0, min(100.0, confidence)), 2)
    requires_more = confidence < 50.0 or len(evidence_items) < 2
    return confidence, requires_more, missing
