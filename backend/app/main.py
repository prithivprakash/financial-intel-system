"""
FastAPI Application - The API Gateway

This exposes the multi-agent system as a REST API.

Endpoints:
- POST /analyze - Analyze a company ticker
- GET /health - Health check

Interview Talking Points:
- "FastAPI gives us automatic API documentation (Swagger UI)"
- "We use Pydantic for request validation - invalid tickers fail fast"
- "The API is async-ready for future scaling"
- "CORS is enabled for frontend integration"
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.models import AnalysisRequest, AnalysisResponse, ErrorResponse
from app.graph.workflow import run_analysis
from app.config import settings, validate_settings
from app.utils.cache import get_cached_analysis, cache_analysis, cache
from datetime import datetime
import time
import logging

# ==================== LOGGING SETUP ====================

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ==================== FASTAPI APP ====================

app = FastAPI(
    title="Multi-Agent Financial Intelligence System",
    description="LangGraph-powered multi-agent system for stock analysis",
    version="1.0.0",
    docs_url="/docs",  # Swagger UI at http://localhost:8000/docs
    redoc_url="/redoc",  # ReDoc at http://localhost:8000/redoc
)


# ==================== CORS MIDDLEWARE ====================

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== STARTUP EVENT ====================

@app.on_event("startup")
async def startup_event():
    """
    Run when the server starts.
    
    Validates API keys and logs configuration.
    """
    logger.info("=" * 50)
    logger.info("Starting Financial Intelligence System")
    logger.info("=" * 50)
    
    # Validate API keys
    api_status = validate_settings()
    
    logger.info("API Configuration:")
    logger.info(f"  Groq LLM: {'✓' if api_status['groq'] else '✗'}")
    logger.info(f"  Tavily Search: {'✓' if api_status['tavily'] else '✗'}")
    logger.info(f"  LangSmith Tracing: {'✓' if api_status['langsmith'] else '✗'}")
    
    if not api_status['groq'] or not api_status['tavily']:
        logger.error("CRITICAL: Required API keys not configured!")
        logger.error("Please set GROQ_API_KEY and TAVILY_API_KEY in .env")
    
    logger.info(f"Model: {settings.model_name}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Cache: In-memory with 10-minute TTL")
    logger.info("=" * 50)
    
    # Start background cache cleanup task
    import asyncio
    asyncio.create_task(cleanup_cache_periodically())


async def cleanup_cache_periodically():
    """
    Background task to clean up expired cache entries.
    
    Runs every 5 minutes to prevent memory bloat.
    """
    import asyncio
    
    while True:
        await asyncio.sleep(300)  # 5 minutes
        cleaned = cache.cleanup_expired()
        if cleaned > 0:
            logger.info(f"Cache cleanup: removed {cleaned} expired entries")
        stats = cache.stats()
        logger.debug(f"Cache stats: {stats}")


# ==================== ENDPOINTS ====================

@app.get("/")
async def root():
    """
    Root endpoint - API info.
    """
    return {
        "name": "Financial Intelligence API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns API status and configuration.
    """
    api_status = validate_settings()
    
    # Get cache stats
    cache_stats = cache.stats()
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "api_keys": api_status,
        "model": settings.model_name,
        "cache": cache_stats,
    }


@app.post("/cache/clear")
async def clear_cache():
    """
    Clear the analysis cache.
    
    Useful for testing or forcing fresh analysis.
    """
    cache.clear()
    logger.info("Cache cleared manually")
    return {"message": "Cache cleared successfully"}


@app.delete("/cache/{ticker}")
async def invalidate_ticker_cache(ticker: str):
    """
    Invalidate cache for a specific ticker.
    
    Forces next analysis to be fresh.
    """
    from app.utils.cache import invalidate_analysis
    invalidate_analysis(ticker.upper())
    logger.info(f"Invalidated cache for {ticker}")
    return {"message": f"Cache invalidated for {ticker}"}


