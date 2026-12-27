from sqlalchemy.orm import Session
from app.models.campaign import Activity, Campaign, CampaignAccount, PipelineEvent
from app.models.company import Company


VALID_PIPELINE_STAGES = [
    "Discovered",
    "Research pending",
    "Researched",
    "Qualified",
    "Outreach ready",
    "Contacted",
    "Responded",
    "Meeting booked",
    "Opportunity created",
    "Won",
    "Lost",
    "Disqualified",
]


def update_pipeline_stage(
    db: Session,
    campaign_id: int,
    company_id: int,
    new_stage: str,
    notes: str | None = None,
) -> CampaignAccount:
    if new_stage not in VALID_PIPELINE_STAGES:
        raise ValueError(f"Invalid pipeline stage: {new_stage}")

    link = (
        db.query(CampaignAccount)
        .filter(CampaignAccount.campaign_id == campaign_id, CampaignAccount.company_id == company_id)
        .first()
    )
    if not link:
        link = CampaignAccount(campaign_id=campaign_id, company_id=company_id, current_stage="Discovered")
        db.add(link)
        db.flush()

    prev = link.current_stage
    link.current_stage = new_stage

    comp = db.query(Company).filter(Company.id == company_id).first()
    if comp:
        comp.campaign_status = new_stage

    db.add(PipelineEvent(
        campaign_id=campaign_id,
        company_id=company_id,
        previous_stage=prev,
        new_stage=new_stage,
        notes=notes,
    ))
    db.add(Activity(
        company_id=company_id,
        campaign_id=campaign_id,
        activity_type="stage_change",
        title=f"Stage updated: {prev} -> {new_stage}",
        description=notes,
    ))
    db.commit()
    db.refresh(link)
    return link


def compute_campaign_analytics(db: Session, campaign_id: int) -> dict:
    events = db.query(PipelineEvent).filter(PipelineEvent.campaign_id == campaign_id).all()
    contacted = {e.company_id for e in events if e.new_stage == "Contacted"}
    responded = {e.company_id for e in events if e.new_stage == "Responded"}
    meetings = {e.company_id for e in events if e.new_stage == "Meeting booked"}
    opps = {e.company_id for e in events if e.new_stage == "Opportunity created"}
    won = {e.company_id for e in events if e.new_stage == "Won"}
    lost = {e.company_id for e in events if e.new_stage == "Lost"}

    n_contacted = len(contacted)
    closed = len(won) + len(lost)

    return {
        "campaign_id": campaign_id,
        "accounts_contacted": n_contacted,
        "responses_received": len(responded),
        "meetings_booked": len(meetings),
        "opportunities_created": len(opps),
        "won_accounts": len(won),
        "lost_accounts": len(lost),
        "response_rate_pct": round((len(responded) / n_contacted) * 100, 1) if n_contacted > 0 else None,
        "meeting_conversion_rate_pct": round((len(meetings) / n_contacted) * 100, 1) if n_contacted > 0 else None,
        "opportunity_conversion_rate_pct": round((len(opps) / n_contacted) * 100, 1) if n_contacted > 0 else None,
        "win_rate_pct": round((len(won) / closed) * 100, 1) if closed > 0 else None,
    }
