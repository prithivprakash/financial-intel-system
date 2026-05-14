"""
LangGraph Workflow - The Agent Orchestration Engine

This is the CORE of the multi-agent system.

What is LangGraph?
- A framework for building stateful, multi-agent systems
- Represents agent workflows as directed graphs
- Handles state passing, routing, and execution

Key Concepts:
1. StateGraph: The graph container
2. Nodes: Individual agent functions
3. Edges: Connections between agents
4. Conditional Edges: "If-then" routing logic

Interview Talking Points:
- "LangGraph gives us fine-grained control over agent execution order"
- "We use conditional routing to handle failures gracefully"
- "The graph is compiled once and can process thousands of requests"
- "State updates are automatically merged, preventing data loss"
"""
#type : ignore

from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.orchestrator import orchestrator_agent
from app.agents.news_agent import news_agent
from app.agents.fundamentals_agent import fundamentals_agent
from app.agents.sentiment_agent import sentiment_agent
from app.agents.risk_agent import risk_agent
from app.agents.synthesis_agent import synthesis_agent
from typing import Literal


# ==================== ROUTING LOGIC ====================

def should_continue(state: AgentState) -> Literal["continue", "end"]:
    """
    Determines if the workflow should continue or stop.
    
    Called after each agent to check if we should proceed.
    
    Stop conditions:
    - should_continue flag is False
    - Critical error occurred
    - Orchestrator determined ticker is invalid
    """
    if not state.get("should_continue", True):
        return "end"
    
    # Check for critical errors
    errors = state.get("errors", [])
    if any("Invalid ticker" in error for error in errors):
        return "end"
    
    return "continue"


def route_after_orchestrator(state: AgentState) -> Literal["parallel_research", "end"]:
    """
    Route after Orchestrator runs.
    
    If ticker is invalid -> end
    Otherwise -> parallel research phase
    """
    if not state.get("company_name"):
        return "end"
    
    return "parallel_research"


# ==================== PARALLEL EXECUTION HELPER ====================

def parallel_research_node(state: AgentState) -> AgentState:
    """
    Execute News, Fundamentals, and Sentiment agents in parallel.
    
    Why parallel?
    - These agents are independent (no dependencies)
    - Parallelization reduces total execution time
    - Tavily + yfinance can run simultaneously
    
    How it works:
    - All three agents run concurrently
    - State updates are merged automatically by LangGraph
    - If one fails, others still complete
    
    Sequential: Orchestrator -> News (2s) -> Fundamentals (1s) -> Sentiment (3s) = 6s
    Parallel: Orchestrator -> [News | Fundamentals | Sentiment] (max 3s) = 3s
    """
    import concurrent.futures
    
    # Check if already executed to prevent duplicate execution
    agents_completed = state.get("agents_completed", [])
    if "parallel_research_done" in agents_completed:
        # Already ran, just return current state
        return {}
    
    updates = {}
    
    # Run agents in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        # Submit all three agents
        future_news = executor.submit(news_agent, state)
        future_fundamentals = executor.submit(fundamentals_agent, state)
        future_sentiment = executor.submit(sentiment_agent, state)
        
        # Wait for all to complete
        news_result = future_news.result()
        fundamentals_result = future_fundamentals.result()
        sentiment_result = future_sentiment.result()
    
    # Merge all updates
    # LangGraph will handle the merging based on Annotated types
    updates["news_articles"] = news_result.get("news_articles", [])
    updates["fundamentals"] = fundamentals_result.get("fundamentals", {})
    updates["sentiment_score"] = sentiment_result.get("sentiment_score")
    updates["sentiment_reasoning"] = sentiment_result.get("sentiment_reasoning")
    
    # Combine messages
    all_messages = (
        news_result.get("messages", []) +
        fundamentals_result.get("messages", []) +
        sentiment_result.get("messages", [])
    )
    updates["messages"] = all_messages
    
    # Combine errors
    all_errors = (
        news_result.get("errors", []) +
        fundamentals_result.get("errors", []) +
        sentiment_result.get("errors", [])
    )
    if all_errors:
        updates["errors"] = all_errors
    
    # Mark as completed
    updates["agents_completed"] = ["news", "fundamentals", "sentiment", "parallel_research_done"]
    
    return updates


# ==================== BUILD THE GRAPH ====================

