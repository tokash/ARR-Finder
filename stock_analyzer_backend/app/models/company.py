from sqlalchemy import Column, String, Numeric, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    ticker = Column(String(20), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    sector = Column(String(100))
    industry = Column(String(100))
    description = Column(Text)
    market_cap = Column(Numeric(20, 2))
    current_price = Column(Numeric(12, 4))
    exchange = Column(String(20))
    country = Column(String(50))
    website = Column(String(255))
    
    # Innovation platform tags stored as JSON array
    # e.g., ["AI", "Robotics", "Energy Storage"]
    platform_tags = Column(JSON, default=list)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    fundamentals = relationship("Fundamentals", back_populates="company", cascade="all, delete-orphan")
    analysis_score = relationship("AnalysisScore", back_populates="company", uselist=False, cascade="all, delete-orphan")
    llm_report = relationship("LLMReport", back_populates="company", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Company {self.ticker}: {self.name}>"
