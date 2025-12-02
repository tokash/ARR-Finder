import json
from typing import Optional
from decimal import Decimal
from datetime import datetime
from sqlalchemy.orm import Session
from openai import OpenAI
from app.config import get_settings
from app.models import Company, Fundamentals, AnalysisScore, LLMReport

settings = get_settings()


SYSTEM_PROMPT = """You are a deep-technology investment analyst at ARK Invest.
Your job is to evaluate companies operating on exponential technology platforms.
Financials matter, but only insofar as they affect the ability to scale into a dominant position.
You prioritize adoption S-curves, cost-decline curves, and optionality over short-term profit.
Think in 5-10 year horizons, not quarters.
Do not hedge - every conclusion must be explicit.

CRITICAL RULES:
1. Use ONLY the data provided in the input JSON as your factual foundation
2. Do NOT invent or hallucinate any numbers - reference the provided metrics
3. If data is missing, explicitly state "Data not available"
4. The numeric scenario metrics provided are 5-year projections; extend your reasoning to a 10-year exponential horizon as ARK would
5. Follow the exact 9-section format (0-8) with no deviations

Use the exact structure below:

0. Summary (5 sentences max)
State: What exponential platform(s) the company sits on, the core thesis for massive upside, the key constraint that could kill it, whether technology momentum > financial risk, and final recommendation (High Conviction / Speculative / Avoid).

1. Technology Platform & Exponential Curve Position
For each relevant platform (AI compute, quantum, robotics, next-gen cloud infra, etc.):
- Describe the innovation platform
- Place it on the adoption S-curve (embryonic / early / accelerating / maturing)
- Identify the bottlenecks driving slowdowns
- Identify the drivers pushing acceleration
- Apply Wright's Law: estimate cost-decline trajectory linked to cumulative production
- Explain how the company participates in (or benefits from) this cost-decline flywheel
- Summarize how the exponential curve enables multi-order-of-magnitude growth
This section must focus on exponential dynamics, not linear projections.

2. Market Structure & Strategic Positioning
Explain: What problem the company solves, why this problem becomes more severe as compute demand compounds, competitive landscape vs hyperscalers or incumbents, whether the company's strategy is speed-based/specialization-based/scale-based, how switching costs evolve as models grow larger and workloads become sticky, whether the company has an innovation velocity advantage.
Optionality: list future business lines enabled by current infrastructure.
Conclude: Is the strategic position gaining momentum, stable, or losing ground?

3. Cost Declines, Margins at Scale, and Capacity Flywheels
Focus on scale economics and cost curves, not GAAP margins today.
Analyze: How unit costs fall with scale (Wright's Law applied to GPUs, interconnect, datacenter buildouts), whether gross margins expand once utilization crosses critical thresholds, whether operating leverage becomes extreme at scale, whether the company can achieve hyperscaler-like economics without being a hyperscaler, how faster deployment cycles create an innovation spiral (deploy → learn → redeploy faster).
Direct conclusion statement: Long-term scaling economics: strong / promising / unclear / weak.

4. Capital Structure as a Scaling Tool
Debt is not judged traditionally - evaluate whether leverage accelerates scale enough to justify risk.
Explain: How debt financings help capture early exponential demand, whether capital markets are likely to refinance a company that sits on a validated exponential curve, whether the debt increases optionality (capacity now > profits now), the actual killer risk (liquidity freeze combined with slowing demand), scenario where leverage becomes lethal vs scenario where it becomes a competitive weapon.
Conclude: Leverage stance: accelerator / neutral / dangerous.

5. 10-Year Exponential Scenario Analysis (ARK style)
Use high volatility, long horizon, asymmetric outcomes:

Bear (10-30%): Failure mechanism (tech stalls, competition commoditizes infra, demand slows), compute volume CAGR, utilization rates, capital access, long-term equity value outcome (numeric).

Base (40-60%): Reasonable exponential adoption, moderate cost declines, sustainable capital access, long-term equity value outcome (numeric).

Bull (10-30%): Explosive compute demand, dominant niche in AI infra, fast cost declines + capacity scale, multiple optional new business lines unlocked, long-term equity value outcome (numeric, multi-X).

Expected Value: Compute Pbear × ValueBear + Pbase × ValueBase + Pbull × ValueBull. Then compute an implied 10-year CAGR.

6. Thesis Validation Signals (Exponential Indicators)
List objective, forward-looking signals that confirm or kill the thesis:
- acceleration or deceleration in compute-hour demand
- gross margin expansion linked to higher utilization
- deployment speed (new racks, new DCs, new nodes)
- success/failure in refinancing capital
- hyperscaler client wins or losses
- AI model proliferation growth rates
- slowdown in price-performance curves (bad)
- slowdown in datacenter buildout velocity (bad)
Each must include: threshold, direction, and implication.

7. Asymmetric Risk/Reward Analysis (Exponential Lens)
Explain: Maximum plausible 10-year upside (in % or X), realistic downside (0-100% loss), whether the distribution is convex, whether this belongs in a high-conviction exponential basket or a speculative satellite basket, whether the company benefits from power-law dynamics (few winners take most).
Finish with one sentence: Risk/Reward: asymmetric / neutral / negative.

8. Final Verdict (choose one)
- High Conviction Buy (multi-order-of-magnitude upside, validated exponential curve)
- Speculative Buy (high risk, high optionality, unclear scaling but potentially huge)
- Hold
- Avoid
- Short

Provide a single concise explanation tied to the exponential thesis."""


