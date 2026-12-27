from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.company import Company, ResearchJob
from app.models.seller import SellerProfile
from app.services.research_engine import run_research_job

router = APIRouter(prefix="/api/research", tags=["Research"])


class ResearchJobCreate(BaseModel):
    company_ids: list[int] = Field(..., min_length=1)
    depth: str = "standard"
    custom_urls: list[str] = Field(default_factory=list)
    custom_text: str | None = None
    fetch_live_web: bool = False


@router.post("/jobs", status_code=201)
async def create_research_jobs(payload: ResearchJobCreate, db: Session = Depends(get_db)):
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not profile:
        raise HTTPException(status_code=400, detail="No active seller profile")

    jobs = []
    for cid in payload.company_ids:
        comp = db.query(Company).filter(Company.id == cid).first()
        if not comp:
            continue
        job = ResearchJob(
            company_id=comp.id,
            seller_profile_id=profile.id,
            status="queued",
            depth=payload.depth,
            operating_mode=settings.OPERATING_MODE,
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        completed = await run_research_job(
            db, job, comp, profile,
            custom_urls=payload.custom_urls,
            custom_text=payload.custom_text,
            operating_mode=settings.OPERATING_MODE,
            fetch_live_web=payload.fetch_live_web,
        )
        jobs.append(completed)
    return jobs


@router.get("/jobs")
def list_research_jobs(db: Session = Depends(get_db)):
    return db.query(ResearchJob).order_by(ResearchJob.id.desc()).limit(50).all()


@router.get("/jobs/{job_id}")
def get_research_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/jobs/{job_id}/retry")
async def retry_research_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    comp = db.query(Company).filter(Company.id == job.company_id).first()
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    return await run_research_job(db, job, comp, profile, operating_mode=settings.OPERATING_MODE)
