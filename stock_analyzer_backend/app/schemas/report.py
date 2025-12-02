from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal


class ReportSummaryResponse(BaseModel):
    ticker: str
    summary: Optional[str] = None
    recommendation: Optional[str] = None
    generated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LLMReportResponse(BaseModel):
    ticker: str
    
    # Full report content
    report_json: Optional[dict[str, Any]] = None
    report_markdown: Optional[str] = None
    summary: Optional[str] = None
    
    # Metadata
    model_used: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    cost_usd: Optional[Decimal] = None
    generated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
