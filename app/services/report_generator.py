from datetime import datetime, timezone
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.orm import Session
from app.config import settings
from app.models.company import BusinessSignal, Company, Evidence, Source
from app.models.scoring import AccountScore, AccountStrategy
from app.models.seller import SellerProfile
from app.models.system import Report
from app.utils.security import sanitize_filename


def generate_account_pdf(
    db: Session,
    company: Company,
    profile: SellerProfile,
    report_type: str = "one_pager",
) -> Report:
    safe_name = sanitize_filename(company.company_name.lower().replace(" ", "_"))
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"{safe_name}_{report_type}_{ts}.pdf"
    out_path = settings.EXPORTS_DIR / filename

    score = (
        db.query(AccountScore)
        .filter(AccountScore.company_id == company.id, AccountScore.seller_profile_id == profile.id, AccountScore.is_latest == True)  # noqa: E712
        .first()
    )
    signals = db.query(BusinessSignal).filter(BusinessSignal.company_id == company.id).limit(5).all()
    evidence_items = db.query(Evidence).filter(Evidence.company_id == company.id).limit(6).all()
    sources = db.query(Source).filter(Source.company_id == company.id).limit(6).all()
    strategy = db.query(AccountStrategy).filter(AccountStrategy.company_id == company.id, AccountStrategy.seller_profile_id == profile.id).first()

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"<b>AccountIQ Intelligence Brief: {company.company_name}</b>", styles["Title"]))
    story.append(Paragraph(f"Seller Profile: {profile.seller_company_name} ({profile.product_name}) | Provenance: {company.provenance}", styles["Normal"]))
    story.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("<b>1. Company Overview</b>", styles["Heading2"]))
    story.append(Paragraph(f"Industry: {company.industry} ({company.subindustry or 'N/A'}) | HQ: {company.headquarters or 'Unknown'} | Size: {company.company_size}", styles["Normal"]))
    if company.company_description:
        story.append(Paragraph(company.company_description, styles["Normal"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>2. Account Opportunity Score & Confidence</b>", styles["Heading2"]))
    if score:
        story.append(Paragraph(f"Total Score: <b>{score.total_score}/100 (Tier {score.tier})</b> | Evidence Confidence: <b>{score.confidence_score}/100</b>", styles["Normal"]))
        story.append(Paragraph(f"ICP Fit: {score.icp_fit_score} | Pain Alignment: {score.pain_alignment_score} | Buying Intent: {score.buying_intent_score} | Urgency: {score.urgency_score} | Commercial Potential (Est.): {score.commercial_potential_score}", styles["Normal"]))
    else:
        story.append(Paragraph("Not yet scored.", styles["Normal"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>3. Recent Business Signals</b>", styles["Heading2"]))
    for sig in signals:
        story.append(Paragraph(f"- [{sig.signal_category}] {sig.signal_title} (Strength: {sig.signal_strength})", styles["Normal"]))
    if not signals:
        story.append(Paragraph("No signals detected yet.", styles["Normal"]))
    story.append(Spacer(1, 8))

    if strategy:
        story.append(Paragraph("<b>4. Recommended Sales Strategy & Next Best Action</b>", styles["Heading2"]))
        story.append(Paragraph(strategy.positioning_statement, styles["Normal"]))
        story.append(Paragraph(f"<b>Next Best Action:</b> {strategy.next_best_action or 'Review evidence'}", styles["Normal"]))
        story.append(Spacer(1, 8))

    story.append(Paragraph("<b>5. Source References & Evidence</b>", styles["Heading2"]))
    for ev in evidence_items:
        story.append(Paragraph(f"- [EV-{ev.id}] ({ev.verification_status}): {ev.claim}", styles["Normal"]))
    for src in sources:
        story.append(Paragraph(f"- Source: {src.title} ({src.canonical_url})", styles["Normal"]))

    doc.build(story)

    report = Report(
        company_id=company.id,
        seller_profile_id=profile.id,
        report_type=report_type,
        title=f"{company.company_name} - {report_type.replace('_', ' ').title()}",
        file_path=str(out_path),
        provenance=company.provenance,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
