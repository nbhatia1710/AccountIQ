from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class AccountScore(Base):
    __tablename__ = "account_scores"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    icp_fit_score = Column(Float, default=0.0)
    pain_alignment_score = Column(Float, default=0.0)
    buying_intent_score = Column(Float, default=0.0)
    urgency_score = Column(Float, default=0.0)
    commercial_potential_score = Column(Float, default=0.0)
    total_score = Column(Float, default=0.0, index=True)
    tier = Column(String(10), default="D", index=True)
    confidence_score = Column(Float, default=0.0)
    requires_further_research = Column(Boolean, default=False)
    is_disqualified = Column(Boolean, default=False)
    disqualification_reason = Column(Text, nullable=True)
    dimension_explanations = Column(JSON, default=dict)
    evidence_references = Column(JSON, default=list)
    missing_info_indicators = Column(JSON, default=list)
    score_delta = Column(Float, default=0.0)
    change_explanation = Column(Text, nullable=True)
    is_latest = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="scores")
    seller_profile = relationship("SellerProfile", back_populates="account_scores")


class AccountStrategy(Base):
    __tablename__ = "account_strategies"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    positioning_statement = Column(Text, nullable=False)
    key_business_priorities = Column(JSON, default=list)
    top_pain_points = Column(JSON, default=list)
    recommended_capabilities = Column(JSON, default=list)
    value_hypotheses = Column(JSON, default=list)
    recommended_departments = Column(JSON, default=list)
    discovery_questions = Column(JSON, default=list)
    potential_objections = Column(JSON, default=list)
    suggested_responses = Column(JSON, default=list)
    recommended_channels = Column(JSON, default=list)
    next_best_action = Column(Text, nullable=True)
    research_gaps = Column(JSON, default=list)
    prompt_version = Column(String(30), default="v1.0")
    provenance = Column(String(30), default="demo_fixture")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="strategies")
    seller_profile = relationship("SellerProfile", back_populates="strategies")


class BuyerPersona(Base):
    __tablename__ = "buyer_personas"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    role_title = Column(String(150), nullable=False)
    department = Column(String(100), nullable=False)
    priorities = Column(JSON, default=list)
    pain_points = Column(JSON, default=list)
    messaging_angle = Column(Text, nullable=True)
    is_role_based_only = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="personas")


class OutreachMessage(Base):
    __tablename__ = "outreach_messages"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="SET NULL"), nullable=True)
    persona_role = Column(String(120), nullable=False)
    tone = Column(String(50), default="consultative")
    outreach_type = Column(String(60), nullable=False)
    subject_line = Column(String(250), nullable=True)
    alternative_subjects = Column(JSON, default=list)
    body = Column(Text, nullable=False)
    supporting_evidence_ids = Column(JSON, default=list)
    quality_score = Column(Float, default=0.0)
    quality_breakdown = Column(JSON, default=dict)
    quality_issues = Column(JSON, default=list)
    is_approved = Column(Boolean, default=False)
    version = Column(Integer, default=1)
    prompt_version = Column(String(30), default="v1.0")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="outreach_messages")