def create_workflow() -> StateGraph:
    """
    Build the LangGraph workflow.
    
    Graph Structure:
    
        START
          ↓
      Orchestrator
          ↓
       [Valid?]
       ↙     ↘
     END    Parallel Research
              (News | Fundamentals | Sentiment)
              ↓
            Risk Agent
              ↓
          Synthesis Agent
              ↓
            END
    
    Why this structure?
    1. Orchestrator validates before expensive operations
    2. Parallel phase maximizes speed
    3. Risk Agent sees all data (sequential)
    4. Synthesis produces final output
    """
    
    # Initialize the graph with our state schema
    workflow = StateGraph(AgentState)
    
    # ==================== ADD NODES ====================
    # Each node is an agent function
    
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("parallel_research", parallel_research_node)
    workflow.add_node("risk", risk_agent)
    workflow.add_node("synthesis", synthesis_agent)
    
    # ==================== ADD EDGES ====================
    # Edges define the execution flow
    
    # START -> Orchestrator
    workflow.set_entry_point("orchestrator")
    
    # Orchestrator -> Parallel Research (if valid) OR END (if invalid)
    workflow.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {
            "parallel_research": "parallel_research",
            "end": END,
        }
    )
    
    # Parallel Research -> Risk Agent (always)
    workflow.add_edge("parallel_research", "risk")
    
    # Risk Agent -> Synthesis Agent (always)
    workflow.add_edge("risk", "synthesis")
    
    # Synthesis -> END (always)
    workflow.add_edge("synthesis", END)
    
    return workflow


# ==================== COMPILE THE GRAPH ====================

# Compile the workflow into an executable graph
# This happens once at module load time
workflow = create_workflow()
app = workflow.compile(
    checkpointer=None,  # No checkpointing for now
    debug=False,  # Set to True for detailed execution logs
)


# ==================== EXECUTION FUNCTION ====================

def run_analysis(ticker: str) -> AgentState:
    """
    Execute the entire multi-agent workflow for a given ticker.
    
    This is the function called by the FastAPI endpoint.
    
    Args:
        ticker: Stock ticker symbol (e.g., "AAPL")
    
    Returns:
        Final state after all agents complete
    
    Usage:
        result = run_analysis("AAPL")
        final_report = result["final_report"]
    """
    from app.agents.state import create_initial_state
    
    # Create initial state
    initial_state = create_initial_state(ticker)
    
    # Run the graph with recursion limit
    # .invoke() executes the entire workflow synchronously
    final_state = app.invoke(
        initial_state,
        config={"recursion_limit": 25}  # Prevent infinite loops
    )
    
    return final_state


# ==================== VISUALIZATION ====================

def visualize_graph():
    """
    Generate a visual representation of the graph.
    
    Requires: graphviz installed
    
    Run: python -m app.graph.workflow
    """
    try:
        from IPython.display import Image, display
        
        # Get the graph visualization
        graph_image = app.get_graph().draw_mermaid_png()
        
        # Save to file
        with open("/home/claude/workflow_graph.png", "wb") as f:
            f.write(graph_image)
        
        print("Graph visualization saved to workflow_graph.png")

    except ImportError:
        print("IPython not installed. Skipping interactive display.")
        print("Install with: uv pip install ipython")
        
    except Exception as e:
        print(f"Visualization requires graphviz: {e}")
        print("\nGraph structure (text):")
        print(app.get_graph().draw_ascii())


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the complete workflow.
    
    Run: python -m app.graph.workflow
    """
    import time
    
    print("=" * 70)
    print("TESTING COMPLETE WORKFLOW")
    print("=" * 70)
    
    # Test with a real ticker
    ticker = "AAPL"
    print(f"\nAnalyzing {ticker}...\n")
    
    start_time = time.time()
    result = run_analysis(ticker)
    end_time = time.time()
    
    print("\n" + "=" * 70)
    print("WORKFLOW EXECUTION COMPLETE")
    print("=" * 70)
    
    print(f"\nExecution Time: {end_time - start_time:.2f} seconds")
    print(f"Company: {result.get('company_name')}")
    print(f"Agents Executed: {result.get('agents_completed')}")
    
    # Print final report
    report = result.get("final_report", {})
    if report:
        print("\n" + "-" * 70)
        print("FINAL INVESTMENT BRIEF")
        print("-" * 70)
        print(f"Recommendation: {report.get('recommendation', 'N/A').upper()}")
        print(f"Confidence: {report.get('confidence', 0):.0%}")
        print("\nKey Points:")
        for point in report.get('key_points', []):
            print(f"  • {point}")
        if report.get('price_target_range'):
            print(f"\nPrice Target: {report['price_target_range']}")
    
    # Print execution log
    print("\n" + "-" * 70)
    print("EXECUTION LOG")
    print("-" * 70)
    for msg in result.get('messages', []):
        print(f"  {msg}")
    
    # Print errors if any
    if result.get('errors'):
        print("\n" + "-" * 70)
        print("ERRORS")
        print("-" * 70)
        for error in result['errors']:
            print(f"  ⚠ {error}")
    
    print("\n" + "=" * 70)
    
    # Optional: Visualize the graph
    # visualize_graph()