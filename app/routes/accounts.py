import csv
import io
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.company import BusinessSignal, Company, Evidence, Source
from app.models.scoring import AccountScore, AccountStrategy, OutreachMessage
from app.models.seller import ScoringConfig, SellerProfile
from app.models.system import Report
from app.schemas.account import CompanyCreate, CompanyOut, CompanyUpdate
from app.services.company_resolver import extract_domain, find_duplicate_company, normalize_company_name
from app.services.outreach_engine import generate_outreach_message
from app.services.report_generator import generate_account_pdf
from app.services.scoring_engine import score_company
from app.services.strategy_engine import generate_account_strategy
from app.utils.security import sanitize_csv_cell, sanitize_filename

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])


def _enrich_company_out(db: Session, comp: Company, active_profile_id: int | None) -> CompanyOut:
    score_q = db.query(AccountScore).filter(AccountScore.company_id == comp.id, AccountScore.is_latest == True)  # noqa: E712
    if active_profile_id:
        score_q = score_q.filter(AccountScore.seller_profile_id == active_profile_id)
    latest_score = score_q.first()
    latest_sig = db.query(BusinessSignal).filter(BusinessSignal.company_id == comp.id).order_by(BusinessSignal.id.desc()).first()
    out = CompanyOut.model_validate(comp)
    if latest_score:
        out.latest_score = latest_score.total_score
        out.latest_tier = latest_score.tier
        out.latest_confidence = latest_score.confidence_score
    if latest_sig:
        out.latest_signal_title = latest_sig.signal_title
    return out


