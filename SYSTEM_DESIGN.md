# Asymmetric Risk/Reward Stock Analyzer - System Design Document

## Executive Summary

This document outlines the architecture for a web application that identifies asymmetric risk/reward opportunities in US-listed disruptive technology stocks using an ARK Invest-style methodology. The system combines deterministic financial analysis with LLM-powered narrative generation to produce comprehensive investment analyses.

---

## 1. System Architecture Overview

```
+------------------+     +-------------------+     +------------------+
|   Data Layer     | --> |  Analysis Engine  | --> |    Web App       |
|                  |     |                   |     |                  |
| - FMP API        |     | - Scoring Engine  |     | - FastAPI Backend|
| - SEC EDGAR      |     | - Scenario Model  |     | - React Frontend |
| - PostgreSQL     |     | - LLM Narratives  |     | - User Dashboard |
+------------------+     +-------------------+     +------------------+
```

### Core Components

1. **Data Ingestion Service**: Pulls and normalizes financial data from FMP API
2. **Scoring Engine**: Computes deterministic metrics aligned with the analysis framework
3. **Scenario Analysis Module**: Generates bear/base/bull scenarios with probability-weighted valuations
4. **LLM Narrative Engine**: Transforms structured data into ARK-style investment write-ups
5. **Web Application**: FastAPI backend + React frontend for user interaction

---

## 2. Data Architecture

### 2.1 Data Sources

| Source | Data Type | Update Frequency | Cost |
|--------|-----------|------------------|------|
| Financial Modeling Prep (FMP) | Prices, fundamentals, ratios, company profiles | Daily/Quarterly | $29-79/month |
| SEC EDGAR (optional) | 10-K/10-Q filings for deep analysis | Quarterly | Free |

### 2.2 Universe Definition

**Target Universe**: US-listed disruptive technology stocks

**Filtering Criteria**:
- Exchanges: NYSE, NASDAQ
- Sectors: Technology, Healthcare (biotech), Industrials (robotics/automation), Energy (clean tech)
- Market Cap: > $500M (to ensure liquidity and data availability)
- Estimated Universe Size: 400-600 stocks

**Innovation Platform Tags**:
- AI/Machine Learning
- Robotics & Automation
- Energy Storage & Clean Tech
- Genomics & Biotech
- Fintech & Blockchain
- Space & Aerospace
- Quantum Computing
- Autonomous Vehicles

### 2.3 Database Schema (PostgreSQL)

```sql
-- Core Tables
companies (
    ticker VARCHAR PRIMARY KEY,
    name VARCHAR,
    sector VARCHAR,
    industry VARCHAR,
    description TEXT,
    market_cap DECIMAL,
    platform_tags VARCHAR[],  -- ['AI', 'Robotics', etc.]
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)

fundamentals (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR REFERENCES companies(ticker),
    period_date DATE,
    revenue DECIMAL,
    gross_profit DECIMAL,
    operating_income DECIMAL,
    net_income DECIMAL,
    total_debt DECIMAL,
    cash_and_equivalents DECIMAL,
    interest_expense DECIMAL,
    capex DECIMAL,
    free_cash_flow DECIMAL,
    shares_outstanding DECIMAL,
    -- Computed ratios
    gross_margin DECIMAL,
    operating_margin DECIMAL,
    revenue_growth_yoy DECIMAL,
    debt_to_equity DECIMAL,
    interest_coverage DECIMAL
)

daily_prices (
    ticker VARCHAR,
    date DATE,
    open DECIMAL,
    high DECIMAL,
    low DECIMAL,
    close DECIMAL,
    volume BIGINT,
    PRIMARY KEY (ticker, date)
)

analysis_scores (
    ticker VARCHAR PRIMARY KEY,
    -- Section scores (0-100)
    technology_platform_score INTEGER,
    moat_score INTEGER,
    unit_economics_score INTEGER,
    leverage_risk_score INTEGER,
    asymmetry_score INTEGER,
    -- Scenario outputs
    bear_fair_value DECIMAL,
    base_fair_value DECIMAL,
    bull_fair_value DECIMAL,
    expected_value DECIMAL,
    expected_5yr_cagr DECIMAL,
    -- Classification
    recommendation VARCHAR,  -- 'High Conviction Buy', 'Speculative Buy', etc.
    computed_at TIMESTAMP
)

llm_reports (
    ticker VARCHAR PRIMARY KEY,
    report_json JSONB,  -- Full structured report
    report_markdown TEXT,  -- Rendered markdown
    model_used VARCHAR,
    tokens_used INTEGER,
    generated_at TIMESTAMP
)
```

