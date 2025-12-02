from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models import Company, AnalysisScore, LLMReport
from app.schemas import (
    CompanyResponse,
    CompanyListResponse,
    CompanyDetailResponse,
    AnalysisScoreResponse,
    ScenarioAnalysisResponse,
    LLMReportResponse,
)
from app.services import LLMService, ScenarioService

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/", response_model=list[CompanyListResponse])
def list_stocks(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    sector: Optional[str] = None,
    platform: Optional[str] = None,
    recommendation: Optional[str] = None,
    min_score: Optional[int] = Query(None, ge=0, le=100),
    sort_by: str = Query("overall_score", regex="^(overall_score|expected_5yr_cagr|asymmetry_ratio|market_cap)$"),
    sort_desc: bool = True,
    db: Session = Depends(get_db),
):
    """List all stocks with optional filters."""
    query = db.query(Company).outerjoin(AnalysisScore)
    
    # Apply filters
    if sector:
        query = query.filter(Company.sector == sector)
    
    if platform:
        query = query.filter(Company.platform_tags.contains([platform]))
    
    if recommendation:
        query = query.filter(AnalysisScore.recommendation == recommendation)
    
    if min_score is not None:
        query = query.filter(AnalysisScore.overall_score >= min_score)
    
    # Apply sorting
    sort_column = {
        "overall_score": AnalysisScore.overall_score,
        "expected_5yr_cagr": AnalysisScore.expected_5yr_cagr,
        "asymmetry_ratio": AnalysisScore.asymmetry_ratio,
        "market_cap": Company.market_cap,
    }.get(sort_by, AnalysisScore.overall_score)
    
    if sort_desc:
        query = query.order_by(sort_column.desc().nullslast())
    else:
        query = query.order_by(sort_column.asc().nullsfirst())
    
    companies = query.offset(skip).limit(limit).all()
    
    # Build response with analysis data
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


@router.get("/{ticker}", response_model=CompanyDetailResponse)
def get_stock(ticker: str, db: Session = Depends(get_db)):
    """Get detailed information for a specific stock."""
    company = db.query(Company).filter(Company.ticker == ticker.upper()).first()
    if not company:
        raise HTTPException(status_code=404, detail=f"Stock {ticker} not found")
    
    response = CompanyDetailResponse(
        ticker=company.ticker,
        name=company.name,
        sector=company.sector,
        industry=company.industry,
        description=company.description,
        market_cap=company.market_cap,
        current_price=company.current_price,
        exchange=company.exchange,
        platform_tags=company.platform_tags or [],
        created_at=company.created_at,
        updated_at=company.updated_at,
    )
    
    if company.analysis_score:
        score = company.analysis_score
        response.technology_platform_score = score.technology_platform_score
        response.moat_score = score.moat_score
        response.unit_economics_score = score.unit_economics_score
        response.leverage_risk_score = score.leverage_risk_score
        response.asymmetry_score = score.asymmetry_score
        response.overall_score = score.overall_score
        response.bear_fair_value = score.bear_fair_value
        response.base_fair_value = score.base_fair_value
        response.bull_fair_value = score.bull_fair_value
        response.expected_value = score.expected_value
        response.expected_5yr_cagr = score.expected_5yr_cagr
        response.upside_pct = score.upside_pct
        response.downside_pct = score.downside_pct
        response.asymmetry_ratio = score.asymmetry_ratio
        response.unit_economics_label = score.unit_economics_label
        response.leverage_label = score.leverage_label
        response.moat_trend = score.moat_trend
        response.recommendation = score.recommendation
        response.recommendation_reason = score.recommendation_reason
    
    # Compute calculation details for transparency
    scenario_service = ScenarioService(db)
    response.calculation_details = scenario_service.compute_calculation_details(company)
    
    return response


@router.get("/{ticker}/scores", response_model=AnalysisScoreResponse)
def get_stock_scores(ticker: str, db: Session = Depends(get_db)):
    """Get analysis scores for a specific stock."""
    score = db.query(AnalysisScore).filter(AnalysisScore.ticker == ticker.upper()).first()
    if not score:
        raise HTTPException(status_code=404, detail=f"Scores not found for {ticker}")
    
    return AnalysisScoreResponse.model_validate(score)


@router.get("/{ticker}/scenarios", response_model=ScenarioAnalysisResponse)
def get_stock_scenarios(ticker: str, db: Session = Depends(get_db)):
    """Get scenario analysis for a specific stock."""
    company = db.query(Company).filter(Company.ticker == ticker.upper()).first()
    if not company:
        raise HTTPException(status_code=404, detail=f"Stock {ticker} not found")
    
    score = company.analysis_score
    if not score:
        raise HTTPException(status_code=404, detail=f"Scenario analysis not found for {ticker}")
    
    return ScenarioAnalysisResponse(
        ticker=company.ticker,
        current_price=company.current_price,
        bear_fair_value=score.bear_fair_value,
        base_fair_value=score.base_fair_value,
        bull_fair_value=score.bull_fair_value,
        expected_value=score.expected_value,
        expected_5yr_cagr=score.expected_5yr_cagr,
        upside_pct=score.upside_pct,
        downside_pct=score.downside_pct,
        asymmetry_ratio=score.asymmetry_ratio,
    )


@router.get("/{ticker}/report", response_model=LLMReportResponse)
def get_stock_report(
    ticker: str,
    regenerate: bool = False,
    db: Session = Depends(get_db),
):
    """Get or generate LLM report for a specific stock."""
    company = db.query(Company).filter(Company.ticker == ticker.upper()).first()
    if not company:
        raise HTTPException(status_code=404, detail=f"Stock {ticker} not found")
    
    # Check for existing report
    report = company.llm_report
    
    if report and not regenerate:
        return LLMReportResponse.model_validate(report)
    
    # Generate new report
    llm_service = LLMService(db)
    report = llm_service.generate_report(company)
    
    if not report:
        raise HTTPException(
            status_code=503,
            detail="Unable to generate report. Check OpenAI API key configuration."
        )
    
    db.commit()
    return LLMReportResponse.model_validate(report)
