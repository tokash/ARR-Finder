from typing import Optional
from decimal import Decimal
from sqlalchemy.orm import Session
from app.models import Company, Fundamentals, AnalysisScore


# Innovation platform keywords for tagging
PLATFORM_KEYWORDS = {
    "AI": [
        "artificial intelligence", "machine learning", "deep learning", "neural network", 
        "ai-powered", "generative ai", "llm", "natural language", "computer vision",
        "ai infrastructure", "ai platform", "ai model", "inference", "training data",
        "large language model", "foundation model", "ai chip", "ai accelerator",
    ],
    "Robotics": [
        "robotics", "automation", "autonomous", "robot", "industrial automation", 
        "manufacturing automation", "warehouse automation", "robotic surgery",
        "surgical robot", "collaborative robot", "cobot", "industrial robot",
        "drone", "unmanned", "uav", "agv", "automated guided",
    ],
    "Energy Storage": [
        "battery", "energy storage", "lithium", "ev charging", "renewable energy", 
        "solar", "wind power", "clean energy", "grid storage", "battery management",
        "solid state battery", "lithium ion", "energy transition", "green energy",
        "photovoltaic", "solar panel", "wind turbine", "hydrogen", "fuel cell",
        "clean tech", "decarbonization", "carbon capture", "sustainable energy",
    ],
    "Genomics": [
        "genomics", "gene therapy", "crispr", "dna sequencing", "biotech", "biotechnology", 
        "pharmaceutical", "drug discovery", "gene editing", "mrna", "cell therapy",
        "immunotherapy", "oncology", "precision medicine", "bioinformatics",
        "synthetic biology", "protein engineering", "antibody", "biologics",
        "clinical trial", "fda approval", "therapeutic", "rare disease",
    ],
    "Fintech": [
        "fintech", "digital payments", "blockchain", "cryptocurrency", "digital banking", 
        "payment processing", "neobank", "mobile payments", "buy now pay later",
        "bnpl", "crypto", "defi", "digital wallet", "payment gateway",
        "insurtech", "regtech", "lending platform", "peer to peer",
    ],
    "Quantum": [
        "quantum computing", "quantum", "qubit", "quantum processor", "quantum algorithm",
        "quantum cryptography", "quantum sensing", "superconducting", "ion trap",
        "quantum supremacy", "quantum advantage", "quantum simulation",
    ],
    "Autonomous Vehicles": [
        "autonomous vehicle", "self-driving", "lidar", "adas", "electric vehicle", "ev",
        "autonomous driving", "driver assistance", "autopilot", "robo-taxi",
        "ev manufacturer", "electric car", "ev battery", "charging network",
        "vehicle-to-grid", "connected car", "mobility as a service",
    ],
    "Space": [
        "space", "satellite", "aerospace", "rocket", "orbital", "spacecraft",
        "launch vehicle", "space station", "low earth orbit", "leo",
        "space exploration", "space tourism", "satellite constellation",
        "earth observation", "space infrastructure", "reusable rocket",
    ],
    "Semiconductor": [
        "semiconductor", "chip", "processor", "gpu", "cpu", "foundry", "fab",
        "integrated circuit", "wafer", "chiplet", "asic", "fpga",
        "memory chip", "nand", "dram", "silicon", "photonics",
        "chip design", "eda", "semiconductor equipment", "lithography",
    ],
    "Cloud": [
        "cloud computing", "saas", "paas", "iaas", "cloud infrastructure", "data center",
        "cloud platform", "cloud services", "hybrid cloud", "multi-cloud",
        "serverless", "containerization", "kubernetes", "microservices",
        "edge computing", "cdn", "cloud security", "devops",
    ],
}


