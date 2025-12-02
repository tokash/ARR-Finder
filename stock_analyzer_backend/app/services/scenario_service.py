from typing import Optional
from decimal import Decimal
from dataclasses import dataclass
from sqlalchemy.orm import Session
from app.models import Company, Fundamentals, AnalysisScore
from app.schemas.analysis import CalculationDetails


@dataclass
class ScenarioResult:
    """Result of scenario analysis."""
    bear_fair_value: Decimal
    base_fair_value: Decimal
    bull_fair_value: Decimal
    expected_value: Decimal
    expected_5yr_cagr: Decimal
    upside_pct: Decimal
    downside_pct: Decimal
    asymmetry_ratio: Decimal


class ScenarioService:
    """Service for computing scenario analysis and fair values."""
    
    # Default scenario parameters
    BEAR_PROBABILITY = Decimal("0.25")
    BASE_PROBABILITY = Decimal("0.50")
    BULL_PROBABILITY = Decimal("0.25")
    
    DISCOUNT_RATE = Decimal("0.12")  # 12% cost of equity
    PROJECTION_YEARS = 5
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_historical_growth(self, ticker: str) -> Optional[Decimal]:
        """Calculate historical revenue growth rate."""
        fundamentals = (
            self.db.query(Fundamentals)
            .filter(Fundamentals.ticker == ticker)
            .order_by(Fundamentals.period_date.desc())
            .limit(3)
            .all()
        )
        
        if len(fundamentals) < 2:
            return None
        
        # Calculate YoY growth from most recent periods
        if fundamentals[0].revenue and fundamentals[1].revenue:
            if fundamentals[1].revenue > 0:
                growth = (fundamentals[0].revenue - fundamentals[1].revenue) / fundamentals[1].revenue
                return Decimal(str(growth))
        
        return None
    
    def get_sector_revenue_multiple(self, sector: Optional[str], industry: Optional[str] = None) -> Decimal:
        """Get typical P/S (Price-to-Sales) multiple for sector/industry.
        
        These are revenue multiples appropriate for growth companies,
        not P/E multiples which require profitability.
        """
        # Industry-specific multiples (more granular)
        industry_multiples = {
            "Software - Infrastructure": Decimal("10"),
            "Software - Application": Decimal("8"),
            "Semiconductors": Decimal("7"),
            "Internet Content & Information": Decimal("6"),
            "Computer Hardware": Decimal("4"),
            "Electronic Components": Decimal("3"),
            "Scientific & Technical Instruments": Decimal("5"),
            "Biotechnology": Decimal("8"),
            "Medical Devices": Decimal("6"),
            "Drug Manufacturers": Decimal("5"),
            "Solar": Decimal("4"),
            "Auto Manufacturers": Decimal("2"),
            "Electrical Equipment & Parts": Decimal("3"),
        }
        
        # Sector-level fallbacks (P/S multiples)
        sector_multiples = {
            "Technology": Decimal("6"),
            "Healthcare": Decimal("5"),
            "Industrials": Decimal("2"),
            "Consumer Cyclical": Decimal("2"),
            "Communication Services": Decimal("4"),
            "Financial Services": Decimal("3"),
            "Energy": Decimal("1.5"),
            "Basic Materials": Decimal("1.5"),
            "Real Estate": Decimal("4"),
            "Utilities": Decimal("2"),
            "Consumer Defensive": Decimal("2"),
        }
        
        # Try industry first, then sector
        if industry and industry in industry_multiples:
            return industry_multiples[industry]
        return sector_multiples.get(sector, Decimal("4"))
    
    def get_adoption_stage(self, revenue: Decimal, historical_growth: Decimal) -> str:
        """Determine adoption stage on S-curve based on revenue size and growth rate.
        
        Returns: 'early', 'mid', or 'late'
        
        Early stage: Small revenue (<$1B) with high growth (>30%)
        Mid stage: Medium revenue (<$10B) with moderate growth (>15%)
        Late stage: Large revenue or low growth
        """
        revenue_billions = revenue / Decimal("1000000000")
        
        if revenue_billions < 1 and historical_growth > Decimal("0.30"):
            return "early"
        if revenue_billions < 10 and historical_growth > Decimal("0.15"):
            return "mid"
        return "late"
    
    def get_stage_adjusted_growth(self, historical_growth: Decimal, stage: str) -> Decimal:
        """Adjust growth expectations based on adoption stage.
        
        Early stage companies can sustain higher growth.
        Late stage companies converge to lower growth rates.
        """
        if stage == "early":
            # Early stage: can sustain 25-50% growth
            return max(Decimal("0.25"), min(historical_growth, Decimal("0.50")))
        elif stage == "mid":
            # Mid stage: moderate 15-30% growth
            return max(Decimal("0.15"), min(historical_growth, Decimal("0.30")))
        else:
            # Late stage: mature 5-15% growth
            return max(Decimal("0.05"), min(historical_growth, Decimal("0.15")))
    
    def calculate_price_target(
        self,
        revenue: Decimal,
        shares_outstanding: Decimal,
        revenue_cagr: Decimal,
        revenue_multiple: Decimal,
    ) -> Decimal:
        """Calculate 5-year price target using revenue multiple (P/S) approach.
        
        This is appropriate for high-growth companies that may not be profitable.
        Formula: Price Target = (Revenue × (1 + CAGR)^5 × P/S Multiple) / Shares
        """
        if shares_outstanding <= 0:
            return Decimal("0")
        
        # Project revenue 5 years forward
        projected_revenue = revenue * (1 + revenue_cagr) ** self.PROJECTION_YEARS
        
        # Apply revenue multiple to get market cap
        projected_market_cap = projected_revenue * revenue_multiple
        
        # Calculate price per share
        price_target = projected_market_cap / shares_outstanding
        return max(Decimal("0"), price_target)
    
    def compute_scenarios(self, company: Company) -> Optional[ScenarioResult]:
        """Compute bear/base/bull scenarios using revenue-multiple (P/S) approach.
        
        This is appropriate for high-growth disruptive tech companies that may not
        be profitable. Uses ARK Invest-style methodology:
        - Revenue growth projections based on adoption stage (S-curve)
        - Revenue multiples (P/S) instead of earnings multiples (P/E)
        - Quality adjustments based on unit economics and platform scores
        
        Fair values represent 5-year price targets, not discounted present values.
        """
        # Get latest fundamentals
        fundamentals = (
            self.db.query(Fundamentals)
            .filter(Fundamentals.ticker == company.ticker)
            .order_by(Fundamentals.period_date.desc())
            .first()
        )
        
        if not fundamentals or not fundamentals.revenue:
            return None
        
        # Get current price
        current_price = company.current_price
        if not current_price or current_price <= 0:
            return None
        
        # Get shares outstanding
        shares = fundamentals.shares_outstanding
        if not shares or shares <= 0:
            return None
        
        # Get historical growth or use default
        historical_growth = self.get_historical_growth(company.ticker)
        if historical_growth is None:
            historical_growth = Decimal("0.15")  # Default 15% for tech
        
        # Determine adoption stage on S-curve
        stage = self.get_adoption_stage(fundamentals.revenue, historical_growth)
        
        # Get stage-adjusted base growth rate
        base_growth = self.get_stage_adjusted_growth(historical_growth, stage)
        
        # Get sector/industry revenue multiple (P/S)
        base_revenue_multiple = self.get_sector_revenue_multiple(company.sector, company.industry)
        
        # Adjust multiple based on quality scores (unit economics + platform)
        analysis = self.db.query(AnalysisScore).filter(AnalysisScore.ticker == company.ticker).first()
        quality_boost = Decimal("1.0")
        if analysis:
            if analysis.unit_economics_score and analysis.unit_economics_score > 70:
                quality_boost += Decimal("0.2")
            if analysis.technology_platform_score and analysis.technology_platform_score > 70:
                quality_boost += Decimal("0.2")
        
        adjusted_base_multiple = base_revenue_multiple * quality_boost
        
        # Define scenario growth rates
        # Bear: 50% of base growth (minimum 0%)
        bear_growth = max(Decimal("0.00"), base_growth * Decimal("0.5"))
        # Bull: 150% of base growth (capped at 60%)
        bull_growth = min(Decimal("0.60"), base_growth * Decimal("1.5"))
        
        # Define scenario multiples
        bear_multiple = adjusted_base_multiple * Decimal("0.5")  # Multiple contraction
        base_multiple = adjusted_base_multiple
        bull_multiple = adjusted_base_multiple * Decimal("1.5")  # Multiple expansion
        
        # Calculate 5-year price targets using revenue multiples
        bear_price = self.calculate_price_target(
            fundamentals.revenue, shares, bear_growth, bear_multiple
        )
        
        base_price = self.calculate_price_target(
            fundamentals.revenue, shares, base_growth, base_multiple
        )
        
        bull_price = self.calculate_price_target(
            fundamentals.revenue, shares, bull_growth, bull_multiple
        )
        
        # Calculate probability-weighted expected value
        expected_value = (
            self.BEAR_PROBABILITY * bear_price +
            self.BASE_PROBABILITY * base_price +
            self.BULL_PROBABILITY * bull_price
        )
        
        # Calculate expected 5-year CAGR to reach expected price target
        if current_price > 0:
            ratio = expected_value / current_price
            if ratio > 0:
                expected_cagr = Decimal(str(float(ratio) ** 0.2 - 1))
            else:
                expected_cagr = Decimal("-1")
        else:
            expected_cagr = Decimal("0")
        
        # Calculate upside/downside relative to current price
        upside_pct = (bull_price - current_price) / current_price if current_price > 0 else Decimal("0")
        downside_pct = (current_price - bear_price) / current_price if current_price > 0 else Decimal("0")
        
        # Asymmetry ratio: upside potential vs downside risk
        if downside_pct > Decimal("0.01"):
            asymmetry_ratio = upside_pct / downside_pct
        else:
            asymmetry_ratio = upside_pct * 100  # Very low downside = high asymmetry
        
        return ScenarioResult(
            bear_fair_value=bear_price,
            base_fair_value=base_price,
            bull_fair_value=bull_price,
            expected_value=expected_value,
            expected_5yr_cagr=expected_cagr,
            upside_pct=upside_pct,
            downside_pct=downside_pct,
            asymmetry_ratio=asymmetry_ratio,
        )
    
    def compute_asymmetry_score(self, scenario: ScenarioResult) -> int:
        """Compute asymmetry score (0-100) from scenario results."""
        asymmetry = float(scenario.asymmetry_ratio)
        expected_cagr = float(scenario.expected_5yr_cagr)
        
        if asymmetry > 3 and expected_cagr > 0.20:
            return 100
        elif asymmetry > 2.5 and expected_cagr > 0.15:
            return 85
        elif asymmetry > 2 and expected_cagr > 0.10:
            return 75
        elif asymmetry > 1.5 and expected_cagr > 0.05:
            return 60
        elif asymmetry > 1.2 and expected_cagr > 0:
            return 50
        elif asymmetry > 1:
            return 35
        elif asymmetry > 0.8:
            return 20
        else:
            return 10
    
    def classify_recommendation(
        self,
        analysis: AnalysisScore,
        scenario: ScenarioResult,
    ) -> tuple[str, str]:
        """
        Classify recommendation based on scores and scenario analysis.
        Returns (recommendation, reason).
        """
        asymmetry = float(scenario.asymmetry_ratio)
        expected_cagr = float(scenario.expected_5yr_cagr)
        leverage_safe = analysis.leverage_risk_score and analysis.leverage_risk_score > 50
        unit_econ_strong = analysis.unit_economics_score and analysis.unit_economics_score > 50
        overall_strong = analysis.overall_score and analysis.overall_score > 60
        
        if asymmetry > 3 and expected_cagr > 0.25 and leverage_safe and unit_econ_strong:
            return (
                "High Conviction Buy",
                f"Exceptional asymmetry ({asymmetry:.1f}x) with {expected_cagr*100:.0f}% expected CAGR, strong unit economics, and manageable leverage."
            )
        
        if asymmetry > 2 and expected_cagr > 0.15 and overall_strong:
            return (
                "Speculative Buy",
                f"Attractive asymmetry ({asymmetry:.1f}x) with {expected_cagr*100:.0f}% expected CAGR. Some risks but favorable risk/reward."
            )
        
        if asymmetry > 1.2 and expected_cagr > 0.05:
            return (
                "Hold",
                f"Moderate asymmetry ({asymmetry:.1f}x) with {expected_cagr*100:.0f}% expected CAGR. Fair value near current price."
            )
        
        if asymmetry < 0.5 or expected_cagr < -0.15:
            return (
                "Short Thesis",
                f"Negative asymmetry ({asymmetry:.1f}x) with {expected_cagr*100:.0f}% expected CAGR. Downside exceeds upside potential."
            )
        
        return (
            "Avoid",
            f"Unfavorable risk/reward with {asymmetry:.1f}x asymmetry and {expected_cagr*100:.0f}% expected CAGR."
        )
    
    def compute_calculation_details(self, company: Company) -> Optional[CalculationDetails]:
        """Compute and return the calculation inputs and assumptions used for scenario analysis.
        
        Uses revenue-multiple (P/S) methodology - same logic as compute_scenarios.
        """
        # Get latest fundamentals
        fundamentals = (
            self.db.query(Fundamentals)
            .filter(Fundamentals.ticker == company.ticker)
            .order_by(Fundamentals.period_date.desc())
            .first()
        )
        
        if not fundamentals or not fundamentals.revenue:
            return None
        
        # Get shares outstanding
        shares = fundamentals.shares_outstanding
        if not shares or shares <= 0:
            return None
        
        # Get historical growth or use default
        historical_growth = self.get_historical_growth(company.ticker)
        if historical_growth is None:
            historical_growth = Decimal("0.15")  # Default 15% for tech
        
        # Determine adoption stage on S-curve
        stage = self.get_adoption_stage(fundamentals.revenue, historical_growth)
        
        # Get stage-adjusted base growth rate
        base_growth = self.get_stage_adjusted_growth(historical_growth, stage)
        
        # Get sector/industry revenue multiple (P/S)
        sector_revenue_multiple = self.get_sector_revenue_multiple(company.sector, company.industry)
        
        # Adjust multiple based on quality scores (unit economics + platform)
        analysis = self.db.query(AnalysisScore).filter(AnalysisScore.ticker == company.ticker).first()
        quality_boost = Decimal("1.0")
        if analysis:
            if analysis.unit_economics_score and analysis.unit_economics_score > 70:
                quality_boost += Decimal("0.2")
            if analysis.technology_platform_score and analysis.technology_platform_score > 70:
                quality_boost += Decimal("0.2")
        
        adjusted_base_multiple = sector_revenue_multiple * quality_boost
        
        # Define scenario growth rates
        bear_growth = max(Decimal("0.00"), base_growth * Decimal("0.5"))
        bull_growth = min(Decimal("0.60"), base_growth * Decimal("1.5"))
        
        # Define scenario multiples
        bear_multiple = adjusted_base_multiple * Decimal("0.5")
        base_multiple = adjusted_base_multiple
        bull_multiple = adjusted_base_multiple * Decimal("1.5")
        
        # Calculate projected revenues
        bear_projected_revenue = fundamentals.revenue * (1 + bear_growth) ** self.PROJECTION_YEARS
        base_projected_revenue = fundamentals.revenue * (1 + base_growth) ** self.PROJECTION_YEARS
        bull_projected_revenue = fundamentals.revenue * (1 + bull_growth) ** self.PROJECTION_YEARS
        
        return CalculationDetails(
            revenue=fundamentals.revenue,
            shares_outstanding=shares,
            historical_growth=historical_growth,
            current_price=company.current_price,
            adoption_stage=stage,
            sector_revenue_multiple=sector_revenue_multiple,
            quality_boost=quality_boost,
            adjusted_base_multiple=adjusted_base_multiple,
            bear_growth=bear_growth,
            base_growth=base_growth,
            bull_growth=bull_growth,
            bear_multiple=bear_multiple,
            base_multiple=base_multiple,
            bull_multiple=bull_multiple,
            bear_projected_revenue=bear_projected_revenue,
            base_projected_revenue=base_projected_revenue,
            bull_projected_revenue=bull_projected_revenue,
            projection_years=self.PROJECTION_YEARS,
            bear_probability=self.BEAR_PROBABILITY,
            base_probability=self.BASE_PROBABILITY,
            bull_probability=self.BULL_PROBABILITY,
        )
    
    def update_analysis_with_scenarios(self, company: Company) -> Optional[AnalysisScore]:
        """Compute scenarios and update AnalysisScore with results."""
        scenario = self.compute_scenarios(company)
        if not scenario:
            return None
        
        # Get or create analysis score
        analysis = self.db.query(AnalysisScore).filter(AnalysisScore.ticker == company.ticker).first()
        if not analysis:
            analysis = AnalysisScore(ticker=company.ticker)
            self.db.add(analysis)
        
        # Update scenario values
        analysis.bear_fair_value = scenario.bear_fair_value
        analysis.base_fair_value = scenario.base_fair_value
        analysis.bull_fair_value = scenario.bull_fair_value
        analysis.expected_value = scenario.expected_value
        analysis.expected_5yr_cagr = scenario.expected_5yr_cagr
        analysis.upside_pct = scenario.upside_pct
        analysis.downside_pct = scenario.downside_pct
        analysis.asymmetry_ratio = scenario.asymmetry_ratio
        
        # Compute asymmetry score
        analysis.asymmetry_score = self.compute_asymmetry_score(scenario)
        
        # Classify recommendation
        recommendation, reason = self.classify_recommendation(analysis, scenario)
        analysis.recommendation = recommendation
        analysis.recommendation_reason = reason
        
        return analysis
