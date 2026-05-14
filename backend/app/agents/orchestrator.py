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
    1. Validate ticker with yfinance
    2. Ask LLM to create research plan
    3. Update state with findings
    """
    
    ticker = state["ticker"]
    messages = state.get("messages", [])
    
    messages.append(f"Orchestrator: Analyzing {ticker}")
    
    try:
        # ==================== STEP 1: Validate with yfinance ====================
        stock = yf.Ticker(ticker)
        info = stock.info
        
        # Check if ticker is valid (yfinance returns empty dict for invalid tickers)
        if not info or "symbol" not in info:
            return {
                "company_name": None,
                "research_plan": None,
                "messages": messages + [f"Orchestrator: Invalid ticker {ticker}"],
                "errors": [f"Invalid ticker: {ticker}"],
                "should_continue": False,  # Stop the graph
                "agents_completed": ["orchestrator"],
            }
        
        company_name = info.get("longName") or info.get("shortName") or ticker
        
        # ==================== STEP 2: Create Research Plan ====================
        llm = get_llm()
        chain = ORCHESTRATOR_PROMPT | llm
        
        response = chain.invoke({"ticker": ticker})
        
        # Extract text from LLM response
        plan = response.content
        
        messages.append(f"Orchestrator: Company is {company_name}")
        messages.append(f"Orchestrator: Research plan created")
        
        # ==================== STEP 3: Return State Update ====================
        return {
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
