from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from app.database import get_db
from app.models import Company, AnalysisScore
from app.schemas import CompanyListResponse, RecommendationResponse

router = APIRouter(prefix="/screener", tags=["screener"])


@router.get("/top-picks", response_model=list[RecommendationResponse])
def get_top_picks(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Get top asymmetric risk/reward opportunities."""
    results = (
        db.query(Company, AnalysisScore)
        .join(AnalysisScore)
        .filter(AnalysisScore.recommendation.in_(["High Conviction Buy", "Speculative Buy"]))
        .order_by(desc(AnalysisScore.asymmetry_ratio))
        .limit(limit)
        .all()
    )
    
    return [
        RecommendationResponse(
            ticker=company.ticker,
            name=company.name,
            recommendation=score.recommendation,
            recommendation_reason=score.recommendation_reason,
            expected_5yr_cagr=score.expected_5yr_cagr,
            asymmetry_ratio=score.asymmetry_ratio,
            overall_score=score.overall_score,
        )
        for company, score in results
    ]


@router.get("/by-platform/{platform}", response_model=list[CompanyListResponse])
def get_by_platform(
    platform: str,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Get stocks by innovation platform tag."""
    # Get all companies and filter in Python for reliable cross-database support
    all_companies = (
        db.query(Company)
        .outerjoin(AnalysisScore)
        .order_by(desc(AnalysisScore.overall_score))
        .all()
    )
    
    # Filter by platform tag in Python (works with any JSON storage)
    companies = [
        c for c in all_companies 
        if c.platform_tags and platform in c.platform_tags
    ][:limit]
    
    result = []
    for company in companies:
        item = CompanyListResponse(
            ticker=company.ticker,
            name=company.name,
            sector=company.sector,
            industry=company.industry,
            market_cap=company.market_cap,
            current_price=company.current_price,
            platform_tags=company.platform_tags or [],
        )
        
        if company.analysis_score:
            item.recommendation = company.analysis_score.recommendation
            item.expected_5yr_cagr = company.analysis_score.expected_5yr_cagr
            item.asymmetry_ratio = company.analysis_score.asymmetry_ratio
            item.overall_score = company.analysis_score.overall_score
        
        result.append(item)
    
    return result


@router.get("/by-recommendation/{recommendation}", response_model=list[CompanyListResponse])
def get_by_recommendation(
    recommendation: str,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Get stocks by recommendation type."""
    valid_recommendations = [
        "High Conviction Buy",
        "Speculative Buy",
        "Hold",
        "Avoid",
        "Short Thesis",
    ]
    
    if recommendation not in valid_recommendations:
        recommendation = recommendation.replace("-", " ").title()
    
    companies = (
        db.query(Company)
        .join(AnalysisScore)
        .filter(AnalysisScore.recommendation == recommendation)
        .order_by(desc(AnalysisScore.overall_score))
        .limit(limit)
        .all()
    )
    
    result = []
    for company in companies:
        item = CompanyListResponse(
            ticker=company.ticker,
            name=company.name,
            sector=company.sector,
            industry=company.industry,
            market_cap=company.market_cap,
            current_price=company.current_price,
            platform_tags=company.platform_tags or [],
        )
        
        if company.analysis_score:
            item.recommendation = company.analysis_score.recommendation
            item.expected_5yr_cagr = company.analysis_score.expected_5yr_cagr
            item.asymmetry_ratio = company.analysis_score.asymmetry_ratio
            item.overall_score = company.analysis_score.overall_score
        
        result.append(item)
    
    return result


@router.get("/sectors", response_model=list[str])
def get_sectors(db: Session = Depends(get_db)):
    """Get list of available sectors."""
    sectors = db.query(Company.sector).distinct().filter(Company.sector.isnot(None)).all()
    return sorted([s[0] for s in sectors])


@router.get("/platforms", response_model=list[str])
def get_platforms():
    """Get list of available innovation platform tags."""
    return [
        "AI",
        "Robotics",
        "Energy Storage",
        "Genomics",
        "Fintech",
        "Quantum",
        "Autonomous Vehicles",
        "Space",
        "Semiconductor",
        "Cloud",
    ]


@router.get("/recommendations", response_model=list[str])
def get_recommendations():
    """Get list of recommendation types."""
    return [
        "High Conviction Buy",
        "Speculative Buy",
        "Hold",
        "Avoid",
        "Short Thesis",
    ]


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Get summary statistics."""
    total_stocks = db.query(Company).count()
    analyzed_stocks = db.query(AnalysisScore).count()
    
    recommendation_counts = {}
    for rec in ["High Conviction Buy", "Speculative Buy", "Hold", "Avoid", "Short Thesis"]:
        count = db.query(AnalysisScore).filter(AnalysisScore.recommendation == rec).count()
        recommendation_counts[rec] = count
    
    return {
        "total_stocks": total_stocks,
        "analyzed_stocks": analyzed_stocks,
        "recommendation_counts": recommendation_counts,
    }
