from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(200), nullable=False, index=True)
    normalized_name = Column(String(200), nullable=False, index=True)
    legal_entity_name = Column(String(250), nullable=True)
    parent_company = Column(String(200), nullable=True)
    website = Column(String(300), nullable=True)
    domain = Column(String(200), nullable=True, index=True)
    industry = Column(String(120), nullable=False, default="CPG / FMCG")
    subindustry = Column(String(120), nullable=True)
    headquarters = Column(String(200), nullable=True)
    geographic_markets = Column(JSON, default=list)
    company_size = Column(String(50), default="Enterprise")
    employee_range = Column(String(80), nullable=True)
    revenue_text = Column(String(100), nullable=True)
    currency = Column(String(10), default="INR")
    financial_reporting_period = Column(String(50), nullable=True)
    company_description = Column(Text, nullable=True)
    major_brands = Column(JSON, default=list)
    business_segments = Column(JSON, default=list)
    research_status = Column(String(50), default="pending", index=True)
    last_researched_at = Column(DateTime(timezone=True), nullable=True)
    account_owner = Column(String(120), nullable=True)
    campaign_status = Column(String(60), default="Discovered", index=True)
    tags = Column(JSON, default=list)
    notes = Column(Text, nullable=True)
    provenance = Column(String(30), default="demo")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    aliases = relationship("CompanyAlias", back_populates="company", cascade="all, delete-orphan")
    research_jobs = relationship("ResearchJob", back_populates="company", cascade="all, delete-orphan")
    sources = relationship("Source", back_populates="company", cascade="all, delete-orphan")
    evidence_items = relationship("Evidence", back_populates="company", cascade="all, delete-orphan")
    signals = relationship("BusinessSignal", back_populates="company", cascade="all, delete-orphan")
    scores = relationship("AccountScore", back_populates="company", cascade="all, delete-orphan")
    strategies = relationship("AccountStrategy", back_populates="company", cascade="all, delete-orphan")
    personas = relationship("BuyerPersona", back_populates="company", cascade="all, delete-orphan")
    outreach_messages = relationship("OutreachMessage", back_populates="company", cascade="all, delete-orphan")
    campaign_links = relationship("CampaignAccount", back_populates="company", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="company", cascade="all, delete-orphan")
    opportunities = relationship("Opportunity", back_populates="company", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="company", cascade="all, delete-orphan")


class CompanyAlias(Base):
    __tablename__ = "company_aliases"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    alias_name = Column(String(200), nullable=False, index=True)
    normalized_alias = Column(String(200), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="aliases")


class ResearchJob(Base):
    __tablename__ = "research_jobs"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(40), default="queued", index=True)  # queued, running, completed, partial, failed
    depth = Column(String(20), default="standard")  # quick, standard, deep
    operating_mode = Column(String(20), default="demo")
    progress = Column(Integer, default=0)
    sources_collected = Column(Integer, default=0)
    sources_failed = Column(Integer, default=0)
    error_summary = Column(Text, nullable=True)
    duration_seconds = Column(Float, default=0.0)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="research_jobs")


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(400), nullable=False)
    publisher = Column(String(200), nullable=True)
    canonical_url = Column(String(500), nullable=False)
    source_type = Column(String(60), default="press_release")
    publication_date = Column(DateTime(timezone=True), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow)
    extracted_text = Column(Text, nullable=True)
    content_hash = Column(String(64), nullable=False, index=True)
    relevance_score = Column(Float, default=0.0)
    product_relevance_score = Column(Float, default=0.0)
    source_quality = Column(String(30), default="medium")  # high, medium, low
    extraction_status = Column(String(30), default="success")  # success, partial, failed, duplicate
    error_info = Column(Text, nullable=True)
    provenance = Column(String(30), default="demo")  # demo_fixture, live_public
    is_duplicate = Column(Boolean, default=False)

    company = relationship("Company", back_populates="sources")
    evidence_items = relationship("Evidence", back_populates="source", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_sources_company_hash", "company_id", "content_hash"),
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True)
    claim = Column(Text, nullable=False)
    supporting_excerpt = Column(Text, nullable=False)
    claim_category = Column(String(80), default="operational_development")
    publication_date = Column(DateTime(timezone=True), nullable=True)
    evidence_confidence = Column(Float, default=75.0)
    verification_status = Column(String(50), default="Directly supported fact")
    extraction_method = Column(String(50), default="demo_fixture")
    prompt_version = Column(String(30), default="v1.0")
    provenance = Column(String(30), default="demo_fixture")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="evidence_items")
    source = relationship("Source", back_populates="evidence_items")


class BusinessSignal(Base):
    __tablename__ = "business_signals"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    signal_category = Column(String(100), nullable=False, index=True)
    signal_title = Column(String(250), nullable=False)
    signal_description = Column(Text, nullable=False)
    supporting_evidence_ids = Column(JSON, default=list)
    event_date = Column(DateTime(timezone=True), nullable=True)
    detection_date = Column(DateTime(timezone=True), default=utcnow)
    signal_strength = Column(Float, default=65.0)
    commercial_relevance = Column(Float, default=65.0)
    urgency = Column(Float, default=60.0)
    confidence = Column(Float, default=75.0)
    related_capabilities = Column(JSON, default=list)
    suggested_next_action = Column(Text, nullable=True)
    provenance = Column(String(30), default="demo_fixture")

    company = relationship("Company", back_populates="signals")
