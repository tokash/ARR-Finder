from pydantic import BaseModel
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from decimal import Decimal

if TYPE_CHECKING:
    from app.schemas.analysis import CalculationDetails


class CompanyBase(BaseModel):
    ticker: str
    name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    market_cap: Optional[Decimal] = None
    current_price: Optional[Decimal] = None
    exchange: Optional[str] = None
    platform_tags: list[str] = []


class CompanyCreate(CompanyBase):
    pass


class CompanyResponse(CompanyBase):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CompanyListResponse(BaseModel):
    ticker: str
    name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    market_cap: Optional[Decimal] = None
    current_price: Optional[Decimal] = None
    platform_tags: list[str] = []
    
    # Quick analysis summary
    recommendation: Optional[str] = None
    expected_5yr_cagr: Optional[Decimal] = None
    asymmetry_ratio: Optional[Decimal] = None
    overall_score: Optional[int] = None

    class Config:
        from_attributes = True


class CompanyDetailResponse(CompanyResponse):
    # Include analysis scores
    technology_platform_score: Optional[int] = None
    moat_score: Optional[int] = None
    unit_economics_score: Optional[int] = None
    leverage_risk_score: Optional[int] = None
    asymmetry_score: Optional[int] = None
    overall_score: Optional[int] = None
    
    # Scenario values
    bear_fair_value: Optional[Decimal] = None
    base_fair_value: Optional[Decimal] = None
    bull_fair_value: Optional[Decimal] = None
    expected_value: Optional[Decimal] = None
    expected_5yr_cagr: Optional[Decimal] = None
    
    # Upside/Downside
    upside_pct: Optional[Decimal] = None
    downside_pct: Optional[Decimal] = None
    asymmetry_ratio: Optional[Decimal] = None
    
    # Labels
    unit_economics_label: Optional[str] = None
    leverage_label: Optional[str] = None
    moat_trend: Optional[str] = None
    recommendation: Optional[str] = None
    recommendation_reason: Optional[str] = None
    
    # Calculation details for transparency
    calculation_details: Optional["CalculationDetails"] = None

    class Config:
        from_attributes = True


# Import at end to avoid circular import
from app.schemas.analysis import CalculationDetails
CompanyDetailResponse.model_rebuild()