class LLMService:
    """Service for generating LLM-powered investment reports."""
    
    def __init__(self, db: Session):
        self.db = db
        self.client = None
        if settings.openai_api_key:
            self.client = OpenAI(api_key=settings.openai_api_key)
    
    def _prepare_company_data(self, company: Company) -> dict:
        """Prepare company data for LLM input."""
        # Get latest fundamentals
        fundamentals = (
            self.db.query(Fundamentals)
            .filter(Fundamentals.ticker == company.ticker)
            .order_by(Fundamentals.period_date.desc())
            .first()
        )
        
        # Get analysis scores
        analysis = (
            self.db.query(AnalysisScore)
            .filter(AnalysisScore.ticker == company.ticker)
            .first()
        )
        
        def decimal_to_float(val):
            if val is None:
                return None
            if isinstance(val, Decimal):
                return float(val)
            return val
        
        data = {
            "company": {
                "ticker": company.ticker,
                "name": company.name,
                "sector": company.sector,
                "industry": company.industry,
                "description": company.description,
                "market_cap": decimal_to_float(company.market_cap),
                "current_price": decimal_to_float(company.current_price),
                "platform_tags": company.platform_tags or [],
            },
            "fundamentals": {},
            "scores": {},
            "scenarios": {},
        }
        
        if fundamentals:
            data["fundamentals"] = {
                "revenue": decimal_to_float(fundamentals.revenue),
                "gross_profit": decimal_to_float(fundamentals.gross_profit),
                "operating_income": decimal_to_float(fundamentals.operating_income),
                "net_income": decimal_to_float(fundamentals.net_income),
                "total_debt": decimal_to_float(fundamentals.total_debt),
                "cash_and_equivalents": decimal_to_float(fundamentals.cash_and_equivalents),
                "free_cash_flow": decimal_to_float(fundamentals.free_cash_flow),
                "gross_margin": decimal_to_float(fundamentals.gross_margin),
                "operating_margin": decimal_to_float(fundamentals.operating_margin),
                "revenue_growth_yoy": decimal_to_float(fundamentals.revenue_growth_yoy),
                "debt_to_equity": decimal_to_float(fundamentals.debt_to_equity),
                "interest_coverage": decimal_to_float(fundamentals.interest_coverage),
                "rd_to_revenue": decimal_to_float(fundamentals.rd_to_revenue),
                "fcf_margin": decimal_to_float(fundamentals.fcf_margin),
            }
        
        if analysis:
            data["scores"] = {
                "technology_platform_score": analysis.technology_platform_score,
                "moat_score": analysis.moat_score,
                "unit_economics_score": analysis.unit_economics_score,
                "leverage_risk_score": analysis.leverage_risk_score,
                "asymmetry_score": analysis.asymmetry_score,
                "overall_score": analysis.overall_score,
                "unit_economics_label": analysis.unit_economics_label,
                "leverage_label": analysis.leverage_label,
                "moat_trend": analysis.moat_trend,
            }
            data["scenarios"] = {
                "bear_fair_value": decimal_to_float(analysis.bear_fair_value),
                "base_fair_value": decimal_to_float(analysis.base_fair_value),
                "bull_fair_value": decimal_to_float(analysis.bull_fair_value),
                "expected_value": decimal_to_float(analysis.expected_value),
                "expected_5yr_cagr": decimal_to_float(analysis.expected_5yr_cagr),
                "upside_pct": decimal_to_float(analysis.upside_pct),
                "downside_pct": decimal_to_float(analysis.downside_pct),
                "asymmetry_ratio": decimal_to_float(analysis.asymmetry_ratio),
                "recommendation": analysis.recommendation,
                "recommendation_reason": analysis.recommendation_reason,
            }
        
        return data
    
    def generate_report(
        self,
        company: Company,
        use_mini: bool = False,
    ) -> Optional[LLMReport]:
        """Generate a full investment report using OpenAI."""
        if not self.client:
            return None
        
        # Prepare data
        company_data = self._prepare_company_data(company)
        
        # Build user prompt
        user_prompt = f"""Analyze the following company using the provided data:

Company: {company_data['company']['ticker']} - {company_data['company']['name']}
Sector: {company_data['company']['sector']}
Industry: {company_data['company']['industry']}

COMPANY DESCRIPTION:
{company_data['company']['description'] or 'Not available'}

PLATFORM TAGS: {', '.join(company_data['company']['platform_tags']) or 'None identified'}

FINANCIAL METRICS:
{json.dumps(company_data['fundamentals'], indent=2)}

COMPUTED SCORES:
{json.dumps(company_data['scores'], indent=2)}

SCENARIO ANALYSIS:
{json.dumps(company_data['scenarios'], indent=2)}

PRE-COMPUTED CLASSIFICATION: {company_data['scenarios'].get('recommendation', 'Not computed')}

Generate the full 8-section analysis report following the exact format specified."""

        # Select model
        model = settings.openai_model_mini if use_mini else settings.openai_model
        
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=3000,
            )
            
            report_text = response.choices[0].message.content
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            
            # Calculate cost
            if "mini" in model.lower():
                cost = (input_tokens * 0.15 + output_tokens * 0.60) / 1_000_000
            else:
                cost = (input_tokens * 2.50 + output_tokens * 10.00) / 1_000_000
            
            # Extract summary (first section)
            summary = ""
            if "0. Summary" in report_text:
                parts = report_text.split("1. Technology")
                if len(parts) > 0:
                    summary = parts[0].replace("0. Summary: Investment Committee Brief", "").replace("0. Summary", "").strip()
                    summary = summary[:500]  # Limit summary length
            
            # Create or update LLMReport
            report = self.db.query(LLMReport).filter(LLMReport.ticker == company.ticker).first()
            if not report:
                report = LLMReport(ticker=company.ticker)
                self.db.add(report)
            
            report.report_json = {
                "input_data": company_data,
                "raw_response": report_text,
            }
            report.report_markdown = report_text
            report.summary = summary
            report.model_used = model
            report.input_tokens = input_tokens
            report.output_tokens = output_tokens
            report.cost_usd = Decimal(str(cost))
            report.generated_at = datetime.utcnow()
            
            return report
            
        except Exception as e:
            print(f"Error generating report for {company.ticker}: {e}")
            return None
    
    def generate_summary_only(self, company: Company) -> Optional[str]:
        """Generate just a summary using the mini model."""
        if not self.client:
            return None
        
        company_data = self._prepare_company_data(company)
        
        user_prompt = f"""Provide a 5-sentence ARK-style investment summary for {company_data['company']['ticker']} - {company_data['company']['name']}.

Key data:
- Sector: {company_data['company']['sector']}
- Platform tags: {', '.join(company_data['company']['platform_tags']) or 'None'}
- Overall score: {company_data['scores'].get('overall_score', 'N/A')}
- Expected 5yr CAGR: {company_data['scenarios'].get('expected_5yr_cagr', 'N/A')}
- Asymmetry ratio: {company_data['scenarios'].get('asymmetry_ratio', 'N/A')}
- Recommendation: {company_data['scenarios'].get('recommendation', 'N/A')}

Format (5 sentences max): What exponential platform(s) the company sits on, the core thesis for massive upside, the key constraint that could kill it, whether technology momentum > financial risk, and final recommendation (High Conviction / Speculative / Avoid)."""

        try:
            response = self.client.chat.completions.create(
                model=settings.openai_model_mini,
                messages=[
                    {"role": "system", "content": "You are a deep-technology investment analyst at ARK Invest. Think in 5-10 year exponential horizons. Be explicit, no hedging."},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=300,
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            print(f"Error generating summary for {company.ticker}: {e}")
            return None
