"""
Pydantic models for API contracts.

Why separate models from agent state?
- API models: What external clients see (clean, documented)
- Agent state: Internal data structure (can be messy, evolving)
- This separation allows internal changes without breaking API
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal
from datetime import datetime


# ==================== REQUEST MODELS ====================

class AnalysisRequest(BaseModel):
    """
    User's research request.
    
    Example:
        {"ticker": "AAPL"}
        {"ticker": "TSLA"}
    """
    ticker: str = Field(
        ...,  # Required field
        description="Stock ticker symbol (e.g., AAPL, TSLA, MSFT)",
        min_length=1,
        max_length=10
    )
    
    @field_validator("ticker")
    @classmethod
    def uppercase_ticker(cls, v: str) -> str:
        """Normalize ticker to uppercase."""
        return v.strip().upper()


# ==================== RESPONSE MODELS ====================

class NewsArticle(BaseModel):
    """Individual news article from Tavily."""
    title: str
    url: str
    published_date: Optional[str] = None
    sentiment: Literal["positive", "negative", "neutral"] = "neutral"
    summary: str


class Fundamentals(BaseModel):
    """Key financial metrics from yfinance."""
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    revenue_ttm: Optional[float] = None  # Trailing twelve months
    profit_margin: Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_price: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None


class SentimentAnalysis(BaseModel):
    """Market sentiment assessment."""
    overall_score: float = Field(
        ...,
        ge=-1.0,  # Greater than or equal to -1
        le=1.0,   # Less than or equal to 1
        description="Sentiment score: -1 (very bearish) to +1 (very bullish)"
    )
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: str


class RiskFlag(BaseModel):
    """Individual risk identified by Risk Agent."""
    category: Literal["financial", "regulatory", "market", "operational", "other"]
    severity: Literal["low", "medium", "high", "critical"]
    description: str


class FinalVerdict(BaseModel):
    """Investment recommendation."""
    recommendation: Literal["strong_buy", "buy", "hold", "sell", "strong_sell"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    key_points: list[str] = Field(
        ...,
        description="3-5 bullet points supporting the recommendation"
    )
    price_target_range: Optional[str] = None  # e.g., "$150-$170"


class AnalysisResponse(BaseModel):
    """
    Complete financial intelligence report.
    
    This is what the API returns to the frontend.
    """
    ticker: str
    company_name: str
    analysis_timestamp: datetime
    
    # Agent outputs
    news: list[NewsArticle]
    fundamentals: Fundamentals
    sentiment: SentimentAnalysis
    risks: list[RiskFlag]
    verdict: FinalVerdict
    
    # Metadata
    processing_time_seconds: float
    agents_executed: list[str]  # For transparency
    
    # Cache metadata (optional)
    from_cache: bool = False
    cache_age_seconds: Optional[float] = None


class ErrorResponse(BaseModel):
    """Error response when analysis fails."""
    error: str
    detail: Optional[str] = None
    ticker: Optional[str] = None