class ScoringService:
    """Service for computing analysis scores for companies."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def identify_platform_tags(self, company: Company) -> list[str]:
        """Identify innovation platform tags based on company description and industry."""
        tags = []
        
        # Combine description and industry for matching
        text = ""
        if company.description:
            text += company.description.lower()
        if company.industry:
            text += " " + company.industry.lower()
        if company.sector:
            text += " " + company.sector.lower()
        
        for platform, keywords in PLATFORM_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    if platform not in tags:
                        tags.append(platform)
                    break
        
        return tags
    
    def compute_technology_platform_score(self, company: Company, fundamentals: Optional[Fundamentals]) -> int:
        """
        Compute technology platform score (0-100).
        Based on: platform tags, R&D intensity, revenue growth.
        """
        score = 0
        
        # Platform tag bonus (max 40 points)
        platform_weights = {
            "AI": 10, "Robotics": 10, "Energy Storage": 10,
            "Genomics": 10, "Fintech": 8, "Quantum": 10,
            "Autonomous Vehicles": 10, "Space": 8, "Semiconductor": 10,
            "Cloud": 8,
        }
        
        tags = company.platform_tags or []
        tag_score = sum(platform_weights.get(tag, 5) for tag in tags)
        score += min(tag_score, 40)
        
        if fundamentals:
            # R&D intensity bonus (max 30 points)
            if fundamentals.rd_to_revenue:
                rd_ratio = float(fundamentals.rd_to_revenue)
                if rd_ratio > 0.20:
                    score += 30
                elif rd_ratio > 0.15:
                    score += 25
                elif rd_ratio > 0.10:
                    score += 20
                elif rd_ratio > 0.05:
                    score += 10
            
            # Revenue growth bonus (max 30 points)
            if fundamentals.revenue_growth_yoy:
                growth = float(fundamentals.revenue_growth_yoy)
                if growth > 0.30:
                    score += 30
                elif growth > 0.20:
                    score += 25
                elif growth > 0.10:
                    score += 15
                elif growth > 0.05:
                    score += 10
        
        return min(score, 100)
    
    def compute_moat_score(self, company: Company, fundamentals: Optional[Fundamentals]) -> tuple[int, str]:
        """
        Compute moat score (0-100) and trend.
        Based on: gross margin, margin trend, market position.
        """
        score = 0
        trend = "Unclear"
        
        if not fundamentals:
            return score, trend
        
        # Gross margin level (max 40 points)
        if fundamentals.gross_margin:
            gm = float(fundamentals.gross_margin)
            if gm > 0.70:
                score += 40
            elif gm > 0.60:
                score += 35
            elif gm > 0.50:
                score += 30
            elif gm > 0.40:
                score += 20
            elif gm > 0.30:
                score += 10
        
        # Operating margin (max 30 points)
        if fundamentals.operating_margin:
            om = float(fundamentals.operating_margin)
            if om > 0.30:
                score += 30
            elif om > 0.20:
                score += 25
            elif om > 0.15:
                score += 20
            elif om > 0.10:
                score += 15
            elif om > 0.05:
                score += 10
        
        # Market cap as proxy for scale (max 30 points)
        if company.market_cap:
            mc = float(company.market_cap)
            if mc > 100_000_000_000:  # >$100B
                score += 30
            elif mc > 50_000_000_000:  # >$50B
                score += 25
            elif mc > 10_000_000_000:  # >$10B
                score += 20
            elif mc > 5_000_000_000:  # >$5B
                score += 15
            elif mc > 1_000_000_000:  # >$1B
                score += 10
        
        # Determine trend based on margin levels
        if fundamentals.gross_margin and fundamentals.operating_margin:
            gm = float(fundamentals.gross_margin)
            om = float(fundamentals.operating_margin)
            if gm > 0.50 and om > 0.15:
                trend = "Increasing"
            elif gm > 0.40 and om > 0.10:
                trend = "Stable"
            else:
                trend = "Decreasing"
        
        return min(score, 100), trend
    
    def compute_unit_economics_score(self, fundamentals: Optional[Fundamentals]) -> tuple[int, str]:
        """
        Compute unit economics score (0-100) and label.
        Based on: revenue growth, margin trends, FCF margin.
        """
        score = 0
        label = "Flat"
        
        if not fundamentals:
            return score, label
        
        # Revenue growth (max 35 points)
        if fundamentals.revenue_growth_yoy:
            growth = float(fundamentals.revenue_growth_yoy)
            if growth > 0.30:
                score += 35
            elif growth > 0.20:
                score += 30
            elif growth > 0.15:
                score += 25
            elif growth > 0.10:
                score += 20
            elif growth > 0.05:
                score += 10
            elif growth < 0:
                score -= 10
        
        # Gross margin (max 25 points)
        if fundamentals.gross_margin:
            gm = float(fundamentals.gross_margin)
            if gm > 0.60:
                score += 25
            elif gm > 0.50:
                score += 20
            elif gm > 0.40:
                score += 15
            elif gm > 0.30:
                score += 10
        
        # Operating margin (max 20 points)
        if fundamentals.operating_margin:
            om = float(fundamentals.operating_margin)
            if om > 0.25:
                score += 20
            elif om > 0.15:
                score += 15
            elif om > 0.10:
                score += 10
            elif om > 0:
                score += 5
        
        # FCF margin (max 20 points)
        if fundamentals.fcf_margin:
            fcf = float(fundamentals.fcf_margin)
            if fcf > 0.20:
                score += 20
            elif fcf > 0.15:
                score += 15
            elif fcf > 0.10:
                score += 10
            elif fcf > 0:
                score += 5
        
        score = max(0, min(score, 100))
        
        # Determine label
        if score > 75:
            label = "Strong"
        elif score > 50:
            label = "Improving"
        elif score > 25:
            label = "Flat"
        else:
            label = "Deteriorating"
        
        return score, label
    
    def compute_leverage_risk_score(self, fundamentals: Optional[Fundamentals]) -> tuple[int, str]:
        """
        Compute leverage risk score (0-100, higher = safer) and label.
        Based on: debt/equity, interest coverage, cash position.
        """
        score = 100  # Start at max (safest)
        label = "Fuel"
        
        if not fundamentals:
            return 50, "Neutral"  # Unknown = neutral
        
        # Debt to equity penalty
        if fundamentals.debt_to_equity:
            de = float(fundamentals.debt_to_equity)
            if de > 3:
                score -= 40
            elif de > 2:
                score -= 30
            elif de > 1:
                score -= 20
            elif de > 0.5:
                score -= 10
        
        # Interest coverage bonus/penalty
        if fundamentals.interest_coverage:
            ic = float(fundamentals.interest_coverage)
            if ic < 1:
                score -= 30
            elif ic < 2:
                score -= 20
            elif ic < 5:
                score -= 10
            elif ic > 10:
                score += 10
        
        # Net debt position
        if fundamentals.total_debt and fundamentals.cash_and_equivalents:
            net_debt = float(fundamentals.total_debt) - float(fundamentals.cash_and_equivalents)
            if net_debt < 0:  # Net cash position
                score += 20
        
        score = max(0, min(score, 100))
        
        # Determine label
        if score > 70:
            label = "Fuel"
        elif score > 40:
            label = "Neutral"
        else:
            label = "Dangerous"
        
        return score, label
    
    def compute_all_scores(self, company: Company) -> AnalysisScore:
        """Compute all scores for a company and return AnalysisScore object."""
        # Get latest fundamentals
        fundamentals = (
            self.db.query(Fundamentals)
            .filter(Fundamentals.ticker == company.ticker)
            .order_by(Fundamentals.period_date.desc())
            .first()
        )
        
        # Compute individual scores
        tech_score = self.compute_technology_platform_score(company, fundamentals)
        moat_score, moat_trend = self.compute_moat_score(company, fundamentals)
        unit_econ_score, unit_econ_label = self.compute_unit_economics_score(fundamentals)
        leverage_score, leverage_label = self.compute_leverage_risk_score(fundamentals)
        
        # Overall score (weighted average)
        overall_score = int(
            tech_score * 0.20 +
            moat_score * 0.25 +
            unit_econ_score * 0.25 +
            leverage_score * 0.30
        )
        
        # Create or update AnalysisScore
        analysis = self.db.query(AnalysisScore).filter(AnalysisScore.ticker == company.ticker).first()
        if not analysis:
            analysis = AnalysisScore(ticker=company.ticker)
            self.db.add(analysis)
        
        analysis.technology_platform_score = tech_score
        analysis.moat_score = moat_score
        analysis.unit_economics_score = unit_econ_score
        analysis.leverage_risk_score = leverage_score
        analysis.overall_score = overall_score
        
        analysis.unit_economics_label = unit_econ_label
        analysis.leverage_label = leverage_label
        analysis.moat_trend = moat_trend
        
        return analysis