---

## 3. Analysis Engine Design

### 3.1 Scoring Engine (Deterministic)

Each company receives scores across five dimensions, mapped to the analysis framework:

#### 3.1.1 Technology Platform Score (0-100)

**Inputs**:
- Industry/sector classification
- Keyword analysis of company description
- R&D spending as % of revenue
- Patent activity (optional, future enhancement)

**Logic**:
```python
def compute_platform_score(company):
    base_score = 0
    
    # Platform tag bonus (max 40 points)
    platform_weights = {
        'AI': 10, 'Robotics': 10, 'Energy Storage': 10,
        'Genomics': 10, 'Fintech': 8, 'Quantum': 10,
        'Autonomous Vehicles': 10, 'Space': 8
    }
    for tag in company.platform_tags:
        base_score += platform_weights.get(tag, 5)
    base_score = min(base_score, 40)
    
    # R&D intensity bonus (max 30 points)
    rd_ratio = company.rd_expense / company.revenue
    if rd_ratio > 0.20: base_score += 30
    elif rd_ratio > 0.15: base_score += 25
    elif rd_ratio > 0.10: base_score += 20
    elif rd_ratio > 0.05: base_score += 10
    
    # Growth trajectory bonus (max 30 points)
    if company.revenue_growth_3yr_cagr > 0.30: base_score += 30
    elif company.revenue_growth_3yr_cagr > 0.20: base_score += 25
    elif company.revenue_growth_3yr_cagr > 0.10: base_score += 15
    
    return min(base_score, 100)
```

#### 3.1.2 Moat Score (0-100)

**Inputs**:
- Gross margin level and trend
- Revenue concentration (if available)
- Market share indicators
- Switching cost proxies (SaaS metrics, recurring revenue %)

**Logic**:
- High gross margins (>60%) suggest pricing power
- Improving margins suggest strengthening moat
- High recurring revenue % suggests sticky customers

#### 3.1.3 Unit Economics Score (0-100)

**Inputs**:
- Revenue growth rate (3-year CAGR)
- Gross margin trend (improving/stable/declining)
- Operating leverage (change in operating margin vs revenue growth)
- Free cash flow margin trend

**Classification Output**:
- Strong: Score > 75
- Improving: Score 50-75
- Flat: Score 25-50
- Deteriorating: Score < 25

#### 3.1.4 Leverage Risk Score (0-100, inverted - higher = safer)

**Inputs**:
- Net Debt / EBITDA ratio
- Interest coverage ratio
- Debt maturity profile (if available)
- Cash runway

**Credit Risk Map**:
```python
def compute_leverage_risk(company):
    net_debt_ebitda = (company.total_debt - company.cash) / company.ebitda
    interest_coverage = company.ebitda / company.interest_expense
    
    if net_debt_ebitda < 1 and interest_coverage > 10:
        return 100, "Leverage is fuel"
    elif net_debt_ebitda < 3 and interest_coverage > 5:
        return 70, "Leverage is neutral"
    elif net_debt_ebitda < 5 and interest_coverage > 2:
        return 40, "Leverage is concerning"
    else:
        return 10, "Leverage is dangerous"
```

#### 3.1.5 Asymmetry Score (0-100)

**Computed from scenario analysis outputs**:
- Upside potential: (Bull Fair Value - Current Price) / Current Price
- Downside risk: (Current Price - Bear Fair Value) / Current Price
- Asymmetry ratio: Upside / Downside

```python
def compute_asymmetry_score(upside_pct, downside_pct, expected_cagr):
    asymmetry_ratio = upside_pct / max(downside_pct, 0.01)
    
    if asymmetry_ratio > 3 and expected_cagr > 0.20:
        return 100  # Highly asymmetric, positive expected value
    elif asymmetry_ratio > 2 and expected_cagr > 0.10:
        return 75
    elif asymmetry_ratio > 1.5 and expected_cagr > 0.05:
        return 50
    elif asymmetry_ratio > 1:
        return 25
    else:
        return 0  # Negative asymmetry
```

### 3.2 Scenario Analysis Module

For each company, generate three explicit scenarios:

#### Scenario Parameters

| Parameter | Bear Case | Base Case | Bull Case |
|-----------|-----------|-----------|-----------|
| Revenue CAGR | Historical - 50% | Historical | Historical + 30% |
| Margin Trajectory | -200bps/yr | Stable | +100bps/yr |
| Terminal Multiple | 0.5x sector avg | 1x sector avg | 1.5x sector avg |
| Probability | 20-30% | 40-50% | 20-30% |

