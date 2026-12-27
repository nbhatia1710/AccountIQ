from sqlalchemy.orm import Session
from app.models.company import BusinessSignal, Company, Evidence, Source
from app.models.scoring import AccountScore
from app.models.seller import ScoringConfig, SellerProfile
from app.services.confidence_engine import calculate_confidence
from app.services.signal_detector import compute_recency_weight


def validate_weights(weights: dict[str, float]) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > 0.01:
        raise ValueError(f"Scoring weights must sum to 100% (1.0), got {total:.4f}")


def determine_tier(score: float) -> str:
    if score >= 80.0:
        return "A"
    if score >= 60.0:
        return "B"
    if score >= 40.0:
        return "C"
    return "D"


def compute_icp_fit(company: Company, profile: SellerProfile) -> tuple[float, bool, str | None, str]:
    score = 0.0
    reasons = []
    # Industry (30 pts)
    target_inds = [i.lower() for i in (profile.target_industries or [])]
    comp_ind = (company.industry or "").lower()
    if any(ind in comp_ind or comp_ind in ind for ind in target_inds) or "cpg" in comp_ind or "fmcg" in comp_ind:
        score += 30.0
        reasons.append("Industry matches target CPG/FMCG profile (+30)")
    else:
        score += 10.0
        reasons.append("Adjacent industry (+10)")

    # Geography (25 pts)
    target_geos = [g.lower() for g in (profile.target_geographies or [])]
    comp_geos = [g.lower() for g in (company.geographic_markets or [])]
    hq = (company.headquarters or "").lower()
    if any(g in comp_geos or any(g in cg for cg in comp_geos) or g in hq for g in target_geos) or "global" in target_geos:
        score += 25.0
        reasons.append("Geography aligns with target markets (+25)")
    else:
        score += 10.0
        reasons.append("Secondary geography (+10)")

    # Company Size (25 pts)
    target_sizes = [s.lower() for s in (profile.target_company_sizes or [])]
    comp_size = (company.company_size or "").lower()
    if any(s in comp_size or comp_size in s for s in target_sizes):
        score += 25.0
        reasons.append(f"Company size '{company.company_size}' matches ICP (+25)")
    else:
        score += 10.0

    # Department / Business model compatibility (20 pts)
    if company.business_segments or company.major_brands:
        score += 20.0
        reasons.append("Multi-brand/segment operational complexity fits target departments (+20)")
    else:
        score += 10.0

    # Disqualifying conditions
    disq = [d.lower() for d in (profile.disqualifying_conditions or [])]
    desc = (company.company_description or "").lower()
    for cond in disq:
        if cond and cond in desc:
            return 0.0, True, f"Matched disqualifying condition: {cond}", "; ".join(reasons)

    return min(100.0, score), False, None, "; ".join(reasons)


