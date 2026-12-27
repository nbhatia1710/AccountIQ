from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.campaign import Campaign, CampaignAccount, Opportunity
from app.models.company import BusinessSignal, Company, ResearchJob, Source
from app.models.scoring import AccountScore
from app.models.seller import SellerProfile
from app.models.system import AIUsage


def get_overview_analytics(db: Session) -> dict:
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    total_accounts = db.query(Company).count()
    researched_accounts = db.query(Company).filter(Company.research_status == "completed").count()

    scores_q = db.query(AccountScore).filter(AccountScore.is_latest == True)  # noqa: E712
    if active_profile:
        scores_q = scores_q.filter(AccountScore.seller_profile_id == active_profile.id)
    scores = scores_q.all()

    avg_score = round(sum(s.total_score for s in scores) / len(scores), 1) if scores else 0.0
    avg_conf = round(sum(s.confidence_score for s in scores) / len(scores), 1) if scores else 0.0
    tier_counts = {"A": 0, "B": 0, "C": 0, "D": 0}
    for s in scores:
        tier_counts[s.tier] = tier_counts.get(s.tier, 0) + 1

    opps = db.query(Opportunity).all()
    unweighted_pipeline = sum(o.estimated_value_minor for o in opps if o.outcome == "open")
    weighted_pipeline = round(sum(o.estimated_value_minor * o.stage_probability for o in opps if o.outcome == "open"), 2)

    return {
        "total_accounts": total_accounts,
        "researched_accounts": researched_accounts,
        "qualified_accounts": tier_counts["A"] + tier_counts["B"],
        "high_priority_accounts": tier_counts["A"],
        "average_score": avg_score,
        "average_confidence": avg_conf,
        "tier_distribution": tier_counts,
        "total_signals": db.query(BusinessSignal).count(),
        "total_campaigns": db.query(Campaign).count(),
        "unweighted_pipeline_value": unweighted_pipeline,
        "weighted_pipeline_value": weighted_pipeline,
        "estimated_manual_hours_saved": round(researched_accounts * 1.5, 1),
    }


def get_research_analytics(db: Session) -> dict:
    total_sources = db.query(Source).count()
    usable_sources = db.query(Source).filter(Source.is_duplicate == False, Source.extraction_status == "success").count()  # noqa: E712
    dup_sources = db.query(Source).filter(Source.is_duplicate == True).count()  # noqa: E712
    jobs_total = db.query(ResearchJob).count()
    jobs_failed = db.query(ResearchJob).filter(ResearchJob.status == "failed").count()
    return {
        "total_sources": total_sources,
        "usable_sources": usable_sources,
        "duplicate_sources": dup_sources,
        "extraction_success_rate_pct": round((usable_sources / total_sources) * 100, 1) if total_sources > 0 else None,
        "research_jobs_total": jobs_total,
        "research_failures": jobs_failed,
    }


def get_ai_usage_analytics(db: Session) -> dict:
    rows = db.query(AIUsage).all()
    total_reqs = len(rows)
    cache_hits = sum(1 for r in rows if r.cache_hit)
    known_costs = [r.estimated_cost_usd for r in rows if r.estimated_cost_usd is not None]
    return {
        "total_requests": total_reqs,
        "cache_hits": cache_hits,
        "cache_misses": total_reqs - cache_hits,
        "total_estimated_cost_usd": round(sum(known_costs), 4) if known_costs else None,
    }
