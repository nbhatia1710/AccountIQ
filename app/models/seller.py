from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class SellerProfile(Base):
    __tablename__ = "seller_profiles"

    id = Column(Integer, primary_key=True, index=True)
    seller_company_name = Column(String(200), nullable=False, unique=True)
    product_name = Column(String(200), nullable=False)
    product_description = Column(Text, nullable=False)
    product_capabilities = Column(JSON, default=list)
    value_propositions = Column(JSON, default=list)
    target_business_problems = Column(JSON, default=list)
    product_limitations = Column(JSON, default=list)
    target_industries = Column(JSON, default=list)
    target_geographies = Column(JSON, default=list)
    target_company_sizes = Column(JSON, default=list)
    target_departments = Column(JSON, default=list)
    target_buyer_personas = Column(JSON, default=list)
    min_contract_value = Column(Integer, default=1000000)  # minor/base units
    max_contract_value = Column(Integer, default=5000000)
    currency = Column(String(10), default="INR")
    disqualifying_conditions = Column(JSON, default=list)
    outreach_tone = Column(String(50), default="consultative")
    sender_name = Column(String(120), default="AccountIQ Strategist")
    sender_role = Column(String(120), default="Enterprise Solutions Lead")
    is_active = Column(Boolean, default=False, index=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    scoring_configs = relationship("ScoringConfig", back_populates="seller_profile", cascade="all, delete-orphan")
    account_scores = relationship("AccountScore", back_populates="seller_profile", cascade="all, delete-orphan")
    strategies = relationship("AccountStrategy", back_populates="seller_profile", cascade="all, delete-orphan")


class ScoringConfig(Base):
    __tablename__ = "scoring_configs"

    id = Column(Integer, primary_key=True, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(120), nullable=False, default="Default Scoring Config")
    weight_icp_fit = Column(Float, default=0.30)
    weight_pain_alignment = Column(Float, default=0.25)
    weight_buying_intent = Column(Float, default=0.20)
    weight_urgency = Column(Float, default=0.15)
    weight_commercial_potential = Column(Float, default=0.10)
    conf_weight_source_quality = Column(Float, default=0.30)
    conf_weight_coverage = Column(Float, default=0.30)
    conf_weight_corroboration = Column(Float, default=0.20)
    conf_weight_freshness = Column(Float, default=0.20)
    signal_half_life_days = Column(Integer, default=90)
    matrix_fit_threshold = Column(Float, default=60.0)
    matrix_intent_threshold = Column(Float, default=60.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    seller_profile = relationship("SellerProfile", back_populates="scoring_configs")
