from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.campaign import Campaign, CampaignAccount
from app.models.company import BusinessSignal, Company, Evidence, ResearchJob
from app.models.scoring import AccountScore, AccountStrategy, OutreachMessage
from app.models.seller import ScoringConfig, SellerProfile
from app.models.system import Report
from app.routes.accounts import _enrich_company_out
from app.services.analytics_engine import get_ai_usage_analytics, get_overview_analytics, get_research_analytics
from app.services.campaign_engine import VALID_PIPELINE_STAGES

templates = Jinja2Templates(directory="templates")
router = APIRouter(include_in_schema=False)


def _base_ctx(db: Session, page_title: str, active_nav: str) -> dict:
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    return {
        "page_title": page_title,
        "active_nav": active_nav,
        "active_profile": active_profile,
        "operating_mode": settings.OPERATING_MODE,
    }


@router.get("/")
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Overview Dashboard", "overview")
    overview = get_overview_analytics(db)
    active_profile = ctx["active_profile"]
    scores_q = db.query(AccountScore).filter(AccountScore.is_latest == True)  # noqa: E712
    if active_profile:
        scores_q = scores_q.filter(AccountScore.seller_profile_id == active_profile.id)
    top_scores = scores_q.order_by(AccountScore.total_score.desc()).limit(8).all()
    top_accounts = [{"company": s.company, "score": s} for s in top_scores if s.company]
    recent_signals = db.query(BusinessSignal).order_by(BusinessSignal.id.desc()).limit(8).all()
    ctx.update({"request": request, "overview": overview, "top_accounts": top_accounts, "recent_signals": recent_signals})
    return templates.TemplateResponse("dashboard.html", ctx)


@router.get("/accounts")
def accounts_page(request: Request, search: str | None = None, tier: str | None = None, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Accounts", "accounts")
    active_profile = ctx["active_profile"]
    q = db.query(Company)
    if search:
        q = q.filter(Company.company_name.ilike(f"%{search}%") | Company.subindustry.ilike(f"%{search}%"))
    accounts = [_enrich_company_out(db, c, active_profile.id if active_profile else None) for c in q.order_by(Company.id.asc()).all()]
    if tier:
        accounts = [a for a in accounts if a.latest_tier == tier]
    ctx.update({"request": request, "accounts": accounts, "search": search, "tier": tier})
    return templates.TemplateResponse("accounts.html", ctx)


@router.get("/accounts/{company_id}")
def account_detail_page(request: Request, company_id: int, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Account not found")
    ctx = _base_ctx(db, comp.company_name, "accounts")
    active_profile = ctx["active_profile"]
    score = db.query(AccountScore).filter(
        AccountScore.company_id == company_id,
        AccountScore.is_latest == True,  # noqa: E712
        AccountScore.seller_profile_id == (active_profile.id if active_profile else 0),
    ).first()
    evidence = db.query(Evidence).filter(Evidence.company_id == company_id).all()
    signals = db.query(BusinessSignal).filter(BusinessSignal.company_id == company_id).order_by(BusinessSignal.event_date.desc()).all()
    strategy = db.query(AccountStrategy).filter(AccountStrategy.company_id == company_id).order_by(AccountStrategy.id.desc()).first()
    outreach = db.query(OutreachMessage).filter(OutreachMessage.company_id == company_id).order_by(OutreachMessage.id.desc()).all()
    ctx.update({
        "request": request, "company": comp, "score": score,
        "evidence": evidence, "signals": signals, "strategy": strategy, "outreach": outreach,
    })
    return templates.TemplateResponse("account_detail.html", ctx)


@router.get("/research")
def research_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Research Center", "research")
    companies = db.query(Company).order_by(Company.company_name.asc()).all()
    jobs = db.query(ResearchJob).order_by(ResearchJob.id.desc()).limit(30).all()
    ctx.update({"request": request, "companies": companies, "jobs": jobs})
    return templates.TemplateResponse("research.html", ctx)


@router.get("/icp")
def icp_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "ICP Builder", "icp")
    profiles = db.query(SellerProfile).order_by(SellerProfile.id.asc()).all()
    active_profile = ctx["active_profile"]
    cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == active_profile.id).first() if active_profile else None
    ctx.update({"request": request, "profiles": profiles, "scoring_config": cfg})
    return templates.TemplateResponse("icp.html", ctx)


@router.get("/matrix")
def matrix_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Opportunity Matrix", "matrix")
    active_profile = ctx["active_profile"]
    q = db.query(AccountScore).filter(AccountScore.is_latest == True)  # noqa: E712
    if active_profile:
        q = q.filter(AccountScore.seller_profile_id == active_profile.id)
    points = [
        {
            "id": s.company_id,
            "name": s.company.company_name,
            "icp_fit": s.icp_fit_score,
            "buying_intent": s.buying_intent_score,
            "total_score": s.total_score,
            "tier": s.tier,
        }
        for s in q.all() if s.company
    ]
    ctx.update({"request": request, "points": points})
    return templates.TemplateResponse("matrix.html", ctx)


@router.get("/signals")
def signals_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Business Signals", "signals")
    signals = db.query(BusinessSignal).order_by(BusinessSignal.id.desc()).limit(100).all()
    ctx.update({"request": request, "signals": signals})
    return templates.TemplateResponse("signals.html", ctx)


@router.get("/outreach")
def outreach_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Outreach Studio", "outreach")
    companies = db.query(Company).order_by(Company.company_name.asc()).all()
    messages = db.query(OutreachMessage).order_by(OutreachMessage.id.desc()).limit(20).all()
    ctx.update({"request": request, "companies": companies, "messages": messages})
    return templates.TemplateResponse("outreach.html", ctx)


@router.get("/campaigns")
def campaigns_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Campaigns & Pipeline", "campaigns")
    campaigns = db.query(Campaign).order_by(Campaign.id.asc()).all()
    links = db.query(CampaignAccount).order_by(CampaignAccount.id.desc()).all()
    ctx.update({"request": request, "campaigns": campaigns, "links": links, "stages": VALID_PIPELINE_STAGES})
    return templates.TemplateResponse("campaigns.html", ctx)


@router.get("/analytics")
def analytics_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Business Analytics", "analytics")
    ctx.update({
        "request": request,
        "overview": get_overview_analytics(db),
        "research": get_research_analytics(db),
        "usage": get_ai_usage_analytics(db),
    })
    return templates.TemplateResponse("analytics.html", ctx)


@router.get("/reports")
def reports_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Reports", "reports")
    companies = db.query(Company).order_by(Company.company_name.asc()).all()
    reports = db.query(Report).order_by(Report.id.desc()).all()
    ctx.update({"request": request, "companies": companies, "reports": reports})
    return templates.TemplateResponse("reports.html", ctx)


@router.get("/settings")
def settings_page(request: Request, db: Session = Depends(get_db)):
    ctx = _base_ctx(db, "Settings", "settings")
    ctx.update({
        "request": request,
        "settings_data": {
            "operating_mode": settings.OPERATING_MODE,
            "ollama_base_url": settings.OLLAMA_BASE_URL,
            "ollama_model": settings.OLLAMA_MODEL,
            "live_ai_model": settings.LIVE_AI_MODEL,
            "live_ai_configured": bool(settings.LIVE_AI_API_KEY),
            "research_max_articles": settings.RESEARCH_MAX_ARTICLES,
            "research_timeout_seconds": settings.RESEARCH_TIMEOUT_SECONDS,
        },
    })
    return templates.TemplateResponse("settings.html", ctx)
