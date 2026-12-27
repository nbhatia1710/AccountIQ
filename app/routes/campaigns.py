from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.campaign import Campaign, CampaignAccount
from app.services.campaign_engine import compute_campaign_analytics, update_pipeline_stage

router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])


class CampaignCreate(BaseModel):
    name: str
    description: str | None = None
    target_tier: str | None = "A"


class StageUpdate(BaseModel):
    company_id: int
    new_stage: str
    notes: str | None = None


@router.get("")
def list_campaigns(db: Session = Depends(get_db)):
    return db.query(Campaign).order_by(Campaign.id.asc()).all()


@router.post("", status_code=201)
def create_campaign(payload: CampaignCreate, db: Session = Depends(get_db)):
    camp = Campaign(name=payload.name, description=payload.description, target_tier=payload.target_tier)
    db.add(camp)
    db.commit()
    db.refresh(camp)
    return camp


@router.post("/{campaign_id}/accounts")
def assign_account(campaign_id: int, company_id: int, db: Session = Depends(get_db)):
    existing = db.query(CampaignAccount).filter(
        CampaignAccount.campaign_id == campaign_id,
        CampaignAccount.company_id == company_id,
    ).first()
    if existing:
        return existing
    link = CampaignAccount(campaign_id=campaign_id, company_id=company_id, current_stage="Discovered")
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.post("/{campaign_id}/stage")
def change_stage(campaign_id: int, payload: StageUpdate, db: Session = Depends(get_db)):
    try:
        return update_pipeline_stage(db, campaign_id, payload.company_id, payload.new_stage, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/{campaign_id}/analytics")
def campaign_analytics(campaign_id: int, db: Session = Depends(get_db)):
    return compute_campaign_analytics(db, campaign_id)