#### Fair Value Calculation

```python
def calculate_fair_value(company, scenario):
    # 5-year projection
    projected_revenue = company.revenue * (1 + scenario.revenue_cagr) ** 5
    projected_margin = company.operating_margin + (scenario.margin_change * 5)
    projected_earnings = projected_revenue * projected_margin
    
    # Terminal value using sector-appropriate multiple
    terminal_value = projected_earnings * scenario.terminal_multiple
    
    # Discount back at 12% cost of equity
    fair_value = terminal_value / (1.12 ** 5)
    fair_value_per_share = fair_value / company.shares_outstanding
    
    return fair_value_per_share

def calculate_expected_value(company):
    bear_fv = calculate_fair_value(company, bear_scenario)
    base_fv = calculate_fair_value(company, base_scenario)
    bull_fv = calculate_fair_value(company, bull_scenario)
    
    expected_value = (
        0.25 * bear_fv +
        0.50 * base_fv +
        0.25 * bull_fv
    )
    
    expected_cagr = (expected_value / company.current_price) ** 0.2 - 1
    
    return expected_value, expected_cagr
```

### 3.3 Classification Logic

Based on composite scores and scenario outputs:

```python
def classify_recommendation(scores, scenario_outputs):
    asymmetry = scenario_outputs.asymmetry_ratio
    expected_cagr = scenario_outputs.expected_5yr_cagr
    leverage_safe = scores.leverage_risk > 50
    unit_econ_strong = scores.unit_economics > 50
    
    if asymmetry > 3 and expected_cagr > 0.25 and leverage_safe and unit_econ_strong:
        return "High Conviction Buy"
    elif asymmetry > 2 and expected_cagr > 0.15:
        return "Speculative Buy"
    elif asymmetry > 1 and expected_cagr > 0.05:
        return "Hold"
    elif asymmetry < 0.5 or expected_cagr < -0.10:
        return "Short Thesis"
    else:
        return "Avoid"
```

---

## 4. LLM Narrative Engine

### 4.1 Design Philosophy

The LLM is NOT the decision-maker. It is a narrative generator that:
1. Receives structured data (scores, metrics, scenario outputs) as JSON
2. Transforms this into the 8-section ARK-style report format
3. Is explicitly constrained to use only provided data (no hallucinations)

### 4.2 Prompt Architecture

```python
SYSTEM_PROMPT = """
You are an expert deep-technology investment analyst.
You will receive structured financial data and analysis scores for a company.
Your job is to produce a complete investment analysis following the exact format below.

CRITICAL RULES:
1. Use ONLY the data provided in the input JSON
2. Do NOT invent or hallucinate any numbers
3. If data is missing, explicitly state "Data not available"
4. All numeric claims must reference the provided metrics
5. Follow the exact 8-section format with no deviations

[Full 8-section template from user's prompt...]
"""

USER_PROMPT_TEMPLATE = """
Analyze the following company using the provided data:

Company: {ticker} - {name}
Sector: {sector}
Industry: {industry}

FINANCIAL METRICS:
{financial_metrics_json}

COMPUTED SCORES:
{scores_json}

SCENARIO ANALYSIS:
{scenario_outputs_json}

PRE-COMPUTED CLASSIFICATION: {recommendation}

Generate the full 8-section analysis report.
"""
```

### 4.3 Token Optimization Strategy

To minimize costs while maintaining quality:

1. **Tiered Generation**:
   - Tier 1 (Summary only): ~500 tokens output - for list views
   - Tier 2 (Full report): ~2,500 tokens output - for detail pages

2. **Caching Strategy**:
   - Cache reports for 7 days (or until new quarterly data)
   - Pre-generate reports for top 50 asymmetric plays nightly

3. **Model Selection**:
   - Use GPT-4o-mini for Tier 1 summaries
   - Use GPT-4o for Tier 2 full reports

---

## 5. Cost Analysis

### 5.1 Data Costs (FMP API)

| Plan | Price | API Calls/Day | Sufficient For |
|------|-------|---------------|----------------|
| Starter | $29/month | 300 | MVP (manual refresh) |
| Professional | $79/month | 750 | Production (daily refresh) |

**Recommendation**: Start with Professional ($79/month) for daily automated updates.

### 5.2 LLM Costs (OpenAI)

#### Token Estimates per Report

