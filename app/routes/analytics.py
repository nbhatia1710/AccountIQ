from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.ai.validators import validate_outreach_quality
from app.config import settings
from app.database import get_db
from app.models.company import Company
from app.models.scoring import OutreachMessage
from app.models.seller import SellerProfile
from app.models.system import AppSetting, Report
from app.services.analytics_engine import get_ai_usage_analytics, get_overview_analytics, get_research_analytics

router = APIRouter(tags=["Analytics, Reports & Settings"])


class OutreachUpdate(BaseModel):
    subject_line: str | None = None
    body: str | None = None
    is_approved: bool | None = None


@router.patch("/api/outreach/{outreach_id}")
def update_outreach(outreach_id: int, payload: OutreachUpdate, db: Session = Depends(get_db)):
    msg = db.query(OutreachMessage).filter(OutreachMessage.id == outreach_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Outreach message not found")
    if payload.subject_line is not None:
        msg.subject_line = payload.subject_line
    if payload.body is not None:
        msg.body = payload.body
        comp = db.query(Company).filter(Company.id == msg.company_id).first()
        prof = db.query(SellerProfile).filter(SellerProfile.id == msg.seller_profile_id).first()
        q_score, q_bd, q_issues = validate_outreach_quality(
            msg.body,
            comp.company_name if comp else "",
            msg.supporting_evidence_ids or [],
            prof.product_capabilities if prof else [],
        )
        msg.quality_score = q_score
        msg.quality_breakdown = q_bd
        msg.quality_issues = q_issues
        msg.version += 1
    if payload.is_approved is not None:
        msg.is_approved = payload.is_approved
    db.commit()
    db.refresh(msg)
    return msg


@router.get("/api/reports/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep or not Path(rep.file_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(rep.file_path, media_type="application/pdf", filename=Path(rep.file_path).name)


@router.get("/api/analytics/overview")
def analytics_overview(db: Session = Depends(get_db)):
    return get_overview_analytics(db)


@router.get("/api/analytics/research")
def analytics_research(db: Session = Depends(get_db)):
    return get_research_analytics(db)


@router.get("/api/analytics/usage")
def analytics_usage(db: Session = Depends(get_db)):
    return get_ai_usage_analytics(db)


@router.get("/api/settings")
def get_settings(db: Session = Depends(get_db)):
    return {
        "operating_mode": settings.OPERATING_MODE,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "live_ai_model": settings.LIVE_AI_MODEL,
        "live_ai_configured": bool(settings.LIVE_AI_API_KEY),
        "research_max_articles": settings.RESEARCH_MAX_ARTICLES,
        "research_timeout_seconds": settings.RESEARCH_TIMEOUT_SECONDS,
    }


@router.get("/api/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "mode": settings.OPERATING_MODE}