def score_company(
    db: Session,
    company: Company,
    profile: SellerProfile,
    config: ScoringConfig | None = None,
    save_snapshot: bool = True,
) -> AccountScore:
    if config is None:
        config = ScoringConfig(seller_profile_id=profile.id)

    validate_weights({
        "icp_fit": config.weight_icp_fit,
        "pain_alignment": config.weight_pain_alignment,
        "buying_intent": config.weight_buying_intent,
        "urgency": config.weight_urgency,
        "commercial_potential": config.weight_commercial_potential,
    })

    sources = db.query(Source).filter(Source.company_id == company.id).all()
    evidence_items = db.query(Evidence).filter(Evidence.company_id == company.id).all()
    signals = db.query(BusinessSignal).filter(BusinessSignal.company_id == company.id).all()

    icp_fit, is_disq, disq_reason, icp_reason = compute_icp_fit(company, profile)

    # Pain Alignment (0-100)
    target_problems = [p.lower() for p in (profile.target_business_problems or [])]
    capabilities = [c.lower() for c in (profile.product_capabilities or [])]
    matched_problems = set()
    for ev in evidence_items:
        text = f"{ev.claim} {ev.claim_category}".lower()
        for prob in target_problems:
            if any(tok in text for tok in prob.split() if len(tok) > 3):
                matched_problems.add(prob)
    for sig in signals:
        for cap in (sig.related_capabilities or []):
            if cap.lower() in capabilities or any(c in cap.lower() for c in capabilities):
                matched_problems.add(sig.signal_category)

    pain_alignment = min(100.0, 25.0 + len(matched_problems) * 18.0) if (evidence_items or signals) else 20.0
    pain_reason = f"Mapped {len(matched_problems)} distinct relevant operational challenges/capabilities."

    # Buying Intent (0-100)
    if signals:
        weighted_intents = []
        for sig in signals:
            rw = compute_recency_weight(sig.event_date, half_life_days=config.signal_half_life_days)
            weighted_intents.append(sig.commercial_relevance * rw)
        buying_intent = min(100.0, (sum(weighted_intents) / len(weighted_intents)) * 1.15 + min(25.0, len(signals) * 5.0))
        intent_reason = f"Derived from {len(signals)} recency-weighted commercial signals."
    else:
        buying_intent = 15.0
        intent_reason = "No commercial buying signals detected yet."

    # Timing & Urgency (0-100)
    if signals:
        urgencies = [
            sig.urgency * compute_recency_weight(sig.event_date, half_life_days=config.signal_half_life_days)
            for sig in signals
        ]
        urgency = min(100.0, max(urgencies) * 0.7 + (sum(urgencies) / len(urgencies)) * 0.3)
        urgency_reason = "Based on peak and average recency-adjusted signal urgency."
    else:
        urgency = 20.0
        urgency_reason = "No time-sensitive milestones documented."

    # Commercial Potential (0-100) - clearly an estimate
    size_map = {"enterprise": 85.0, "mid-market": 65.0, "small": 35.0}
    base_pot = size_map.get((company.company_size or "").lower(), 60.0)
    seg_bonus = min(15.0, len(company.business_segments or []) * 4.0)
    commercial_potential = min(100.0, base_pot + seg_bonus)
    commercial_reason = f"Estimated from company scale ({company.company_size}) and {len(company.business_segments or [])} segments (estimate, not verified budget)."

    if is_disq:
        total_score = 0.0
    else:
        total_score = (
            config.weight_icp_fit * icp_fit
            + config.weight_pain_alignment * pain_alignment
            + config.weight_buying_intent * buying_intent
            + config.weight_urgency * urgency
            + config.weight_commercial_potential * commercial_potential
        )
    total_score = round(max(0.0, min(100.0, total_score)), 2)
    tier = determine_tier(total_score)

    confidence_score, requires_more, missing_indicators = calculate_confidence(
        sources,
        evidence_items,
        w_quality=config.conf_weight_source_quality,
        w_coverage=config.conf_weight_coverage,
        w_corroboration=config.conf_weight_corroboration,
        w_freshness=config.conf_weight_freshness,
    )

    prev_latest = (
        db.query(AccountScore)
        .filter(
            AccountScore.company_id == company.id,
            AccountScore.seller_profile_id == profile.id,
            AccountScore.is_latest == True,  # noqa: E712
        )
        .first()
    )
    delta = round(total_score - prev_latest.total_score, 2) if prev_latest else 0.0
    change_expl = (
        f"Score changed by {delta:+.2f} points from previous snapshot ({prev_latest.total_score})."
        if prev_latest
        else "Initial score calculation."
    )

    if save_snapshot and prev_latest:
        prev_latest.is_latest = False

    score_obj = AccountScore(
        company_id=company.id,
        seller_profile_id=profile.id,
        icp_fit_score=round(icp_fit, 2),
        pain_alignment_score=round(pain_alignment, 2),
        buying_intent_score=round(buying_intent, 2),
        urgency_score=round(urgency, 2),
        commercial_potential_score=round(commercial_potential, 2),
        total_score=total_score,
        tier=tier,
        confidence_score=confidence_score,
        requires_further_research=requires_more,
        is_disqualified=is_disq,
        disqualification_reason=disq_reason,
        dimension_explanations={
            "icp_fit": icp_reason,
            "pain_alignment": pain_reason,
            "buying_intent": intent_reason,
            "urgency": urgency_reason,
            "commercial_potential": commercial_reason,
        },
        evidence_references=[ev.id for ev in evidence_items[:15]],
        missing_info_indicators=missing_indicators,
        score_delta=delta,
        change_explanation=change_expl,
        is_latest=True,
    )

    if save_snapshot:
        db.add(score_obj)
        db.commit()
        db.refresh(score_obj)

    return score_obj
