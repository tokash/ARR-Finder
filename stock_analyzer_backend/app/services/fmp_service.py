import httpx
import time
from typing import Optional
from decimal import Decimal
from datetime import date
from app.config import get_settings

settings = get_settings()


class FMPService:
    """Service for interacting with Financial Modeling Prep API."""
    
    BASE_URL = "https://financialmodelingprep.com/api/v3"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.fmp_api_key
        self.client = httpx.Client(timeout=30.0)
    
    def _get(self, endpoint: str, params: Optional[dict] = None) -> dict | list:
        """Make a GET request to FMP API with rate limiting and retry logic."""
        params = params or {}
        params["apikey"] = self.api_key
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        # Rate limiting: ~4 requests/second = 240/minute (well under 300/min limit)
        time.sleep(0.25)
        
        for attempt in range(3):
            try:
                response = self.client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < 2:
                    # Exponential backoff on rate limit
                    wait_time = 2 * (attempt + 1)
                    print(f"Rate limited, waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                raise
    
    def get_company_profile(self, ticker: str) -> Optional[dict]:
        """Get company profile including description, sector, industry."""
        try:
            data = self._get(f"profile/{ticker}")
            if data and len(data) > 0:
                return data[0]
            return None
        except Exception as e:
            print(f"Error fetching profile for {ticker}: {e}")
            return None
    
    def get_income_statement(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get income statement data."""
        try:
            data = self._get(f"income-statement/{ticker}", {"limit": limit})
            return data if data else []
        except Exception as e:
            print(f"Error fetching income statement for {ticker}: {e}")
            return []
    
    def get_balance_sheet(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get balance sheet data."""
        try:
            data = self._get(f"balance-sheet-statement/{ticker}", {"limit": limit})
            return data if data else []
        except Exception as e:
            print(f"Error fetching balance sheet for {ticker}: {e}")
            return []
    
    def get_cash_flow(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get cash flow statement data."""
        try:
            data = self._get(f"cash-flow-statement/{ticker}", {"limit": limit})
            return data if data else []
        except Exception as e:
            print(f"Error fetching cash flow for {ticker}: {e}")
            return []
    
    def get_key_metrics(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get key financial metrics."""
        try:
            data = self._get(f"key-metrics/{ticker}", {"limit": limit})
            return data if data else []
        except Exception as e:
            print(f"Error fetching key metrics for {ticker}: {e}")
            return []
    
    def get_ratios(self, ticker: str, limit: int = 5) -> list[dict]:
        """Get financial ratios."""
        try:
            data = self._get(f"ratios/{ticker}", {"limit": limit})
            return data if data else []
        except Exception as e:
            print(f"Error fetching ratios for {ticker}: {e}")
            return []
    
    def get_quote(self, ticker: str) -> Optional[dict]:
        """Get current stock quote."""
        try:
            data = self._get(f"quote/{ticker}")
            if data and len(data) > 0:
                return data[0]
            return None
        except Exception as e:
            print(f"Error fetching quote for {ticker}: {e}")
            return None
    
    def screen_stocks(
        self,
        market_cap_more_than: int = 500_000_000,
        sector: Optional[str] = None,
        exchange: str = "NYSE,NASDAQ",
        country: str = "US",
        limit: int = 1000,
    ) -> list[dict]:
        """Screen stocks based on criteria."""
        try:
            params = {
                "marketCapMoreThan": market_cap_more_than,
                "exchange": exchange,
                "country": country,
                "limit": limit,
            }
            if sector:
                params["sector"] = sector
            
            data = self._get("stock-screener", params)
            return data if data else []
        except Exception as e:
            print(f"Error screening stocks: {e}")
            return []
    
    # Mega-cap stable companies to exclude (not disruptive/fast-growing)
    EXCLUDED_TICKERS = {
        "MSFT", "AAPL", "GOOG", "GOOGL", "META", "AMZN", "NFLX",
        "BRK.A", "BRK.B", "JPM", "V", "MA", "JNJ", "PG", "UNH",
        "HD", "KO", "PEP", "MRK", "ABBV", "CVX", "XOM", "WMT",
        "COST", "MCD", "DIS", "CSCO", "VZ", "T", "INTC", "IBM",
        "ORCL", "ACN", "TXN", "QCOM", "HON", "LMT", "RTX", "BA",
        "CAT", "MMM", "GE", "UPS", "FDX",
    }
    
    # Maximum market cap for "disruptive" companies ($300B)
    MAX_MARKET_CAP = 300_000_000_000
    
    def get_disruptive_stocks(self, min_market_cap: int = 500_000_000) -> list[dict]:
        """Get disruptive tech stocks across all innovation platforms.
        
        Filters out mega-cap stable companies and focuses on fast-growing
        disruptive companies in AI, robotics, quantum, energy, biotech, etc.
        """
        sectors = [
            "Technology",           # AI, cloud, semiconductors, software
            "Healthcare",           # Biotech, genomics, medical devices
            "Industrials",          # Robotics, automation, aerospace
            "Consumer Cyclical",    # EV, clean tech consumer
            "Communication Services",  # AI platforms, digital media
            "Energy",               # Clean energy, solar, batteries
            "Financial Services",   # Fintech
        ]
        
        all_stocks = []
        seen_tickers = set()
        
        for sector in sectors:
            stocks = self.screen_stocks(
                market_cap_more_than=min_market_cap,
                sector=sector,
            )
            
            for stock in stocks:
                ticker = stock.get("symbol", "")
                market_cap = stock.get("marketCap", 0) or 0
                
                # Skip if already seen (avoid duplicates)
                if ticker in seen_tickers:
                    continue
                seen_tickers.add(ticker)
                
                # Skip excluded mega-cap stable companies
                if ticker in self.EXCLUDED_TICKERS:
                    continue
                
                # Skip companies above max market cap ceiling
                if market_cap > self.MAX_MARKET_CAP:
                    continue
                
                all_stocks.append(stock)
        
        return all_stocks
    
    def get_tech_stocks(self, min_market_cap: int = 500_000_000) -> list[dict]:
        """Get technology and disruptive tech stocks (legacy method, calls get_disruptive_stocks)."""
        return self.get_disruptive_stocks(min_market_cap)
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()


def parse_fmp_date(date_str: str) -> Optional[date]:
    """Parse date string from FMP API."""
    if not date_str:
        return None
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        return None


def safe_decimal(value) -> Optional[Decimal]:
    """Safely convert value to Decimal."""
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (ValueError, TypeError):
        return None
