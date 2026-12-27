from sqlalchemy.orm import Session
from app.models.company import BusinessSignal, Company, Evidence
from app.models.scoring import AccountStrategy, BuyerPersona
from app.models.seller import SellerProfile


def generate_account_strategy(db: Session, company: Company, profile: SellerProfile) -> AccountStrategy:
    evidence_items = db.query(Evidence).filter(Evidence.company_id == company.id).all()
    signals = db.query(BusinessSignal).filter(BusinessSignal.company_id == company.id).all()

    priorities = list({s.signal_category for s in signals[:4]}) or ["Operational efficiency", "Distribution visibility"]
    caps = (profile.product_capabilities or [])[:3] or ["Demand forecasting", "Inventory optimization"]
    pains = (profile.target_business_problems or [])[:3] or ["Inventory inefficiencies", "Forecasting challenges"]

    positioning = (
        f"Position {profile.seller_company_name} ({profile.product_name}) to help {company.company_name} "
        f"address {', '.join(pains[:2]).lower()} across its {company.subindustry or 'CPG'} operations."
    )

    strategy = AccountStrategy(
        company_id=company.id,
        seller_profile_id=profile.id,
        positioning_statement=positioning,
        key_business_priorities=priorities,
        top_pain_points=pains,
        recommended_capabilities=caps,
        value_hypotheses=[
            f"Illustrative hypothesis: {caps[0]} can support {company.company_name}'s {priorities[0].lower()} initiatives."
        ],
        recommended_departments=profile.target_departments or ["Supply Chain", "Operations"],
        discovery_questions=[
            f"How is demand forecasting currently managed across {company.company_name}'s product categories?",
            "What challenges arise when coordinating inventory across distribution channels?",
            "Which operational efficiency initiatives are currently prioritized?",
        ],
        potential_objections=["Existing ERP planning modules already cover basic reporting."],
        suggested_responses=[f"{profile.product_name} complements core ERPs with granular CPG demand and inventory intelligence."],
        recommended_channels=["Executive Email", "LinkedIn"],
        next_best_action=f"Initiate consultative outreach to {company.company_name}'s Supply Chain & Operations leadership.",
        research_gaps=["Internal system architecture and exact budget cycle remain unknown."] if len(evidence_items) < 4 else [],
        prompt_version="v1.0",
        provenance="demo_fixture" if company.provenance == "demo_fixture" else "live_generated",
    )
    db.add(strategy)

    # Ensure role-based personas exist (never fabricated employee names)
    existing_personas = db.query(BuyerPersona).filter(BuyerPersona.company_id == company.id).count()
    if existing_personas == 0:
        for role in (profile.target_buyer_personas or ["Chief Operating Officer", "Supply Chain Director"])[:4]:
            dept = "Supply Chain" if "Supply" in role else ("Procurement" if "Procurement" in role else "Operations")
            db.add(BuyerPersona(
                company_id=company.id,
                role_title=role,
                department=dept,
                priorities=priorities[:2],
                pain_points=pains[:2],
                messaging_angle=f"Align {caps[0]} with {role} KPIs.",
                is_role_based_only=True,
            ))

    db.commit()
    db.refresh(strategy)
    return strategy
