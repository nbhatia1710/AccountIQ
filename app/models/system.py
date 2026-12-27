from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class AIUsage(Base):
    __tablename__ = "ai_usage"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(50), nullable=False, index=True)
    model = Column(String(100), nullable=False)
    stage_name = Column(String(80), nullable=False)
    prompt_version = Column(String(30), default="v1.0")
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    estimated_cost_usd = Column(Float, nullable=True)
    cache_hit = Column(Integer, default=0)
    duration_seconds = Column(Float, default=0.0)
    status = Column(String(30), default="success")
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)


class ResearchCache(Base):
    __tablename__ = "research_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(128), nullable=False, unique=True, index=True)
    cache_type = Column(String(40), nullable=False)  # http_source, ai_output
    payload = Column(JSON, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_profile_id = Column(Integer, ForeignKey("seller_profiles.id", ondelete="SET NULL"), nullable=True)
    report_type = Column(String(40), default="one_pager")  # one_pager, expanded
    title = Column(String(250), nullable=False)
    file_path = Column(String(400), nullable=False)
    provenance = Column(String(30), default="demo")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    company = relationship("Company", back_populates="reports")


class AppSetting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
