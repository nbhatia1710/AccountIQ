from datetime import datetime, timezone
import time
from sqlalchemy.orm import Session
from app.models.company import BusinessSignal, Company, Evidence, ResearchJob, Source
from app.models.seller import ScoringConfig, SellerProfile
from app.research.adapters.rss_adapter import fetch_company_rss_news
from app.research.collector import fetch_public_url
from app.research.deduplicator import is_duplicate_source
from app.research.extractor import compute_content_hash, extract_clean_text
from app.research.relevance import calculate_relevance
from app.services.scoring_engine import score_company


async def run_research_job(
    db: Session,
    job: ResearchJob,
    company: Company,
    profile: SellerProfile,
    custom_urls: list[str] | None = None,
    custom_text: str | None = None,
    operating_mode: str = "demo",
    fetch_live_web: bool = False,
) -> ResearchJob:
    start = time.time()
    job.status = "running"
    job.started_at = datetime.now(timezone.utc)
    job.progress = 10
    db.commit()

    collected = 0
    failed = 0
    errors: list[str] = []

    try:
        # 1. Process custom text if provided
        if custom_text and custom_text.strip():
            c_hash = compute_content_hash(custom_text)
            if not is_duplicate_source(db, company.id, f"manual://{company.id}/{c_hash[:12]}", c_hash):
                comp_rel, prod_rel = calculate_relevance(custom_text, company.company_name, profile.product_capabilities or [])
                src = Source(
                    company_id=company.id,
                    title=f"User-provided research text for {company.company_name}",
                    publisher="User Provided",
                    canonical_url=f"manual://{company.id}/{c_hash[:12]}",
                    source_type="user_text",
                    publication_date=datetime.now(timezone.utc),
                    extracted_text=custom_text[:20000],
                    content_hash=c_hash,
                    relevance_score=comp_rel,
                    product_relevance_score=prod_rel,
                    source_quality="medium",
                    extraction_status="success",
                    provenance="live_public",
                )
                db.add(src)
                db.flush()
                ev = Evidence(
                    company_id=company.id,
                    source_id=src.id,
                    claim=f"{company.company_name} operational update from provided research text.",
                    supporting_excerpt=custom_text[:300],
                    claim_category="Operational development",
                    publication_date=datetime.now(timezone.utc),
                    evidence_confidence=75.0,
                    verification_status="Directly supported fact",
                    extraction_method="user_text",
                    provenance="live_public",
                )
                db.add(ev)
                collected += 1

        # 2. Process custom URLs if provided
        for url in (custom_urls or []):
            ok, final_or_err, raw_html = await fetch_public_url(url)
            if not ok:
                failed += 1
                errors.append(f"{url}: {final_or_err}")
                continue
            title, clean_text = extract_clean_text(raw_html)
            c_hash = compute_content_hash(clean_text)
            if is_duplicate_source(db, company.id, final_or_err, c_hash):
                continue
            comp_rel, prod_rel = calculate_relevance(clean_text, company.company_name, profile.product_capabilities or [])
            src = Source(
                company_id=company.id,
                title=title,
                publisher="Public Web",
                canonical_url=final_or_err,
                source_type="web_page",
                publication_date=datetime.now(timezone.utc),
                extracted_text=clean_text,
                content_hash=c_hash,
                relevance_score=comp_rel,
                product_relevance_score=prod_rel,
                source_quality="medium",
                extraction_status="success",
                provenance="live_public",
            )
            db.add(src)
            db.flush()
            ev = Evidence(
                company_id=company.id,
                source_id=src.id,
                claim=f"Public source '{title}' mentions {company.company_name}.",
                supporting_excerpt=clean_text[:300],
                claim_category="Public web source",
                publication_date=datetime.now(timezone.utc),
                evidence_confidence=70.0,
                verification_status="Directly supported fact",
                extraction_method="html_extractor",
                provenance="live_public",
            )
            db.add(ev)
            collected += 1

        # 3. Live Web & RSS Discovery (when fetch_live_web=True or operating_mode != "demo")
        if fetch_live_web or operating_mode != "demo":
            if company.website:
                ok, final_or_err, raw_html = await fetch_public_url(company.website)
                if ok:
                    title, clean_text = extract_clean_text(raw_html)
                    c_hash = compute_content_hash(clean_text)
                    if not is_duplicate_source(db, company.id, final_or_err, c_hash):
                        comp_rel, prod_rel = calculate_relevance(clean_text, company.company_name, profile.product_capabilities or [])
                        src = Source(
                            company_id=company.id,
                            title=title,
                            publisher=company.domain or "Company Website",
                            canonical_url=final_or_err,
                            source_type="company_website",
                            publication_date=datetime.now(timezone.utc),
                            extracted_text=clean_text,
                            content_hash=c_hash,
                            relevance_score=comp_rel,
                            product_relevance_score=prod_rel,
                            source_quality="high",
                            extraction_status="success",
                            provenance="live_public",
                        )
                        db.add(src)
                        db.flush()
                        db.add(Evidence(
                            company_id=company.id,
                            source_id=src.id,
                            claim=f"Official website content retrieved for {company.company_name}.",
                            supporting_excerpt=clean_text[:300],
                            claim_category="Company overview",
                            publication_date=datetime.now(timezone.utc),
                            evidence_confidence=80.0,
                            verification_status="Directly supported fact",
                            extraction_method="html_extractor",
                            provenance="live_public",
                        ))
                        collected += 1
                else:
                    failed += 1
                    errors.append(f"{company.website}: {final_or_err}")

            rss_items = await fetch_company_rss_news(company.company_name, max_items=5)
            for item in rss_items:
                url = item.get("url") or ""
                if not url:
                    continue
                _, clean_summary = extract_clean_text(item.get("summary") or item.get("title", ""))
                c_hash = compute_content_hash(clean_summary or item["title"])
                if is_duplicate_source(db, company.id, url, c_hash):
                    continue
                comp_rel, prod_rel = calculate_relevance(clean_summary, company.company_name, profile.product_capabilities or [])
                src = Source(
                    company_id=company.id,
                    title=item["title"],
                    publisher=item["publisher"],
                    canonical_url=url,
                    source_type="rss_news",
                    publication_date=item["published_dt"],
                    extracted_text=clean_summary,
                    content_hash=c_hash,
                    relevance_score=comp_rel,
                    product_relevance_score=prod_rel,
                    source_quality="medium",
                    extraction_status="success",
                    provenance="live_public",
                )
                db.add(src)
                db.flush()
                db.add(Evidence(
                    company_id=company.id,
                    source_id=src.id,
                    claim=item["title"],
                    supporting_excerpt=clean_summary[:300] or item["title"],
                    claim_category="Public news",
                    publication_date=item["published_dt"],
                    evidence_confidence=72.0,
                    verification_status="Directly supported fact",
                    extraction_method="rss_adapter",
                    provenance="live_public",
                ))
                collected += 1

        # 4. Demo mode deterministic fixture enrichment if no custom inputs and not live web
        elif operating_mode == "demo" and not custom_urls and not custom_text:
            fixture_url = f"fixture://accountiq/demo/{company.normalized_name.replace(' ', '-')}/refresh-{job.id}"
            text = f"[SYNTHETIC DEMO FIXTURE] {company.company_name} continues supply chain modernization and distribution network optimization across {company.headquarters or 'key markets'}."
            c_hash = compute_content_hash(text)
            if not is_duplicate_source(db, company.id, fixture_url, c_hash):
                src = Source(
                    company_id=company.id,
                    title=f"[Demo Fixture] {company.company_name} Refresh Brief",
                    publisher="Demo CPG Wire",
                    canonical_url=fixture_url,
                    source_type="press_release",
                    publication_date=datetime.now(timezone.utc),
                    extracted_text=text,
                    content_hash=c_hash,
                    relevance_score=88.0,
                    product_relevance_score=84.0,
                    source_quality="high",
                    extraction_status="success",
                    provenance="demo_fixture",
                )
                db.add(src)
                db.flush()
                ev = Evidence(
                    company_id=company.id,
                    source_id=src.id,
                    claim=f"[Demo] {company.company_name} is prioritizing supply chain modernization.",
                    supporting_excerpt=text,
                    claim_category="Supply chain modernization",
                    publication_date=datetime.now(timezone.utc),
                    evidence_confidence=82.0,
                    verification_status="Directly supported fact",
                    extraction_method="demo_fixture",
                    provenance="demo_fixture",
                )
                db.add(ev)
                db.flush()
                db.add(BusinessSignal(
                    company_id=company.id,
                    signal_category="Supply chain modernization",
                    signal_title=f"{company.company_name}: Supply chain visibility & planning refresh",
                    signal_description="Detected during demo research refresh.",
                    supporting_evidence_ids=[ev.id],
                    event_date=datetime.now(timezone.utc),
                    signal_strength=80.0,
                    commercial_relevance=82.0,
                    urgency=74.0,
                    confidence=82.0,
                    related_capabilities=["Supply chain visibility", "Demand forecasting"],
                    suggested_next_action=f"Review refreshed score and outreach for {company.company_name}.",
                    provenance="demo_fixture",
                ))
                collected += 1

        company.research_status = "completed" if failed == 0 else "partial"
        company.last_researched_at = datetime.now(timezone.utc)
        db.commit()

        config = db.query(ScoringConfig).filter(ScoringConfig.seller_profile_id == profile.id).first()
        score_company(db, company, profile, config=config, save_snapshot=True)

        job.status = "completed" if failed == 0 else ("partial" if collected > 0 else "failed")
        job.progress = 100
        job.sources_collected = collected
        job.sources_failed = failed
        job.error_summary = "; ".join(errors) if errors else None
        job.duration_seconds = round(time.time() - start, 2)
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
        return job
    except Exception as exc:
        job.status = "failed"
        job.error_summary = str(exc)
        job.duration_seconds = round(time.time() - start, 2)
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        return job