@router.get("", response_model=list[CompanyOut])
def list_accounts(
    search: str | None = None,
    tier: str | None = None,
    industry: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    q = db.query(Company)
    if search:
        like = f"%{search}%"
        q = q.filter(Company.company_name.ilike(like) | Company.subindustry.ilike(like))
    if industry:
        q = q.filter(Company.industry.ilike(f"%{industry}%"))
    companies = q.order_by(Company.id.asc()).offset(offset).limit(limit).all()
    results = [_enrich_company_out(db, c, active_profile.id if active_profile else None) for c in companies]
    if tier:
        results = [r for r in results if r.latest_tier == tier]
    return results


@router.post("", response_model=CompanyOut, status_code=201)
def create_account(payload: CompanyCreate, db: Session = Depends(get_db)):
    dup = find_duplicate_company(db, payload.company_name, payload.website)
    if dup:
        raise HTTPException(status_code=409, detail=f"Duplicate company detected: {dup.company_name} (ID {dup.id})")
    comp = Company(
        **payload.model_dump(),
        normalized_name=normalize_company_name(payload.company_name),
        domain=extract_domain(payload.website),
        provenance="user_created",
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if active_profile:
        cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == active_profile.id).first()
        score_company(db, comp, active_profile, config=cfg, save_snapshot=True)
    return _enrich_company_out(db, comp, active_profile.id if active_profile else None)


@router.post("/import")
async def import_accounts_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "company_name" not in reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV must contain 'company_name' column")

    created, skipped = 0, 0
    for row in reader:
        name = (row.get("company_name") or "").strip()
        if not name:
            skipped += 1
            continue
        if find_duplicate_company(db, name, row.get("website")):
            skipped += 1
            continue
        comp = Company(
            company_name=name,
            normalized_name=normalize_company_name(name),
            legal_entity_name=row.get("legal_entity_name"),
            parent_company=row.get("parent_company"),
            website=row.get("website"),
            domain=extract_domain(row.get("website")),
            industry=row.get("industry") or "CPG / FMCG",
            subindustry=row.get("subindustry"),
            headquarters=row.get("headquarters"),
            company_size=row.get("company_size") or "Enterprise",
            provenance="csv_import",
        )
        db.add(comp)
        created += 1
    db.commit()
    return {"created": created, "skipped": skipped}


@router.get("/export")
def export_accounts_csv(db: Session = Depends(get_db)):
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    companies = db.query(Company).order_by(Company.id.asc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Company Name", "Industry", "Subindustry", "Headquarters", "Size", "Score", "Tier", "Confidence", "Status"])
    for c in companies:
        enriched = _enrich_company_out(db, c, active_profile.id if active_profile else None)
        writer.writerow([
            c.id,
            sanitize_csv_cell(c.company_name),
            sanitize_csv_cell(c.industry),
            sanitize_csv_cell(c.subindustry),
            sanitize_csv_cell(c.headquarters),
            sanitize_csv_cell(c.company_size),
            enriched.latest_score or "",
            enriched.latest_tier or "",
            enriched.latest_confidence or "",
            sanitize_csv_cell(c.campaign_status),
        ])
    buf.seek(0)
    filename = sanitize_filename("accountiq_accounts_export.csv")
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{company_id}", response_model=CompanyOut)
def get_account(company_id: int, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Account not found")
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    return _enrich_company_out(db, comp, active_profile.id if active_profile else None)


@router.patch("/{company_id}", response_model=CompanyOut)
def update_account(company_id: int, payload: CompanyUpdate, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Account not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(comp, k, v)
    if payload.company_name:
        comp.normalized_name = normalize_company_name(payload.company_name)
    if payload.website is not None:
        comp.domain = extract_domain(payload.website)
    db.commit()
    db.refresh(comp)
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    return _enrich_company_out(db, comp, active_profile.id if active_profile else None)


@router.delete("/{company_id}")
def delete_account(company_id: int, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Account not found")
    db.delete(comp)
    db.commit()
    return {"deleted": True, "id": company_id}


@router.get("/{company_id}/sources")
def get_account_sources(company_id: int, db: Session = Depends(get_db)):
    return db.query(Source).filter(Source.company_id == company_id).all()


@router.get("/{company_id}/evidence")
def get_account_evidence(company_id: int, db: Session = Depends(get_db)):
    return db.query(Evidence).filter(Evidence.company_id == company_id).all()


@router.get("/{company_id}/signals")
def get_account_signals(company_id: int, db: Session = Depends(get_db)):
    return db.query(BusinessSignal).filter(BusinessSignal.company_id == company_id).order_by(BusinessSignal.event_date.desc()).all()


@router.get("/{company_id}/score")
def get_account_score(company_id: int, db: Session = Depends(get_db)):
    active_profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    q = db.query(AccountScore).filter(AccountScore.company_id == company_id, AccountScore.is_latest == True)  # noqa: E712
    if active_profile:
        q = q.filter(AccountScore.seller_profile_id == active_profile.id)
    score = q.first()
    if not score:
        raise HTTPException(status_code=404, detail="Score not found")
    return score


@router.get("/{company_id}/score-history")
def get_account_score_history(company_id: int, db: Session = Depends(get_db)):
    return db.query(AccountScore).filter(AccountScore.company_id == company_id).order_by(AccountScore.created_at.desc()).all()


@router.post("/{company_id}/rescore")
def rescore_account(company_id: int, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Account not found")
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not profile:
        raise HTTPException(status_code=400, detail="No active seller profile")
    cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == profile.id).first()
    return score_company(db, comp, profile, config=cfg, save_snapshot=True)


@router.get("/{company_id}/strategy")
def get_account_strategy(company_id: int, db: Session = Depends(get_db)):
    strat = db.query(AccountStrategy).filter(AccountStrategy.company_id == company_id).order_by(AccountStrategy.id.desc()).first()
    if not strat:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strat


@router.post("/{company_id}/strategy/generate")
def generate_strategy_endpoint(company_id: int, db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not comp or not profile:
        raise HTTPException(status_code=404, detail="Company or active profile not found")
    return generate_account_strategy(db, comp, profile)


@router.get("/{company_id}/outreach")
def get_account_outreach(company_id: int, db: Session = Depends(get_db)):
    return db.query(OutreachMessage).filter(OutreachMessage.company_id == company_id).order_by(OutreachMessage.id.desc()).all()


@router.post("/{company_id}/outreach/generate")
def generate_outreach_endpoint(
    company_id: int,
    persona_role: str = "Supply Chain Director",
    tone: str = "consultative",
    outreach_type: str = "Initial cold email",
    db: Session = Depends(get_db),
):
    comp = db.query(Company).filter(Company.id == company_id).first()
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not comp or not profile:
        raise HTTPException(status_code=404, detail="Company or active profile not found")
    return generate_outreach_message(db, comp, profile, persona_role=persona_role, tone=tone, outreach_type=outreach_type)


@router.post("/{company_id}/reports")
def create_account_report(company_id: int, report_type: str = "one_pager", db: Session = Depends(get_db)):
    comp = db.query(Company).filter(Company.id == company_id).first()
    profile = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not comp or not profile:
        raise HTTPException(status_code=404, detail="Company or active profile not found")
    return generate_account_pdf(db, comp, profile, report_type=report_type)