| Report Type | Input Tokens | Output Tokens | Total |
|-------------|--------------|---------------|-------|
| Tier 1 Summary | ~1,500 | ~500 | 2,000 |
| Tier 2 Full Report | ~2,000 | ~2,500 | 4,500 |

#### Pricing (as of 2024)

| Model | Input (per 1M) | Output (per 1M) |
|-------|----------------|-----------------|
| GPT-4o | $2.50 | $10.00 |
| GPT-4o-mini | $0.15 | $0.60 |

#### Monthly Cost Scenarios

**Scenario A: Conservative Usage (MVP)**
- Universe: 500 stocks
- Full reports generated: 50/month (top picks only)
- Summaries generated: 200/month (on-demand)

| Item | Calculation | Cost |
|------|-------------|------|
| Full Reports (GPT-4o) | 50 x 4,500 tokens = 225K tokens | $2.81 |
| Summaries (GPT-4o-mini) | 200 x 2,000 tokens = 400K tokens | $0.30 |
| **Total LLM** | | **~$3/month** |

**Scenario B: Moderate Usage (Growth)**
- Full reports: 200/month
- Summaries: 500/month

| Item | Calculation | Cost |
|------|-------------|------|
| Full Reports (GPT-4o) | 200 x 4,500 = 900K tokens | $11.25 |
| Summaries (GPT-4o-mini) | 500 x 2,000 = 1M tokens | $0.75 |
| **Total LLM** | | **~$12/month** |

**Scenario C: Heavy Usage (Scale)**
- Full reports: 500/month (entire universe)
- Summaries: 2,000/month
- Daily refresh of top 50

| Item | Calculation | Cost |
|------|-------------|------|
| Full Reports (GPT-4o) | 500 x 4,500 = 2.25M tokens | $28.13 |
| Summaries (GPT-4o-mini) | 2,000 x 2,000 = 4M tokens | $3.00 |
| Daily Top 50 Refresh | 50 x 30 x 4,500 = 6.75M tokens | $84.38 |
| **Total LLM** | | **~$115/month** |

### 5.3 Infrastructure Costs

| Component | Service | Estimated Cost |
|-----------|---------|----------------|
| Database | PostgreSQL (managed) | $15-50/month |
| Backend Server | VPS or Cloud Run | $20-50/month |
| Frontend Hosting | Vercel/Netlify | Free-$20/month |
| Background Jobs | Same server or Cloud Functions | Included |

### 5.4 Total Monthly Cost Summary

| Phase | Data | LLM | Infra | Total |
|-------|------|-----|-------|-------|
| MVP | $29 | $3 | $35 | **~$67/month** |
| Growth | $79 | $12 | $70 | **~$161/month** |
| Scale | $79 | $115 | $120 | **~$314/month** |

---

## 6. Web Application Design

### 6.1 Backend (FastAPI)

```
/api
  /stocks
    GET /                    # List all stocks with filters
    GET /{ticker}            # Get stock details + scores
    GET /{ticker}/report     # Get or generate LLM report
    GET /{ticker}/scenarios  # Get scenario analysis details
  
  /screener
    GET /top-picks           # Top asymmetric opportunities
    GET /by-platform/{tag}   # Filter by innovation platform
    GET /by-recommendation   # Filter by recommendation type
  
  /admin
    POST /refresh-data       # Trigger data refresh
    POST /regenerate-scores  # Recompute all scores
    GET /job-status          # Check background job status
```

### 6.2 Frontend (React + Next.js)

**Pages**:

1. **Dashboard** (`/`)
   - Summary stats (total stocks analyzed, top picks count)
   - Quick filters by recommendation type
   - Top 10 asymmetric opportunities table

2. **Screener** (`/screener`)
   - Full filterable/sortable table
   - Filters: Platform tags, market cap, recommendation, scores
   - Columns: Ticker, Name, Platform, Expected CAGR, Asymmetry, Recommendation
   - Click row to expand summary or navigate to detail

3. **Stock Detail** (`/stock/{ticker}`)
   - Header: Company info, current price, recommendation badge
   - Scores dashboard (radar chart or gauges)
   - Scenario analysis table with fair values
   - Full LLM-generated report (lazy-loaded)
   - Historical price chart

4. **Watchlist** (`/watchlist`)
   - User's saved stocks
   - Alerts for recommendation changes

### 6.3 User Authentication (Future)

For commercial product:
- Auth0 or Supabase Auth
- Subscription tiers (Free: 10 reports/month, Pro: unlimited)
- API key management for programmatic access

---

## 7. Data Pipeline & Scheduling

### 7.1 Daily Jobs (via Celery or APScheduler)

