from sqlalchemy import Column, String, Numeric, DateTime, Date, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Fundamentals(Base):
    __tablename__ = "fundamentals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), ForeignKey("companies.ticker"), nullable=False, index=True)
    period_date = Column(Date, nullable=False)
    period_type = Column(String(10))  # 'annual' or 'quarterly'
    
    # Income Statement
    revenue = Column(Numeric(20, 2))
    gross_profit = Column(Numeric(20, 2))
    operating_income = Column(Numeric(20, 2))
    net_income = Column(Numeric(20, 2))
    rd_expense = Column(Numeric(20, 2))  # R&D expense
    sga_expense = Column(Numeric(20, 2))  # SG&A expense
    
    # Balance Sheet
    total_assets = Column(Numeric(20, 2))
    total_debt = Column(Numeric(20, 2))
    cash_and_equivalents = Column(Numeric(20, 2))
    total_equity = Column(Numeric(20, 2))
    
    # Cash Flow
    operating_cash_flow = Column(Numeric(20, 2))
    capex = Column(Numeric(20, 2))
    free_cash_flow = Column(Numeric(20, 2))
    
    # Interest
    interest_expense = Column(Numeric(20, 2))
    
    # Shares
    shares_outstanding = Column(Numeric(20, 2))
    
    # Computed Ratios (stored for quick access)
    gross_margin = Column(Numeric(8, 4))
    operating_margin = Column(Numeric(8, 4))
    net_margin = Column(Numeric(8, 4))
    revenue_growth_yoy = Column(Numeric(8, 4))
    debt_to_equity = Column(Numeric(8, 4))
    interest_coverage = Column(Numeric(8, 4))
    rd_to_revenue = Column(Numeric(8, 4))
    fcf_margin = Column(Numeric(8, 4))
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    company = relationship("Company", back_populates="fundamentals")

    def __repr__(self):
        return f"<Fundamentals {self.ticker} {self.period_date}>"
