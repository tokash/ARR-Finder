from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from decimal import Decimal
from datetime import datetime
from app.database import get_db, init_db
from app.models import Company, Fundamentals, AnalysisScore
from app.services import FMPService, ScoringService, ScenarioService
from app.services.fmp_service import safe_decimal, parse_fmp_date
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/init-db")
def initialize_database():
    """Initialize database tables."""
    init_db()
    return {"status": "ok", "message": "Database initialized"}


@router.post("/refresh-stock/{ticker}")
def refresh_single_stock(
    ticker: str,
    db: Session = Depends(get_db),
):
    """Refresh data for a single stock from FMP API."""
    if not settings.fmp_api_key:
        raise HTTPException(status_code=503, detail="FMP API key not configured")
    
    fmp = FMPService()
    ticker = ticker.upper()
    
    try:
        # Get company profile
        profile = fmp.get_company_profile(ticker)
        if not profile:
            raise HTTPException(status_code=404, detail=f"Stock {ticker} not found in FMP")
        
        # Create or update company
        company = db.query(Company).filter(Company.ticker == ticker).first()
        if not company:
            company = Company(ticker=ticker)
            db.add(company)
        
        company.name = profile.get("companyName", ticker)
        company.sector = profile.get("sector")
        company.industry = profile.get("industry")
        company.description = profile.get("description")
        company.market_cap = safe_decimal(profile.get("mktCap"))
        company.current_price = safe_decimal(profile.get("price"))
        company.exchange = profile.get("exchangeShortName")
        company.country = profile.get("country")
        company.website = profile.get("website")
        company.updated_at = datetime.utcnow()
        
        # Identify platform tags
        scoring_service = ScoringService(db)
        company.platform_tags = scoring_service.identify_platform_tags(company)
        
        # Get financial data
        income = fmp.get_income_statement(ticker, limit=1)
        balance = fmp.get_balance_sheet(ticker, limit=1)
        cashflow = fmp.get_cash_flow(ticker, limit=1)
        ratios = fmp.get_ratios(ticker, limit=1)
        
        if income:
            inc = income[0]
            bal = balance[0] if balance else {}
            cf = cashflow[0] if cashflow else {}
            rat = ratios[0] if ratios else {}
            
            # Create or update fundamentals
            period_date = parse_fmp_date(inc.get("date"))
            if period_date:
                fund = (
                    db.query(Fundamentals)
                    .filter(Fundamentals.ticker == ticker, Fundamentals.period_date == period_date)
                    .first()
                )
                if not fund:
                    fund = Fundamentals(ticker=ticker, period_date=period_date)
                    db.add(fund)
                
                fund.period_type = "annual"
                fund.revenue = safe_decimal(inc.get("revenue"))
                fund.gross_profit = safe_decimal(inc.get("grossProfit"))
                fund.operating_income = safe_decimal(inc.get("operatingIncome"))
                fund.net_income = safe_decimal(inc.get("netIncome"))
                fund.rd_expense = safe_decimal(inc.get("researchAndDevelopmentExpenses"))
                fund.sga_expense = safe_decimal(inc.get("sellingGeneralAndAdministrativeExpenses"))
                fund.interest_expense = safe_decimal(inc.get("interestExpense"))
                
                fund.total_assets = safe_decimal(bal.get("totalAssets"))
                fund.total_debt = safe_decimal(bal.get("totalDebt"))
                fund.cash_and_equivalents = safe_decimal(bal.get("cashAndCashEquivalents"))
                fund.total_equity = safe_decimal(bal.get("totalStockholdersEquity"))
                
                fund.operating_cash_flow = safe_decimal(cf.get("operatingCashFlow"))
                fund.capex = safe_decimal(cf.get("capitalExpenditure"))
                fund.free_cash_flow = safe_decimal(cf.get("freeCashFlow"))
                fund.shares_outstanding = safe_decimal(inc.get("weightedAverageShsOut"))
                
                # Ratios
                fund.gross_margin = safe_decimal(rat.get("grossProfitMargin"))
                fund.operating_margin = safe_decimal(rat.get("operatingProfitMargin"))
                fund.net_margin = safe_decimal(rat.get("netProfitMargin"))
                fund.debt_to_equity = safe_decimal(rat.get("debtEquityRatio"))
                fund.interest_coverage = safe_decimal(rat.get("interestCoverage"))
                
                # Computed ratios
                if fund.revenue and fund.rd_expense:
                    fund.rd_to_revenue = fund.rd_expense / fund.revenue
                if fund.revenue and fund.free_cash_flow:
                    fund.fcf_margin = fund.free_cash_flow / fund.revenue
        
        # Compute scores
        analysis = scoring_service.compute_all_scores(company)
        
        # Compute scenarios
        scenario_service = ScenarioService(db)
        scenario_service.update_analysis_with_scenarios(company)
        
        db.commit()
        
        return {
            "status": "ok",
            "ticker": ticker,
            "name": company.name,
            "recommendation": analysis.recommendation if analysis else None,
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        fmp.close()


@router.post("/refresh-universe")
def refresh_universe(
    background_tasks: BackgroundTasks,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Refresh data for all stocks in universe (runs in background)."""
    if not settings.fmp_api_key:
        raise HTTPException(status_code=503, detail="FMP API key not configured")
    
    # Start background task
    background_tasks.add_task(refresh_universe_task, limit)
    
    return {
        "status": "started",
        "message": f"Refreshing up to {limit} stocks in background",
    }


def refresh_universe_task(limit: int):
    """Background task to refresh universe."""
    from app.database import SessionLocal
    
    db = SessionLocal()
    fmp = FMPService()
    
    try:
        # Get tech stocks from FMP
        stocks = fmp.get_tech_stocks(min_market_cap=500_000_000)[:limit]
        
        scoring_service = ScoringService(db)
        scenario_service = ScenarioService(db)
        
        for stock_data in stocks:
            ticker = stock_data.get("symbol")
            if not ticker:
                continue
            
            try:
                # Get or create company
                company = db.query(Company).filter(Company.ticker == ticker).first()
                if not company:
                    company = Company(ticker=ticker)
                    db.add(company)
                
                company.name = stock_data.get("companyName", ticker)
                company.sector = stock_data.get("sector")
                company.industry = stock_data.get("industry")
                company.market_cap = safe_decimal(stock_data.get("marketCap"))
                company.current_price = safe_decimal(stock_data.get("price"))
                company.exchange = stock_data.get("exchangeShortName")
                company.country = stock_data.get("country")
                company.updated_at = datetime.utcnow()
                
                # Identify platform tags
                company.platform_tags = scoring_service.identify_platform_tags(company)
                
                # Get detailed data
                profile = fmp.get_company_profile(ticker)
                if profile:
                    company.description = profile.get("description")
                    company.website = profile.get("website")
                
                # Get financials
                income = fmp.get_income_statement(ticker, limit=1)
                balance = fmp.get_balance_sheet(ticker, limit=1)
                cashflow = fmp.get_cash_flow(ticker, limit=1)
                ratios = fmp.get_ratios(ticker, limit=1)
                
                if income:
                    inc = income[0]
                    bal = balance[0] if balance else {}
                    cf = cashflow[0] if cashflow else {}
                    rat = ratios[0] if ratios else {}
                    
                    period_date = parse_fmp_date(inc.get("date"))
                    if period_date:
                        fund = (
                            db.query(Fundamentals)
                            .filter(Fundamentals.ticker == ticker, Fundamentals.period_date == period_date)
                            .first()
                        )
                        if not fund:
                            fund = Fundamentals(ticker=ticker, period_date=period_date)
                            db.add(fund)
                        
                        fund.period_type = "annual"
                        fund.revenue = safe_decimal(inc.get("revenue"))
                        fund.gross_profit = safe_decimal(inc.get("grossProfit"))
                        fund.operating_income = safe_decimal(inc.get("operatingIncome"))
                        fund.net_income = safe_decimal(inc.get("netIncome"))
                        fund.rd_expense = safe_decimal(inc.get("researchAndDevelopmentExpenses"))
                        fund.interest_expense = safe_decimal(inc.get("interestExpense"))
                        
                        fund.total_debt = safe_decimal(bal.get("totalDebt"))
                        fund.cash_and_equivalents = safe_decimal(bal.get("cashAndCashEquivalents"))
                        fund.total_equity = safe_decimal(bal.get("totalStockholdersEquity"))
                        
                        fund.free_cash_flow = safe_decimal(cf.get("freeCashFlow"))
                        fund.shares_outstanding = safe_decimal(inc.get("weightedAverageShsOut"))
                        
                        fund.gross_margin = safe_decimal(rat.get("grossProfitMargin"))
                        fund.operating_margin = safe_decimal(rat.get("operatingProfitMargin"))
                        fund.debt_to_equity = safe_decimal(rat.get("debtEquityRatio"))
                        fund.interest_coverage = safe_decimal(rat.get("interestCoverage"))
                        
                        if fund.revenue and fund.rd_expense:
                            fund.rd_to_revenue = fund.rd_expense / fund.revenue
                        if fund.revenue and fund.free_cash_flow:
                            fund.fcf_margin = fund.free_cash_flow / fund.revenue
                
                # Compute scores
                scoring_service.compute_all_scores(company)
                scenario_service.update_analysis_with_scenarios(company)
                
                db.commit()
                print(f"Processed {ticker}")
                
            except Exception as e:
                print(f"Error processing {ticker}: {e}")
                db.rollback()
                continue
    
    finally:
        fmp.close()
        db.close()


@router.post("/recompute-scores")
def recompute_all_scores(db: Session = Depends(get_db)):
    """Recompute scores for all companies."""
    companies = db.query(Company).all()
    
    scoring_service = ScoringService(db)
    scenario_service = ScenarioService(db)
    
    processed = 0
    for company in companies:
        try:
            scoring_service.compute_all_scores(company)
            scenario_service.update_analysis_with_scenarios(company)
            processed += 1
        except Exception as e:
            print(f"Error computing scores for {company.ticker}: {e}")
    
    db.commit()
    
    return {
        "status": "ok",
        "processed": processed,
        "total": len(companies),
    }


@router.get("/status")
def get_status(db: Session = Depends(get_db)):
    """Get system status."""
    return {
        "database": "connected",
        "fmp_api_configured": bool(settings.fmp_api_key),
        "openai_api_configured": bool(settings.openai_api_key),
        "total_companies": db.query(Company).count(),
        "total_analyzed": db.query(AnalysisScore).count(),
    }
