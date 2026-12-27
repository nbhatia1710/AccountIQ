from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(40), default="active")
    target_tier = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    accounts = relationship("CampaignAccount", back_populates="campaign", cascade="all, delete-orphan")
    pipeline_events = relationship("PipelineEvent", back_populates="campaign", cascade="all, delete-orphan")


class CampaignAccount(Base):
    __tablename__ = "campaign_accounts"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    current_stage = Column(String(60), default="Discovered", index=True)
    assigned_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    campaign = relationship("Campaign", back_populates="accounts")
    company = relationship("Company", back_populates="campaign_links")

    __table_args__ = (
        UniqueConstraint("campaign_id", "company_id", name="uq_campaign_company"),
    )


class PipelineEvent(Base):
    __tablename__ = "pipeline_events"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_stage = Column(String(60), nullable=True)
    new_stage = Column(String(60), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)

    campaign = relationship("Campaign", back_populates="pipeline_events")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    activity_type = Column(String(60), nullable=False)  # note, outreach, response, meeting, research
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    outcome = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)

    company = relationship("Company", back_populates="activities")


class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(200), nullable=False)
    stage = Column(String(60), default="Opportunity created")
    estimated_value_minor = Column(Integer, default=0)  # stored in minor units or base currency integer
    currency = Column(String(10), default="INR")
    stage_probability = Column(Float, default=0.25)
    outcome = Column(String(40), default="open")  # open, won, lost
    outcome_reason = Column(Text, nullable=True)
    is_simulated = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="opportunities")
