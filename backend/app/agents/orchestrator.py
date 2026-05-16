"""
Orchestrator Agent - The Project Manager

Role: Analyzes the ticker, creates a research plan, validates input.

Why have an Orchestrator?
- Validates ticker exists (fails fast if invalid)
- Resolves company name from ticker
- Creates context-aware research plan for other agents
- Can route to different agent flows based on company type

Interview Talking Points:
- "The Orchestrator acts as a dynamic project manager"
- "It can adapt the research plan based on company characteristics"
- "For example, a startup vs. blue-chip would need different analysis depth"
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.agents.state import AgentState
import yfinance as yf


# ==================== LLM INITIALIZATION ====================

def get_llm():
    """
    Initialize Groq LLM with LLaMA 3.
    
    Why these settings?
    - temperature=0: Deterministic (same input = same output)
    - max_tokens=4096: Enough for detailed responses
    - model_timeout=30: Fail fast if API is slow
    """
    return ChatGroq(
        model=settings.model_name,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        api_key=settings.groq_api_key,
        timeout=30,
    )


# ==================== PROMPT TEMPLATE ====================

ORCHESTRATOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Orchestrator Agent in a financial intelligence system.

Your job:
1. Validate the ticker symbol is real
2. Identify the company name
3. Create a brief research plan for downstream agents

Be concise. Output JSON only.

Expected output format:
{{
    "company_name": "Apple Inc.",
    "is_valid": true,
    "research_plan": "Focus on recent product launches, supply chain risks, and competitive positioning in smartphone market.",
    "company_type": "large_cap_tech"
}}

If ticker is invalid:
{{
    "company_name": null,
    "is_valid": false,
    "research_plan": null,
    "company_type": null
}}
"""),
    ("human", "Analyze ticker: {ticker}")
])


# ==================== AGENT LOGIC ====================

def orchestrator_agent(state: AgentState) -> AgentState:
    """
    Orchestrator agent node function.
    
    This is the function signature LangGraph expects:
    - Input: Current state
    - Output: Updated state (partial update, will be merged)
    
    Flow:
    1. Validate ticker with yfinance (supports US, Indian, and global markets)
    2. Ask LLM to create research plan
    3. Update state with findings
    
    Supported Markets:
    - US: AAPL, TSLA, GOOGL (default)
    - India NSE: RELIANCE.NS, TCS.NS, INFY.NS
    - India BSE: RELIANCE.BO, TCS.BO
    """
    
    ticker = state["ticker"]
    
    # Only log if this is the first execution (prevent duplicates)
    if "orchestrator" in state.get("agents_completed", []):
        return {}  # Already ran, skip
    
    messages = []
    messages.append(f"🎯 Starting analysis for {ticker}")
    
    try:
        # ==================== STEP 1: Smart Ticker Detection ====================
        
        original_ticker = ticker
        validated_ticker = ticker
        market_hint = None  # US, NSE, or BSE
        
        # Determine market based on ticker format
        if '.NS' in ticker or '.BO' in ticker:
            # Already has Indian market suffix
            validated_ticker = ticker
            market_hint = "India (NSE)" if '.NS' in ticker else "India (BSE)"
        elif '.' not in ticker:
            # No suffix - could be US or Indian
            # Simple heuristic: Common Indian stocks vs US stocks
            # This is a lightweight check before hitting API
            indian_majors = [
                'RELIANCE', 'TCS', 'INFY', 'WIPRO', 'HDFCBANK', 'ICICIBANK',
                'TATAMOTORS', 'TATASTEEL', 'ITC', 'BHARTIARTL', 'SBIN', 'AXISBANK',
                'KOTAKBANK', 'LT', 'HINDUNILVR', 'MARUTI', 'BAJFINANCE', 'ASIANPAINT'
            ]
            
            if ticker.upper() in indian_majors:
                # Likely Indian stock - add .NS suffix
                validated_ticker = f"{ticker}.NS"
                market_hint = "India (NSE - auto-detected)"
            else:
                # Assume US market (most common)
                validated_ticker = ticker
                market_hint = "US"
        else:
            # Has some other suffix (e.g., .L for London, .T for Tokyo)
            validated_ticker = ticker
            market_hint = "International"
        
        if market_hint and market_hint.startswith("India"):
            messages.append(f"🇮🇳 {market_hint}")
        
        # ==================== STEP 2: Single API Validation ====================
        stock = yf.Ticker(validated_ticker)
        info = stock.info
        
        # Check if ticker is valid
        if not info or "symbol" not in info:
            # If our auto-detection failed, provide helpful error
            if market_hint == "India (NSE - auto-detected)":
                # Try BSE as fallback (only if NSE auto-detection failed)
                fallback_ticker = f"{original_ticker}.BO"
                stock = yf.Ticker(fallback_ticker)
                info = stock.info
                
                if info and "symbol" in info:
                    validated_ticker = fallback_ticker
                    messages.append(f"🇮🇳 India (BSE - fallback)")
                else:
                    return {
                        "company_name": None,
                        "research_plan": None,
                        "messages": messages + [f"❌ Invalid ticker: {original_ticker}"],
                        "errors": [f"Invalid ticker: {original_ticker}. For Indian stocks, use format: RELIANCE.NS (NSE) or RELIANCE.BO (BSE)"],
                        "should_continue": False,
                        "agents_completed": ["orchestrator"],
                    }
            else:
                return {
                    "company_name": None,
                    "research_plan": None,
                    "messages": messages + [f"❌ Invalid ticker: {validated_ticker}"],
                    "errors": [f"Invalid ticker: {validated_ticker}"],
                    "should_continue": False,
                    "agents_completed": ["orchestrator"],
                }
        
        company_name = info.get("longName") or info.get("shortName") or validated_ticker
        
        # ==================== STEP 2: Create Research Plan ====================
        llm = get_llm()
        chain = ORCHESTRATOR_PROMPT | llm
        
        response = chain.invoke({"ticker": ticker})
        
        # Extract text from LLM response
        plan = response.content
        
        messages.append(f"✓ Validated: {company_name}")
        
        # ==================== STEP 3: Return State Update ====================
        return {
            "ticker": validated_ticker,  # Update with validated ticker (e.g., RELIANCE.NS)
            "company_name": company_name,
            "research_plan": plan,
            "messages": messages,
            "agents_completed": ["orchestrator"],
            "next_agent": "parallel_research",  # Route to parallel agents
        }
    
    except Exception as e:
        messages.append(f"Orchestrator: Error - {str(e)}")
        return {
            "messages": messages,
            "errors": [f"Orchestrator error: {str(e)}"],
            "should_continue": False,
            "agents_completed": ["orchestrator"],
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the orchestrator agent in isolation.
    Run: python -m app.agents.orchestrator
    """
    from app.agents.state import create_initial_state
    
    # Test valid ticker
    test_state = create_initial_state("AAPL")
    result = orchestrator_agent(test_state)
    
    print("=" * 50)
    print("ORCHESTRATOR TEST - VALID TICKER")
    print("=" * 50)
    print(f"Company: {result.get('company_name')}")
    print(f"Plan: {result.get('research_plan')}")
    print(f"Messages: {result.get('messages')}")
    print(f"Next Agent: {result.get('next_agent')}")
    
    # Test invalid ticker
    test_state_invalid = create_initial_state("INVALID123")
    result_invalid = orchestrator_agent(test_state_invalid)
    
    print("\n" + "=" * 50)
    print("ORCHESTRATOR TEST - INVALID TICKER")
    print("=" * 50)
    print(f"Should Continue: {result_invalid.get('should_continue')}")
    print(f"Errors: {result_invalid.get('errors')}")
