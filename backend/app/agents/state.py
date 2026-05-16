"""
Agent State Schema - The Brain of the Multi-Agent System

This is the SINGLE source of truth that flows through all agents.
Every agent reads from this state and writes back to it.

Key Concepts:
1. TypedDict: Type-safe dictionary (better than plain dict)
2. Annotated: LangGraph uses this to understand how to merge state updates
3. Operator.add: When an agent updates a list, it APPENDS (doesn't replace)

Example Flow:
    Initial: {"ticker": "AAPL", "news_articles": []}
    After News Agent: {"ticker": "AAPL", "news_articles": [article1, article2]}
    After Fundamentals: {"ticker": "AAPL", "news_articles": [...], "fundamentals": {...}}
"""

from typing import TypedDict, Annotated, Optional
from operator import add
from datetime import datetime


class AgentState(TypedDict):
    """
    The shared state object passed between all agents in the graph.
    
    How LangGraph handles updates:
    - Fields with `Annotated[list, add]`: New items are APPENDED
    - Regular fields: New values REPLACE old values
    - None values: Skipped (won't overwrite existing data)
    
    State Evolution Example:
    
    1. Orchestrator:
       {"ticker": "AAPL", "company_name": "Apple Inc.", "messages": ["Starting research..."]}
    
    2. News Agent:
       {"ticker": "AAPL", "news_articles": [...], "messages": [..., "Found 5 articles"]}
    
    3. Risk Agent (sees everything):
       {"ticker": "AAPL", "news_articles": [...], "risks": [...], "messages": [...]}
    """
    
    # ==================== INPUT ====================
    ticker: str  # User input, never changes
    
    # ==================== ORCHESTRATOR OUTPUT ====================
    company_name: Optional[str]  # Resolved company name
    research_plan: Optional[str]  # What agents should focus on
    
    # ==================== AGENT OUTPUTS ====================
    # Each agent populates its own field
    
    news_articles: Annotated[list[dict], add]  # News Agent output
    # Why 'add'? If News Agent runs twice, articles accumulate
    
    fundamentals: Optional[dict]  # Fundamentals Agent output
    # Why not 'add'? We want latest data, not accumulation
    
    sentiment_score: Optional[float]  # Sentiment Agent output
    sentiment_reasoning: Optional[str]
    
    risk_flags: Annotated[list[dict], add]  # Risk Agent output
    # Why 'add'? Multiple risk categories should accumulate
    
    final_report: Optional[dict]  # Synthesis Agent output
    
    # ==================== METADATA ====================
    messages: Annotated[list[str], add]  # Agent reasoning logs
    # Example: ["Orchestrator: Breaking down research", "News Agent: Found 3 articles"]
    
    agents_completed: Annotated[list[str], add]  # Track execution order
    # Example: ["orchestrator", "news", "fundamentals", "sentiment", "risk", "synthesis"]
    
    errors: Annotated[list[str], add]  # Track any non-fatal errors
    # Example: ["Fundamentals Agent: yfinance timeout for sector data"]
    
    timestamp: datetime  # When analysis started
    
    # ==================== CONTROL FLOW ====================
    next_agent: Optional[str]  # Which agent should run next?
    # The graph uses this for conditional routing
    
    should_continue: bool  # Should the graph continue or stop?
    # Set to False when ready to return results


def create_initial_state(ticker: str) -> AgentState:
    """
    Create the initial state when user submits a ticker.
    
    This is the starting point before any agent runs.
    """
    return {
        "ticker": ticker,
        "company_name": None,
        "research_plan": None,
        "news_articles": [],
        "fundamentals": None,
        "sentiment_score": None,
        "sentiment_reasoning": None,
        "risk_flags": [],
        "final_report": None,
        "messages": [],  # Start with empty messages - agents will add their own
        "agents_completed": [],
        "errors": [],
        "timestamp": datetime.now(),
        "next_agent": "orchestrator",  # Always start with orchestrator
        "should_continue": True,
    }
