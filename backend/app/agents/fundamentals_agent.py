"""
Fundamentals Agent - Financial Data Collector

Role: Extracts key financial metrics using yfinance.

What is yfinance?
- Python wrapper for Yahoo Finance API
- Free, no API key required
- Provides: prices, financial statements, ratios, analyst estimates
- Real-time(ish) data with ~15 min delay

Interview Talking Points:
- "We chose yfinance because it's free, reliable, and has comprehensive coverage"
- "It provides both historical and current data without rate limits"
- "The agent extracts normalized metrics that work across all companies"
"""

import yfinance as yf
from app.agents.state import AgentState
from typing import Optional


def safe_get(data: dict, *keys, default=None):
    """
    Safely extract nested dictionary values.
    
    Why? yfinance returns inconsistent data structures:
    - Some tickers have full data
    - Others missing key fields
    - Prevents KeyError crashes
    
    Example:
        safe_get(info, "marketCap") -> 3000000000 or None
    """
    for key in keys:
        if isinstance(data, dict):
            data = data.get(key)
        else:
            return default
        if data is None:
            return default
    return data


def fundamentals_agent(state: AgentState) -> AgentState:
    """
    Fundamentals Agent node function.
    
    Flow:
    1. Fetch stock info from yfinance
    2. Extract key metrics
    3. Handle missing data gracefully
    """
    
    ticker = state["ticker"]
    messages = state.get("messages", [])
    
    messages.append(f"Fundamentals Agent: Fetching data for {ticker}")
    
    try:
        # ==================== STEP 1: Fetch Data ====================
        stock = yf.Ticker(ticker)
        info = stock.info  # This is a dict with 100+ fields
        
        # ==================== STEP 2: Extract Key Metrics ====================
        
        # Market metrics
        market_cap = safe_get(info, "marketCap")
        current_price = safe_get(info, "currentPrice") or safe_get(info, "regularMarketPrice")
        
        # Valuation metrics
        pe_ratio = safe_get(info, "trailingPE") or safe_get(info, "forwardPE")
        
        # Financial health
        revenue_ttm = safe_get(info, "totalRevenue")
        profit_margin = safe_get(info, "profitMargins")
        debt_to_equity = safe_get(info, "debtToEquity")
        
        # Price ranges
        fifty_two_week_high = safe_get(info, "fiftyTwoWeekHigh")
        fifty_two_week_low = safe_get(info, "fiftyTwoWeekLow")
        
        # ==================== STEP 3: Build Fundamentals Dict ====================
        fundamentals = {
            "market_cap": market_cap,
            "current_price": current_price,
            "pe_ratio": pe_ratio,
            "revenue_ttm": revenue_ttm,
            "profit_margin": profit_margin,
            "debt_to_equity": debt_to_equity,
            "fifty_two_week_high": fifty_two_week_high,
            "fifty_two_week_low": fifty_two_week_low,
            
            # Additional context
            "sector": safe_get(info, "sector"),
            "industry": safe_get(info, "industry"),
            "employee_count": safe_get(info, "fullTimeEmployees"),
        }
        
        # Count how many metrics we successfully retrieved
        available_metrics = sum(1 for v in fundamentals.values() if v is not None)
        messages.append(f"Fundamentals Agent: Retrieved {available_metrics}/11 metrics")
        
        # ==================== STEP 4: Return State Update ====================
        return {
            "fundamentals": fundamentals,
            "messages": messages,
            "agents_completed": ["fundamentals"],
        }
    
    except Exception as e:
        messages.append(f"Fundamentals Agent: Error - {str(e)}")
        return {
            "fundamentals": {},  # Empty dict on error
            "messages": messages,
            "errors": [f"Fundamentals Agent error: {str(e)}"],
            "agents_completed": ["fundamentals"],
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the fundamentals agent in isolation.
    Run: python -m app.agents.fundamentals_agent
    """
    from app.agents.state import create_initial_state
    
    test_state = create_initial_state("AAPL")
    result = fundamentals_agent(test_state)
    
    print("=" * 50)
    print("FUNDAMENTALS AGENT TEST")
    print("=" * 50)
    
    fundamentals = result.get("fundamentals", {})
    
    print("\nFinancial Metrics:")
    print(f"  Market Cap: ${fundamentals.get('market_cap'):,}" if fundamentals.get('market_cap') else "  Market Cap: N/A")
    print(f"  Current Price: ${fundamentals.get('current_price'):.2f}" if fundamentals.get('current_price') else "  Current Price: N/A")
    print(f"  P/E Ratio: {fundamentals.get('pe_ratio'):.2f}" if fundamentals.get('pe_ratio') else "  P/E Ratio: N/A")
    print(f"  Revenue (TTM): ${fundamentals.get('revenue_ttm'):,}" if fundamentals.get('revenue_ttm') else "  Revenue: N/A")
    print(f"  Profit Margin: {fundamentals.get('profit_margin')*100:.1f}%" if fundamentals.get('profit_margin') else "  Profit Margin: N/A")
    print(f"  Debt/Equity: {fundamentals.get('debt_to_equity'):.2f}" if fundamentals.get('debt_to_equity') else "  Debt/Equity: N/A")
    
    print("\nAdditional Info:")
    print(f"  Sector: {fundamentals.get('sector')}")
    print(f"  Industry: {fundamentals.get('industry')}")
    print(f"  Employees: {fundamentals.get('employee_count'):,}" if fundamentals.get('employee_count') else "  Employees: N/A")
    
    print(f"\nMessages: {result.get('messages')}")
