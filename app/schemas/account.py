from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    legal_entity_name: Optional[str] = None
    parent_company: Optional[str] = None
    website: Optional[str] = None
    industry: str = "CPG / FMCG"
    subindustry: Optional[str] = None
    headquarters: Optional[str] = None
    geographic_markets: list[str] = Field(default_factory=list)
    company_size: str = "Enterprise"
    employee_range: Optional[str] = None
    revenue_text: Optional[str] = None
    currency: str = "INR"
    financial_reporting_period: Optional[str] = None
    company_description: Optional[str] = None
    major_brands: list[str] = Field(default_factory=list)
    business_segments: list[str] = Field(default_factory=list)
    account_owner: Optional[str] = None
    campaign_status: str = "Discovered"
    tags: list[str] = Field(default_factory=list)
    notes: Optional[str] = None


class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    legal_entity_name: Optional[str] = None
    parent_company: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    subindustry: Optional[str] = None
    headquarters: Optional[str] = None
    geographic_markets: Optional[list[str]] = None
    company_size: Optional[str] = None
    employee_range: Optional[str] = None
    revenue_text: Optional[str] = None
    currency: Optional[str] = None
    company_description: Optional[str] = None
    major_brands: Optional[list[str]] = None
    business_segments: Optional[list[str]] = None
    account_owner: Optional[str] = None
    campaign_status: Optional[str] = None
    tags: Optional[list[str]] = None
    notes: Optional[str] = None


class CompanyOut(BaseModel):
    id: int
    company_name: str
    legal_entity_name: Optional[str] = None
    parent_company: Optional[str] = None
    website: Optional[str] = None
    domain: Optional[str] = None
    industry: str
    subindustry: Optional[str] = None
    headquarters: Optional[str] = None
    geographic_markets: list[str] = Field(default_factory=list)
    company_size: str
    employee_range: Optional[str] = None
    revenue_text: Optional[str] = None
    currency: str
    company_description: Optional[str] = None
    major_brands: list[str] = Field(default_factory=list)
    business_segments: list[str] = Field(default_factory=list)
    research_status: str
    last_researched_at: Optional[datetime] = None
    account_owner: Optional[str] = None
    campaign_status: str
    tags: list[str] = Field(default_factory=list)
    notes: Optional[str] = None
    provenance: str
    latest_score: Optional[float] = None
    latest_tier: Optional[str] = None
    latest_confidence: Optional[float] = None
    latest_signal_title: Optional[str] = None

    model_config = {"from_attributes": True}
