from pydantic import BaseModel
from typing import Optional
from decimal import Decimal


class CalculationDetails(BaseModel):
    """Details of the calculation inputs and assumptions used for scenario analysis.
    
    Uses revenue-multiple (P/S) methodology appropriate for high-growth disruptive tech:
    - 5-year price target = Revenue × (1 + Growth)^5 × P/S Multiple / Shares
    - No DCF discounting (these are price targets, not present values)
    - No margin assumptions (many growth companies are not yet profitable)
    """
    # Input data from FMP
    revenue: Optional[Decimal] = None
    shares_outstanding: Optional[Decimal] = None
    historical_growth: Optional[Decimal] = None
    current_price: Optional[Decimal] = None
    
    # Adoption stage on S-curve
    adoption_stage: Optional[str] = None  # 'early', 'mid', or 'late'
    
    # Sector/industry revenue multiple (P/S)
    sector_revenue_multiple: Optional[Decimal] = None
    quality_boost: Optional[Decimal] = None  # Based on unit economics + platform scores
    adjusted_base_multiple: Optional[Decimal] = None
    
    # Scenario growth rates (revenue CAGR)
    bear_growth: Optional[Decimal] = None
    base_growth: Optional[Decimal] = None
    bull_growth: Optional[Decimal] = None
    
    # Scenario revenue multiples (P/S)
    bear_multiple: Optional[Decimal] = None
    base_multiple: Optional[Decimal] = None
    bull_multiple: Optional[Decimal] = None
    
    # Projected 5-year revenues
    bear_projected_revenue: Optional[Decimal] = None
    base_projected_revenue: Optional[Decimal] = None
    bull_projected_revenue: Optional[Decimal] = None
    
    # Model parameters
    projection_years: int = 5
    bear_probability: Decimal = Decimal("0.25")
    base_probability: Decimal = Decimal("0.50")
    bull_probability: Decimal = Decimal("0.25")
    
    # Formula explanation
    formula: str = "5yr Price Target = Revenue × (1 + Growth)^5 × P/S Multiple ÷ Shares"


class AnalysisScoreResponse(BaseModel):
    ticker: str
    
    # Section scores (0-100)
    technology_platform_score: Optional[int] = None
    moat_score: Optional[int] = None
    unit_economics_score: Optional[int] = None
    leverage_risk_score: Optional[int] = None
    asymmetry_score: Optional[int] = None
    overall_score: Optional[int] = None
    
    # Labels
    unit_economics_label: Optional[str] = None
    leverage_label: Optional[str] = None
    moat_trend: Optional[str] = None
    
    # Final recommendation
    recommendation: Optional[str] = None
    recommendation_reason: Optional[str] = None

    class Config:
        from_attributes = True


class ScenarioAnalysisResponse(BaseModel):
    ticker: str
    current_price: Optional[Decimal] = None
    
    # Scenario fair values
    bear_fair_value: Optional[Decimal] = None
    bear_probability: float = 0.25
    
    base_fair_value: Optional[Decimal] = None
    base_probability: float = 0.50
    
    bull_fair_value: Optional[Decimal] = None
    bull_probability: float = 0.25
    
    # Expected value
    expected_value: Optional[Decimal] = None
    expected_5yr_cagr: Optional[Decimal] = None
    
    # Upside/Downside
    upside_pct: Optional[Decimal] = None
    downside_pct: Optional[Decimal] = None
    asymmetry_ratio: Optional[Decimal] = None

    class Config:
        from_attributes = True


class RecommendationResponse(BaseModel):
    ticker: str
    name: str
    recommendation: str
    recommendation_reason: Optional[str] = None
    expected_5yr_cagr: Optional[Decimal] = None
    asymmetry_ratio: Optional[Decimal] = None
    overall_score: Optional[int] = None

    class Config:
        from_attributes = True
