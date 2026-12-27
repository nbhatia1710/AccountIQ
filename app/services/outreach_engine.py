from sqlalchemy.orm import Session
from app.ai.validators import validate_outreach_quality
from app.models.company import BusinessSignal, Company, Evidence
from app.models.scoring import OutreachMessage
from app.models.seller import SellerProfile


def generate_outreach_message(
    db: Session,
    company: Company,
    profile: SellerProfile,
    persona_role: str = "Supply Chain Director",
    tone: str = "consultative",
    outreach_type: str = "Initial cold email",
) -> OutreachMessage:
    evidence_items = db.query(Evidence).filter(Evidence.company_id == company.id).limit(3).all()
    signals = db.query(BusinessSignal).filter(BusinessSignal.company_id == company.id).limit(2).all()
    ev_ids = [e.id for e in evidence_items]
    caps = profile.product_capabilities or ["Demand forecasting", "Inventory optimization"]

    signal_ref = signals[0].signal_category.lower() if signals else "operational efficiency"
    subject = f"{company.company_name}: {caps[0]} for {signal_ref}"
    alt_subjects = [
        f"Supporting {company.company_name}'s {signal_ref} goals",
        f"Quick question on {company.company_name}'s supply chain planning",
    ]

    if "LinkedIn" in outreach_type:
        body = (
            f"Hi — I noticed {company.company_name}'s recent focus on {signal_ref}. "
            f"At {profile.seller_company_name}, we help CPG {persona_role}s with {caps[0].lower()} and {caps[1].lower() if len(caps) > 1 else 'visibility'}. "
            f"Would you be open to connecting?"
        )
    else:
        body = (
            f"Hello,\n\n"
            f"Following {company.company_name}'s recent focus on {signal_ref} across its {company.subindustry or 'CPG'} network, "
            f"many {persona_role}s we speak with are looking to strengthen {caps[0].lower()} and {caps[1].lower() if len(caps) > 1 else 'inventory visibility'}.\n\n"
            f"At {profile.seller_company_name}, {profile.product_name} helps CPG teams connect demand, inventory, and distribution signals without replacing core ERPs.\n\n"
            f"Would you be open to a brief 15-minute conversation next week to explore whether this is relevant to {company.company_name}'s current priorities?\n\n"
            f"Best regards,\n{profile.sender_name}\n{profile.sender_role}, {profile.seller_company_name}"
        )

    q_score, q_breakdown, q_issues = validate_outreach_quality(body, company.company_name, ev_ids, caps)

    msg = OutreachMessage(
        company_id=company.id,
        seller_profile_id=profile.id,
        persona_role=persona_role,
        tone=tone,
        outreach_type=outreach_type,
        subject_line=subject,
        alternative_subjects=alt_subjects,
        body=body,
        supporting_evidence_ids=ev_ids,
        quality_score=q_score,
        quality_breakdown=q_breakdown,
        quality_issues=q_issues,
        is_approved=False,
        prompt_version="v1.0",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg
