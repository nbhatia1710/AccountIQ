import hashlib
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import SessionLocal, init_db
from app.models.campaign import Activity, Campaign, CampaignAccount, Opportunity, PipelineEvent
from app.models.company import BusinessSignal, Company, CompanyAlias, Evidence, ResearchJob, Source
from app.models.scoring import AccountScore, AccountStrategy, BuyerPersona, OutreachMessage
from app.models.seller import ScoringConfig, SellerProfile
from app.models.system import AIUsage, AppSetting
from app.services.company_resolver import extract_domain, normalize_company_name
from app.services.scoring_engine import score_company

DEMO_COMPANIES = [
    ("Nestlé India", "Nestlé India Limited", "Nestlé S.A.", "https://www.nestle.in", "Food & Beverage", "Gurugram, India", ["India"], "Enterprise", ["Maggi", "Nescafé", "KitKat"], ["Prepared Dishes", "Milk & Nutrition", "Beverages"]),
    ("Hindustan Unilever", "Hindustan Unilever Limited", "Unilever PLC", "https://www.hul.co.in", "Personal & Home Care", "Mumbai, India", ["India"], "Enterprise", ["Dove", "Surf Excel", "Lifebuoy"], ["Home Care", "Beauty & Wellbeing", "Foods"]),
    ("PepsiCo India", "PepsiCo India Holdings Pvt. Ltd.", "PepsiCo, Inc.", "https://www.pepsicoindia.co.in", "Beverages & Snacks", "Gurugram, India", ["India"], "Enterprise", ["Lay's", "Kurkure", "Pepsi"], ["Snacks", "Beverages"]),
    ("Coca-Cola India", "Coca-Cola India Pvt. Ltd.", "The Coca-Cola Company", "https://www.coca-colacompany.com", "Beverages", "Gurugram, India", ["India"], "Enterprise", ["Coca-Cola", "Thums Up", "Maaza"], ["Sparkling Beverages", "Juices"]),
    ("Britannia Industries", "Britannia Industries Limited", "Wadia Group", "https://www.britannia.co.in", "Bakery & Dairy", "Bengaluru, India", ["India", "Middle East"], "Enterprise", ["Good Day", "Marie Gold", "Bourbon"], ["Biscuits", "Dairy", "Bread"]),
    ("ITC", "ITC Limited", None, "https://www.itcportal.com", "Diversified FMCG", "Kolkata, India", ["India", "Global"], "Enterprise", ["Aashirvaad", "Sunfeast", "Bingo!"], ["FMCG-Others", "Agri Business", "Paperboards"]),
    ("Dabur India", "Dabur India Limited", None, "https://www.dabur.com", "Ayurvedic & Personal Care", "Ghaziabad, India", ["India", "Middle East", "Africa"], "Enterprise", ["Dabur Chyawanprash", "Real", "Vatika"], ["Consumer Care", "Foods"]),
    ("Marico", "Marico Limited", None, "https://www.marico.com", "Personal Care & Foods", "Mumbai, India", ["India", "Southeast Asia"], "Enterprise", ["Parachute", "Saffola", "Livon"], ["Hair Care", "Edible Oils", "Foods"]),
    ("Godrej Consumer Products", "Godrej Consumer Products Limited", "Godrej Group", "https://www.godrejcp.com", "Home & Personal Care", "Mumbai, India", ["India", "Africa", "LATAM"], "Enterprise", ["Good Knight", "Cinthol", "HIT"], ["Household Insecticides", "Personal Wash"]),
    ("Tata Consumer Products", "Tata Consumer Products Limited", "Tata Group", "https://www.tataconsumer.com", "Food & Beverage", "Mumbai, India", ["India", "UK", "USA"], "Enterprise", ["Tata Tea", "Tata Salt", "Tetley"], ["India Beverages", "India Foods", "International"]),
    ("Colgate-Palmolive India", "Colgate-Palmolive (India) Limited", "Colgate-Palmolive Company", "https://www.colgatepalmolive.co.in", "Oral & Personal Care", "Mumbai, India", ["India"], "Enterprise", ["Colgate", "Palmolive"], ["Oral Care", "Personal Care"]),
    ("Procter & Gamble India", "Procter & Gamble Hygiene and Health Care Limited", "Procter & Gamble", "https://in.pg.com", "Personal & Health Care", "Mumbai, India", ["India"], "Enterprise", ["Whisper", "Vicks", "Ariel"], ["Feminine Care", "Health Care"]),
    ("Mondelez India", "Mondelez India Foods Private Limited", "Mondelez International", "https://www.mondelezinternationalsnacking.com", "Confectionery & Snacks", "Mumbai, India", ["India"], "Enterprise", ["Cadbury Dairy Milk", "Oreo", "Bournvita"], ["Chocolate", "Biscuits"]),
    ("Danone", "Danone S.A.", None, "https://www.danone.com", "Dairy & Nutrition", "Paris, France", ["Global", "Europe", "Asia"], "Enterprise", ["Activia", "Evian", "Aptamil"], ["EDP", "Specialized Nutrition", "Waters"]),
    ("Kraft Heinz", "The Kraft Heinz Company", None, "https://www.kraftheinzcompany.com", "Packaged Foods", "Chicago, USA", ["Global", "North America"], "Enterprise", ["Heinz", "Kraft", "Oscar Mayer"], ["Condiments", "Meals"]),
    ("General Mills", "General Mills, Inc.", None, "https://www.generalmills.com", "Packaged Foods", "Minneapolis, USA", ["Global", "North America", "India"], "Enterprise", ["Cheerios", "Häagen-Dazs", "Pillsbury"], ["North America Retail", "International"]),
    ("Reckitt", "Reckitt Benckiser Group plc", None, "https://www.reckitt.com", "Hygiene & Health", "Slough, UK", ["Global", "India", "Europe"], "Enterprise", ["Dettol", "Lysol", "Harpic"], ["Hygiene", "Health", "Nutrition"]),
    ("Emami", "Emami Limited", None, "https://www.emamiltd.in", "Personal & Healthcare", "Kolkata, India", ["India", "MENA"], "Mid-Market", ["BoroPlus", "Navratna", "Zandu"], ["Personal Care", "Healthcare"]),
    ("Patanjali Foods", "Patanjali Foods Limited", None, "https://www.patanjalifoods.com", "Edible Oils & FMCG", "Indore, India", ["India"], "Enterprise", ["Ruchi Gold", "Nutrela"], ["Edible Oils", "Food & FMCG"]),
    ("Varun Beverages", "Varun Beverages Limited", None, "https://www.varunbeverages.com", "Beverages Bottling", "Gurugram, India", ["India", "Africa"], "Enterprise", ["Pepsi Bottler", "Tropicana", "Sting"], ["Carbonated Soft Drinks", "Packaged Water"]),
    ("Parle Products", "Parle Products Pvt. Ltd.", None, "https://www.parleproducts.com", "Biscuits & Confectionery", "Mumbai, India", ["India", "Global"], "Enterprise", ["Parle-G", "Monaco", "Hide & Seek"], ["Biscuits", "Snacks"]),
    ("Amul", "Gujarat Cooperative Milk Marketing Federation Ltd.", None, "https://www.amul.com", "Dairy & Foods", "Anand, India", ["India", "Global"], "Enterprise", ["Amul Butter", "Amul Milk", "Amul Ice Cream"], ["Dairy", "Beverages"]),
    ("L'Oréal India", "L'Oréal India Pvt. Ltd.", "L'Oréal S.A.", "https://www.loreal.com", "Beauty & Cosmetics", "Mumbai, India", ["India"], "Enterprise", ["L'Oréal Paris", "Garnier", "Maybelline"], ["Consumer Products", "Luxe"]),
    ("Kimberly-Clark", "Kimberly-Clark Corporation", None, "https://www.kimberly-clark.com", "Personal Care", "Dallas, USA", ["Global", "India"], "Enterprise", ["Huggies", "Kleenex", "Kotex"], ["Personal Care", "Consumer Tissue"]),
    ("McCain Foods", "McCain Foods Limited", None, "https://www.mccain.com", "Frozen Foods", "Toronto, Canada", ["Global", "India"], "Mid-Market", ["McCain Fries", "McCain Smiles"], ["Frozen Potato", "Appetizers"]),
]

SIGNAL_TEMPLATES = [
    ("Manufacturing expansion", "New regional manufacturing capacity announced", "Company announced plans to expand regional production lines to support growing SKU demand.", "Supply chain visibility", 82, 85, 78),
    ("Distribution expansion", "Cold-chain and rural distribution network expansion", "Expanding direct-to-retailer distribution footprint across tier-2 and tier-3 markets.", "Distribution analytics", 78, 80, 72),
    ("Digital transformation", "Enterprise supply chain digitization initiative", "Initiated multi-year digital transformation program covering planning and fulfillment.", "Demand forecasting", 88, 90, 84),
    ("Inventory challenges", "Working capital and seasonal inventory balancing focus", "Management highlighted focus on reducing stockouts and excess inventory across channels.", "Inventory optimization", 84, 88, 80),
    ("Cost optimization", "Operational efficiency and margin protection program", "Launched cost optimization drive across procurement, logistics, and plant operations.", "Operational cost optimization", 76, 82, 74),
    ("Logistics investment", "Automated warehousing and hub-and-spoke logistics upgrade", "Investing in regional fulfillment hubs to improve on-time-in-full delivery rates.", "Supply chain visibility", 80, 79, 75),
    ("Procurement transformation", "Raw material sourcing diversification", "Modernizing supplier risk monitoring and procurement planning for key commodities.", "Procurement intelligence", 74, 77, 68),
    ("Sustainability initiatives", "Packaging waste and Scope 3 supply chain tracking", "Committed to reducing packaging waste and improving end-to-end material traceability.", "Waste reduction", 70, 72, 65),
]


def main():
    init_db()
    db = SessionLocal()
    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    try:
        # 1. Seller Profiles
        supplysync = db.query(SellerProfile).filter(SellerProfile.seller_company_name == "SupplySync Analytics").first()
        if not supplysync:
            supplysync = SellerProfile(
                seller_company_name="SupplySync Analytics",
                product_name="SupplySync Operational Intelligence Suite",
                product_description="AI-powered supply chain and operational intelligence software purpose-built for CPG/FMCG manufacturers and distributors.",
                product_capabilities=[
                    "Demand forecasting",
                    "Inventory optimization",
                    "Distribution analytics",
                    "Supply chain visibility",
                    "Manufacturing performance analytics",
                    "Waste reduction",
                    "Procurement intelligence",
                    "Operational cost optimization",
                ],
                value_propositions=[
                    "Unify multi-echelon inventory and demand signals across general trade, modern trade, and e-commerce.",
                    "Reduce manual planning cycles and improve forecast accuracy across seasonal SKUs.",
                    "Identify distribution bottlenecks and plant-level operational inefficiencies early.",
                ],
                target_business_problems=[
                    "Inventory inefficiencies",
                    "Forecasting challenges",
                    "Distribution complexity",
                    "Operational costs",
                    "Supply chain disruption",
                ],
                product_limitations=[
                    "Requires structured ERP or order-management exports for full deployment.",
                    "Not a standalone warehouse physical robotics controller.",
                ],
                target_industries=["CPG / FMCG", "Food & Beverage", "Personal & Home Care", "Dairy & Nutrition", "Beverages"],
                target_geographies=["India", "Global", "Southeast Asia", "Middle East"],
                target_company_sizes=["Mid-Market", "Enterprise"],
                target_departments=["Supply Chain", "Operations", "Procurement", "Technology", "Finance"],
                target_buyer_personas=["Chief Operating Officer", "Supply Chain Director", "Head of Procurement", "Chief Information Officer"],
                min_contract_value=1000000,
                max_contract_value=5000000,
                currency="INR",
                disqualifying_conditions=["defunct", "liquidated"],
                outreach_tone="consultative",
                sender_name="Aarav Mehta",
                sender_role="Enterprise Solutions Lead",
                is_active=True,
            )
            db.add(supplysync)
            db.flush()

            db.add(ScoringConfig(seller_profile_id=supplysync.id, name="SupplySync Default Config", is_active=True))

        packflow = db.query(SellerProfile).filter(SellerProfile.seller_company_name == "PackFlow Robotics").first()
        if not packflow:
            packflow = SellerProfile(
                seller_company_name="PackFlow Robotics",
                product_name="PackFlow Vision & Line Automation",
                product_description="Automated secondary packaging and quality inspection software for high-speed CPG bottling and food lines.",
                product_capabilities=["Manufacturing performance analytics", "Waste reduction", "Packaging line QA"],
                value_propositions=["Reduce packaging scrap and line changeover downtime."],
                target_business_problems=["Packaging waste", "Line downtime", "Manufacturing bottlenecks"],
                target_industries=["Food & Beverage", "Beverages", "CPG / FMCG"],
                target_geographies=["India", "Global"],
                target_company_sizes=["Enterprise"],
                target_departments=["Manufacturing", "Operations"],
                target_buyer_personas=["Manufacturing Operations Director", "Chief Operating Officer"],
                min_contract_value=2000000,
                max_contract_value=8000000,
                currency="INR",
                is_active=False,
            )
            db.add(packflow)
            db.flush()
            db.add(ScoringConfig(seller_profile_id=packflow.id, name="PackFlow Default Config", is_active=True))

        db.commit()

        # 2. Companies, Sources, Evidence, Signals
        created_companies = []
        for idx, item in enumerate(DEMO_COMPANIES, start=1):
            name, legal, parent, web, subind, hq, geos, size, brands, segs = item
            norm = normalize_company_name(name)
            comp = db.query(Company).filter(Company.normalized_name == norm).first()
            if not comp:
                comp = Company(
                    company_name=name,
                    normalized_name=norm,
                    legal_entity_name=legal,
                    parent_company=parent,
                    website=web,
                    domain=extract_domain(web),
                    industry="CPG / FMCG",
                    subindustry=subind,
                    headquarters=hq,
                    geographic_markets=geos,
                    company_size=size,
                    currency="INR" if "India" in hq else "USD",
                    company_description=f"{name} operates in {subind} across {', '.join(geos)} with key brands including {', '.join(brands)}.",
                    major_brands=brands,
                    business_segments=segs,
                    research_status="completed",
                    last_researched_at=now - timedelta(days=rng.randint(1, 20)),
                    account_owner="Aarav Mehta",
                    campaign_status=rng.choice(["Researched", "Qualified", "Outreach ready", "Contacted", "Responded"]),
                    tags=["demo", subind.lower().replace(" & ", "-").replace(" ", "-")],
                    provenance="demo_fixture",
                )
                db.add(comp)
                db.flush()

                db.add(CompanyAlias(company_id=comp.id, alias_name=legal, normalized_alias=normalize_company_name(legal)))

                # Create 2-3 synthetic sources & 4-5 evidence items per company (>= 100 evidence total)
                num_sources = 3 if idx <= 15 else 2
                ev_ids = []
                for s_idx in range(1, num_sources + 1):
                    days_ago = rng.randint(5, 110)
                    pub_dt = now - timedelta(days=days_ago)
                    fixture_url = f"fixture://accountiq/demo/{norm.replace(' ', '-')}/source-{s_idx}"
                    content = f"[SYNTHETIC DEMO FIXTURE] {name} quarterly operational update {s_idx}: Highlighted initiatives in {segs[0]} capacity, distribution reach, and supply chain efficiency."
                    src = Source(
                        company_id=comp.id,
                        title=f"[Demo Fixture] {name} Operational & Supply Chain Update #{s_idx}",
                        publisher=f"Demo CPG Wire {s_idx}",
                        canonical_url=fixture_url,
                        source_type="press_release" if s_idx == 1 else "news_article",
                        publication_date=pub_dt,
                        retrieved_at=now,
                        extracted_text=content,
                        content_hash=hashlib.sha256(content.encode()).hexdigest(),
                        relevance_score=round(rng.uniform(72.0, 95.0), 1),
                        product_relevance_score=round(rng.uniform(68.0, 92.0), 1),
                        source_quality="high" if s_idx == 1 else "medium",
                        extraction_status="success",
                        provenance="demo_fixture",
                    )
                    db.add(src)
                    db.flush()

                    # 2 evidence items per source -> ~130 evidence items
                    for e_idx in range(2):
                        tmpl = SIGNAL_TEMPLATES[(idx + s_idx + e_idx) % len(SIGNAL_TEMPLATES)]
                        ev = Evidence(
                            company_id=comp.id,
                            source_id=src.id,
                            claim=f"[Demo] {name}: {tmpl[1]}",
                            supporting_excerpt=f"Synthetic fixture excerpt: {name} is prioritizing {tmpl[0].lower()} across its {segs[0]} operations.",
                            claim_category=tmpl[0],
                            publication_date=pub_dt,
                            evidence_confidence=round(rng.uniform(70.0, 92.0), 1),
                            verification_status="Directly supported fact" if e_idx == 0 else "Supported inference",
                            extraction_method="demo_fixture",
                            prompt_version="v1.0",
                            provenance="demo_fixture",
                        )
                        db.add(ev)
                        db.flush()
                        ev_ids.append(ev.id)

                # 3 signals per company -> 75 signals (>= 60 required)
                for sig_idx in range(3):
                    tmpl = SIGNAL_TEMPLATES[(idx + sig_idx * 2) % len(SIGNAL_TEMPLATES)]
                    sig_days = rng.randint(4, 95)
                    sig = BusinessSignal(
                        company_id=comp.id,
                        signal_category=tmpl[0],
                        signal_title=f"{name}: {tmpl[1]}",
                        signal_description=tmpl[2],
                        supporting_evidence_ids=ev_ids[:2],
                        event_date=now - timedelta(days=sig_days),
                        detection_date=now,
                        signal_strength=float(tmpl[4] - rng.randint(0, 8)),
                        commercial_relevance=float(tmpl[5] - rng.randint(0, 8)),
                        urgency=float(tmpl[6] - rng.randint(0, 10)),
                        confidence=round(rng.uniform(72.0, 90.0), 1),
                        related_capabilities=[tmpl[3]],
                        suggested_next_action=f"Engage {name} Supply Chain & Operations leadership regarding {tmpl[3].lower()}.",
                        provenance="demo_fixture",
                    )
                    db.add(sig)

                # ResearchJob history
                db.add(ResearchJob(
                    company_id=comp.id,
                    seller_profile_id=supplysync.id,
                    status="completed",
                    depth="standard",
                    operating_mode="demo",
                    progress=100,
                    sources_collected=num_sources,
                    sources_failed=0,
                    duration_seconds=round(rng.uniform(0.4, 1.5), 2),
                    started_at=now - timedelta(days=1),
                    completed_at=now - timedelta(days=1),
                ))

            created_companies.append(comp)

        db.commit()

        # 3. Score all companies if not yet scored
        config = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == supplysync.id).first()
        for comp in created_companies:
            existing_score = db.query(AccountScore).filter(
                AccountScore.company_id == comp.id,
                AccountScore.seller_profile_id == supplysync.id,
            ).first()
            if not existing_score:
                # Create a historical snapshot first, then current snapshot
                old_score = score_company(db, comp, supplysync, config=config, save_snapshot=True)
                old_score.created_at = now - timedelta(days=14)
                old_score.total_score = max(30.0, round(old_score.total_score - 3.5, 2))
                db.commit()
                score_company(db, comp, supplysync, config=config, save_snapshot=True)

        # 4. Campaigns, Pipeline Events, Opportunities, Strategies, Outreach
        campaign_specs = [
            ("Q1 India CPG Supply Chain Modernization", "Target Tier A & B CPG leaders in India for demand forecasting and inventory optimization.", "A"),
            ("Beverage & Cold-Chain Distribution Drive", "Focus on beverage bottlers and dairy cooperatives expanding regional distribution.", "B"),
            ("Global FMCG Operational Cost Optimization", "Consultative outreach to global FMCG enterprises.", "A"),
        ]
        campaigns = []
        for cname, cdesc, ctier in campaign_specs:
            camp = db.query(Campaign).filter(Campaign.name == cname).first()
            if not camp:
                camp = Campaign(name=cname, description=cdesc, seller_profile_id=supplysync.id, status="active", target_tier=ctier)
                db.add(camp)
                db.flush()
            campaigns.append(camp)
        db.commit()

        stages = ["Discovered", "Researched", "Qualified", "Outreach ready", "Contacted", "Responded", "Meeting booked", "Opportunity created"]
        for i, comp in enumerate(created_companies[:15]):
            camp = campaigns[i % len(campaigns)]
            link = db.query(CampaignAccount).filter(
                CampaignAccount.campaign_id == camp.id,
                CampaignAccount.company_id == comp.id,
            ).first()
            if not link:
                stage = stages[min(len(stages) - 1, (i % 6) + 2)]
                db.add(CampaignAccount(campaign_id=camp.id, company_id=comp.id, current_stage=stage))
                db.add(PipelineEvent(campaign_id=camp.id, company_id=comp.id, previous_stage="Discovered", new_stage=stage, notes="Demo seed stage"))
                db.add(Activity(company_id=comp.id, campaign_id=camp.id, activity_type="research", title="Demo research completed", description="Synthetic demo evidence & signals indexed."))
                if stage in ("Meeting booked", "Opportunity created"):
                    db.add(Opportunity(
                        company_id=comp.id,
                        campaign_id=camp.id,
                        name=f"{comp.company_name} - SupplySync Pilot",
                        stage=stage,
                        estimated_value_minor=rng.choice([1500000, 2500000, 3500000]),
                        currency="INR",
                        stage_probability=0.50 if stage == "Opportunity created" else 0.30,
                        outcome="open",
                        is_simulated=1,
                    ))

        # Seed strategies, personas, and outreach for top 5 companies
        for comp in created_companies[:5]:
            if not db.query(AccountStrategy).filter(AccountStrategy.company_id == comp.id).first():
                db.add(AccountStrategy(
                    company_id=comp.id,
                    seller_profile_id=supplysync.id,
                    positioning_statement=f"Position SupplySync Analytics to help {comp.company_name} unify demand forecasting and multi-echelon inventory visibility across its {comp.subindustry} network.",
                    key_business_priorities=["Regional distribution expansion", "Working capital efficiency", "Forecast accuracy"],
                    top_pain_points=["Multi-channel demand volatility", "Inventory balancing across depots", "Manual planning latency"],
                    recommended_capabilities=["Demand forecasting", "Inventory optimization", "Supply chain visibility"],
                    value_hypotheses=["Illustrative hypothesis: Faster visibility into regional stockouts and replenishment cycles."],
                    recommended_departments=["Supply Chain", "Operations", "Technology"],
                    discovery_questions=[
                        f"How is demand forecasting currently coordinated across {comp.company_name}'s product categories?",
                        "What challenges arise when balancing inventory between regional plants and distribution hubs?",
                    ],
                    potential_objections=["We already use an ERP planning module."],
                    suggested_responses=["SupplySync complements existing ERPs by adding granular SKU-location demand sensing."],
                    recommended_channels=["Executive Email", "LinkedIn"],
                    next_best_action="Share tailored Supply Chain Intelligence brief with Supply Chain Director.",
                    research_gaps=["Exact ERP landscape not publicly disclosed."],
                    provenance="demo_fixture",
                ))
                db.add(BuyerPersona(
                    company_id=comp.id,
                    role_title="Supply Chain Director",
                    department="Supply Chain",
                    priorities=["On-time-in-full delivery", "Inventory turns"],
                    pain_points=["Regional stockouts", "Forecasting lag"],
                    messaging_angle="Operational visibility across distribution tiers",
                    is_role_based_only=True,
                ))
                db.add(OutreachMessage(
                    company_id=comp.id,
                    seller_profile_id=supplysync.id,
                    persona_role="Supply Chain Director",
                    tone="consultative",
                    outreach_type="Initial cold email",
                    subject_line=f"Supply chain visibility for {comp.company_name}'s {comp.subindustry} network",
                    alternative_subjects=[f"Supporting {comp.company_name}'s distribution & forecasting goals"],
                    body=f"Hello,\n\nFollowing {comp.company_name}'s recent operational and distribution updates, teams scaling multi-category CPG networks often look for sharper demand forecasting and inventory visibility.\n\nAt SupplySync Analytics, we help CPG operations teams connect plant, depot, and channel signals. Would you be open to a brief 15-minute conversation next week?\n\nBest regards,\nAarav Mehta",
                    quality_score=86.0,
                    quality_breakdown={"personalization": 22, "evidence": 21, "relevance": 18, "clarity": 13, "cta": 12},
                    is_approved=True,
                ))

        # AI Usage demo record
        if not db.query(AIUsage).first():
            db.add(AIUsage(provider="demo", model="deterministic-offline-v1", stage_name="full_demo_seed", input_tokens=0, output_tokens=0, estimated_cost_usd=0.0, cache_hit=1, duration_seconds=0.12))

        # Default app settings
        if not db.query(AppSetting).filter(AppSetting.key == "operating_mode").first():
            db.add(AppSetting(key="operating_mode", value={"mode": "demo"}))

        db.commit()
        print(f"Demo seed complete: {len(created_companies)} accounts, 2 seller profiles, 3 campaigns.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