@app.post("/analyze", response_model=AnalysisResponse, responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def analyze_company(request: AnalysisRequest):
    """
    Analyze a company and generate investment intelligence brief.
    
    This endpoint triggers the entire multi-agent workflow:
    1. Orchestrator validates ticker
    2. Parallel research (News, Fundamentals, Sentiment)
    3. Risk analysis
    4. Synthesis and recommendation
    
    Args:
        request: AnalysisRequest with ticker symbol
    
    Returns:
        AnalysisResponse with complete investment brief
    
    Raises:
        HTTPException: 400 if ticker invalid, 500 if processing error
    
    Example:
        POST /analyze
        {"ticker": "AAPL"}
        
        Response:
        {
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "news": [...],
            "fundamentals": {...},
            "sentiment": {...},
            "risks": [...],
            "verdict": {...}
        }
    """
    
    logger.info(f"Received analysis request for ticker: {request.ticker}")
    
    # ==================== CHECK CACHE FIRST ====================
    cached_result = get_cached_analysis(request.ticker)
    if cached_result:
        logger.info(f"Cache HIT for {request.ticker} - returning cached result")
        # Add cache metadata
        cached_result["from_cache"] = True
        cached_result["cache_age_seconds"] = (
            datetime.now() - datetime.fromisoformat(cached_result["analysis_timestamp"])
        ).total_seconds()
        return cached_result
    
    logger.info(f"Cache MISS for {request.ticker} - running full analysis")
    
    start_time = time.time()
    
    try:
        # ==================== RUN THE WORKFLOW ====================
        result = run_analysis(request.ticker)
        
        # ==================== CHECK FOR ERRORS ====================
        
        # Invalid ticker
        if not result.get("company_name"):
            logger.warning(f"Invalid ticker: {request.ticker}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid ticker symbol: {request.ticker}"
            )
        
        # Agent errors
        errors = result.get("errors", [])
        if errors:
            logger.warning(f"Agent errors occurred: {errors}")
        
        # ==================== BUILD RESPONSE ====================
        
        processing_time = time.time() - start_time
        
        # Extract data from state
        fundamentals = result.get("fundamentals", {})
        news_articles = result.get("news_articles", [])
        sentiment_score = result.get("sentiment_score", 0.0)
        sentiment_reasoning = result.get("sentiment_reasoning", "")
        risk_flags = result.get("risk_flags", [])
        final_report = result.get("final_report", {})
        
        # Build response matching Pydantic model
        response = AnalysisResponse(
            ticker=request.ticker,
            company_name=result["company_name"],
            analysis_timestamp=result["timestamp"],
            
            # News
            news=[
                {
                    "title": article["title"],
                    "url": article["url"],
                    "published_date": article.get("published_date"),
                    "sentiment": article["sentiment"],
                    "summary": article["summary"],
                }
                for article in news_articles
            ],
            
            # Fundamentals
            fundamentals={
                "market_cap": fundamentals.get("market_cap"),
                "pe_ratio": fundamentals.get("pe_ratio"),
                "revenue_ttm": fundamentals.get("revenue_ttm"),
                "profit_margin": fundamentals.get("profit_margin"),
                "debt_to_equity": fundamentals.get("debt_to_equity"),
                "current_price": fundamentals.get("current_price"),
                "fifty_two_week_high": fundamentals.get("fifty_two_week_high"),
                "fifty_two_week_low": fundamentals.get("fifty_two_week_low"),
            },
            
            # Sentiment
            sentiment={
                "overall_score": sentiment_score or 0.0,
                "confidence": final_report.get("confidence", 0.5),
                "reasoning": sentiment_reasoning or "No sentiment analysis available",
            },
            
            # Risks
            risks=[
                {
                    "category": risk["category"],
                    "severity": risk["severity"],
                    "description": risk["description"],
                }
                for risk in risk_flags
            ],
            
            # Verdict
            verdict={
                "recommendation": final_report.get("recommendation", "hold"),
                "confidence": final_report.get("confidence", 0.5),
                "key_points": final_report.get("key_points", []),
                "price_target_range": final_report.get("price_target_range"),
            },
            
            # Metadata
            processing_time_seconds=round(processing_time, 2),
            agents_executed=result.get("agents_completed", []),
        )
        
        logger.info(f"Analysis completed for {request.ticker} in {processing_time:.2f}s")
        logger.info(f"Recommendation: {response.verdict.recommendation}")
        
        # ==================== CACHE THE RESULT ====================
        # Convert response to dict for caching
        response_dict = response.model_dump()
        cache_analysis(request.ticker, response_dict, ttl_minutes=10)
        logger.info(f"Cached analysis for {request.ticker} (TTL: 10 minutes)")
        
        return response
    
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    
    except Exception as e:
        logger.error(f"Unexpected error analyzing {request.ticker}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal error processing {request.ticker}: {str(e)}"
        )


# ==================== RUN SERVER ====================

if __name__ == "__main__":
    """
    Run the server directly (for development).
    
    Production: Use uvicorn from command line
    
    uvicorn app.main:app --reload --port 8000
    """
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Auto-reload on code changes
        log_level="info",
    )
