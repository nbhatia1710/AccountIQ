from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.company import Company
from app.models.seller import ScoringConfig, SellerProfile
from app.schemas.seller import ScoringConfigUpdate, SellerProfileCreate, SellerProfileUpdate
from app.services.scoring_engine import score_company, validate_weights

router = APIRouter(tags=["Seller Profiles & Scoring"])


@router.get("/api/profiles")
def list_profiles(db: Session = Depends(get_db)):
    return db.query(SellerProfile).order_by(SellerProfile.id.asc()).all()


@router.post("/api/profiles", status_code=201)
def create_profile(payload: SellerProfileCreate, db: Session = Depends(get_db)):
    existing = db.query(SellerProfile).filter(SellerProfile.seller_company_name == payload.seller_company_name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Seller profile with this company name already exists")
    prof = SellerProfile(**payload.model_dump(), is_active=False)
    db.add(prof)
    db.flush()
    db.add(ScoringConfig(seller_profile_id=prof.id, name=f"{prof.seller_company_name} Config"))
    db.commit()
    db.refresh(prof)
    return prof


@router.patch("/api/profiles/{profile_id}")
def update_profile(profile_id: int, payload: SellerProfileUpdate, db: Session = Depends(get_db)):
    prof = db.query(SellerProfile).filter(SellerProfile.id == profile_id).first()
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(prof, k, v)
    prof.version += 1
    db.commit()
    db.refresh(prof)
    return prof


@router.post("/api/profiles/{profile_id}/activate")
def activate_profile(profile_id: int, db: Session = Depends(get_db)):
    prof = db.query(SellerProfile).filter(SellerProfile.id == profile_id).first()
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.query(SellerProfile).update({SellerProfile.is_active: False})
    prof.is_active = True
    db.commit()
    # Recalculate scores for all companies under newly activated profile
    cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == prof.id).first()
    for comp in db.query(Company).all():
        score_company(db, comp, prof, config=cfg, save_snapshot=True)
    return {"activated": prof.id, "seller_company_name": prof.seller_company_name}


@router.delete("/api/profiles/{profile_id}")
def delete_profile(profile_id: int, db: Session = Depends(get_db)):
    prof = db.query(SellerProfile).filter(SellerProfile.id == profile_id).first()
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found")
    if prof.is_active:
        raise HTTPException(status_code=400, detail="Cannot delete the currently active seller profile")
    db.delete(prof)
    db.commit()
    return {"deleted": True}


@router.get("/api/scoring/config")
def get_scoring_config(db: Session = Depends(get_db)):
    active = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    if not active:
        raise HTTPException(status_code=404, detail="No active profile")
    cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == active.id).first()
    return cfg


@router.patch("/api/scoring/config")
def update_scoring_config(payload: ScoringConfigUpdate, db: Session = Depends(get_db)):
    try:
        validate_weights({
            "icp_fit": payload.weight_icp_fit,
            "pain_alignment": payload.weight_pain_alignment,
            "buying_intent": payload.weight_buying_intent,
            "urgency": payload.weight_urgency,
            "commercial_potential": payload.weight_commercial_potential,
        })
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    active = db.query(SellerProfile).filter(SellerProfile.is_active == True).first()  # noqa: E712
    cfg = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == active.id).first()
    for k, v in payload.model_dump().items():
        setattr(cfg, k, v)
    db.commit()
    db.refresh(cfg)
    return cfg
