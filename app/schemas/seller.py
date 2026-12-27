from typing import Optional
from pydantic import BaseModel, Field


class SellerProfileCreate(BaseModel):
    seller_company_name: str = Field(..., min_length=1, max_length=200)
    product_name: str = Field(..., min_length=1, max_length=200)
    product_description: str = Field(..., min_length=1)
    product_capabilities: list[str] = Field(default_factory=list)
    value_propositions: list[str] = Field(default_factory=list)
    target_business_problems: list[str] = Field(default_factory=list)
    product_limitations: list[str] = Field(default_factory=list)
    target_industries: list[str] = Field(default_factory=list)
    target_geographies: list[str] = Field(default_factory=list)
    target_company_sizes: list[str] = Field(default_factory=list)
    target_departments: list[str] = Field(default_factory=list)
    target_buyer_personas: list[str] = Field(default_factory=list)
    min_contract_value: int = 1000000
    max_contract_value: int = 5000000
    currency: str = "INR"
    disqualifying_conditions: list[str] = Field(default_factory=list)
    outreach_tone: str = "consultative"
    sender_name: str = "AccountIQ Strategist"
    sender_role: str = "Enterprise Solutions Lead"


class SellerProfileUpdate(BaseModel):
    seller_company_name: Optional[str] = None
    product_name: Optional[str] = None
    product_description: Optional[str] = None
    product_capabilities: Optional[list[str]] = None
    value_propositions: Optional[list[str]] = None
    target_business_problems: Optional[list[str]] = None
    product_limitations: Optional[list[str]] = None
    target_industries: Optional[list[str]] = None
    target_geographies: Optional[list[str]] = None
    target_company_sizes: Optional[list[str]] = None
    target_departments: Optional[list[str]] = None
    target_buyer_personas: Optional[list[str]] = None
    min_contract_value: Optional[int] = None
    max_contract_value: Optional[int] = None
    currency: Optional[str] = None
    disqualifying_conditions: Optional[list[str]] = None
    outreach_tone: Optional[str] = None
    sender_name: Optional[str] = None
    sender_role: Optional[str] = None


class ScoringConfigUpdate(BaseModel):
    weight_icp_fit: float = 0.30
    weight_pain_alignment: float = 0.25
    weight_buying_intent: float = 0.20
    weight_urgency: float = 0.15
    weight_commercial_potential: float = 0.10
    conf_weight_source_quality: float = 0.30
    conf_weight_coverage: float = 0.30
    conf_weight_corroboration: float = 0.20
    conf_weight_freshness: float = 0.20
    signal_half_life_days: int = 90
    matrix_fit_threshold: float = 60.0
    matrix_intent_threshold: float = 60.0