```
06:00 UTC - Market Data Refresh
  - Pull latest prices for all tickers
  - Update market caps
  - ~500 API calls

07:00 UTC - Score Recomputation
  - Recompute all scores based on latest prices
  - Update recommendations
  - ~5 minutes compute time

08:00 UTC - Top Picks Report Refresh
  - Regenerate LLM reports for top 20 movers
  - ~20 API calls to OpenAI
```

### 7.2 Quarterly Jobs

```
After earnings season (Feb, May, Aug, Nov)
  - Pull new fundamental data
  - Recalculate all scenario analyses
  - Regenerate all cached reports
```

### 7.3 On-Demand

```
User requests stock detail
  - If report cache > 7 days old, regenerate
  - If no report exists, generate and cache
```

---

## 8. MVP Roadmap

### Phase 1: Foundation (Weeks 1-2)
- [ ] Set up PostgreSQL database with schema
- [ ] Implement FMP API integration
- [ ] Build data ingestion pipeline for 500 stocks
- [ ] Create basic scoring engine

### Phase 2: Analysis Engine (Weeks 3-4)
- [ ] Implement all 5 scoring dimensions
- [ ] Build scenario analysis module
- [ ] Create classification logic
- [ ] Test with sample stocks

### Phase 3: LLM Integration (Week 5)
- [ ] Design and test prompt templates
- [ ] Implement report generation with caching
- [ ] Add token tracking and cost monitoring

### Phase 4: Web Application (Weeks 6-8)
- [ ] Build FastAPI backend with all endpoints
- [ ] Create React frontend with screener and detail pages
- [ ] Implement filtering and sorting
- [ ] Add basic styling and UX polish

### Phase 5: Production Hardening (Weeks 9-10)
- [ ] Set up background job scheduling
- [ ] Add monitoring and alerting
- [ ] Implement rate limiting
- [ ] Deploy to production environment

### Phase 6: Commercial Features (Weeks 11-12)
- [ ] Add user authentication
- [ ] Implement subscription tiers
- [ ] Add watchlist and alerts
- [ ] Create API documentation

---

## 9. Kill Criteria & Monitoring

### System Health Metrics
- API response times < 500ms (p95)
- LLM generation success rate > 99%
- Data freshness < 24 hours
- Score computation accuracy (backtested)

### Investment Thesis Validation
- Track recommendation accuracy over time
- Compare "High Conviction Buy" performance vs S&P 500
- Monitor for systematic biases in scoring

---

## 10. Technical Stack Summary

| Layer | Technology |
|-------|------------|
| Language | Python 3.11+ |
| Backend Framework | FastAPI |
| Database | PostgreSQL 15 |
| ORM | SQLAlchemy 2.0 |
| Task Queue | Celery + Redis |
| LLM | OpenAI API (GPT-4o, GPT-4o-mini) |
| Frontend | React 18 + Next.js 14 |
| Styling | Tailwind CSS |
| Hosting | Railway / Render / AWS |
| CI/CD | GitHub Actions |

---

## Appendix A: FMP API Endpoints Used

| Endpoint | Purpose | Calls/Stock |
|----------|---------|-------------|
| `/profile/{ticker}` | Company info, description | 1 |
| `/income-statement/{ticker}` | Revenue, margins | 1 |
| `/balance-sheet-statement/{ticker}` | Debt, cash | 1 |
| `/cash-flow-statement/{ticker}` | FCF, capex | 1 |
| `/ratios/{ticker}` | Pre-computed ratios | 1 |
| `/historical-price-full/{ticker}` | Daily prices | 1 |
| `/stock-screener` | Universe filtering | 1 (total) |

**Total per full refresh**: ~3,000 calls for 500 stocks

---

## Appendix B: Sample LLM Output Structure

```json
{
  "ticker": "NVDA",
  "generated_at": "2024-01-15T08:00:00Z",
  "sections": {
    "summary": {
      "what_company_is": "...",
      "upside_drivers": "...",
      "downside_threats": "...",
      "optionality_vs_risk": "...",
      "recommendation": "High Conviction Buy"
    },
    "technology_platform": { ... },
    "market_position": { ... },
    "unit_economics": { ... },
    "capital_structure": { ... },
    "scenario_analysis": { ... },
    "kill_criteria": [ ... ],
    "asymmetric_assessment": { ... },
    "final_verdict": { ... }
  },
  "metadata": {
    "model": "gpt-4o",
    "input_tokens": 2100,
    "output_tokens": 2400,
    "cost_usd": 0.029
  }
}
```
