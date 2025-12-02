from sqlalchemy import Column, String, Numeric, DateTime, Integer, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class AnalysisScore(Base):
    __tablename__ = "analysis_scores"

    ticker = Column(String(20), ForeignKey("companies.ticker"), primary_key=True)
    
    # Section scores (0-100)
    technology_platform_score = Column(Integer)
    moat_score = Column(Integer)
    unit_economics_score = Column(Integer)
    leverage_risk_score = Column(Integer)  # Higher = safer
    asymmetry_score = Column(Integer)
    
    # Composite score
    overall_score = Column(Integer)
    
    # Scenario outputs
    bear_fair_value = Column(Numeric(12, 4))
    base_fair_value = Column(Numeric(12, 4))
    bull_fair_value = Column(Numeric(12, 4))
    expected_value = Column(Numeric(12, 4))
    expected_5yr_cagr = Column(Numeric(8, 4))
    
    # Upside/Downside percentages
    upside_pct = Column(Numeric(8, 4))
    downside_pct = Column(Numeric(8, 4))
    asymmetry_ratio = Column(Numeric(8, 4))
    
    # Classification labels
    unit_economics_label = Column(String(20))  # 'Strong', 'Improving', 'Flat', 'Deteriorating'
    leverage_label = Column(String(20))  # 'Fuel', 'Neutral', 'Dangerous'
    moat_trend = Column(String(20))  # 'Increasing', 'Stable', 'Decreasing', 'Unclear'
    
    # Final recommendation
    recommendation = Column(String(30))  # 'High Conviction Buy', 'Speculative Buy', 'Hold', 'Avoid', 'Short Thesis'
    recommendation_reason = Column(Text)
    
    # Metadata
    computed_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    company = relationship("Company", back_populates="analysis_score")

    def __repr__(self):
        return f"<AnalysisScore {self.ticker}: {self.recommendation}>"


class LLMReport(Base):
    __tablename__ = "llm_reports"

    ticker = Column(String(20), ForeignKey("companies.ticker"), primary_key=True)
    
    # Full structured report as JSON
    report_json = Column(JSON)
    
    # Rendered markdown for display
    report_markdown = Column(Text)
    
    # Summary section (for list views)
    summary = Column(Text)
    
    # Metadata
    model_used = Column(String(50))
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    cost_usd = Column(Numeric(8, 4))
    
    generated_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    company = relationship("Company", back_populates="llm_report")

    def __repr__(self):
        return f"<LLMReport {self.ticker}>"
