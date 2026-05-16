"""
Risk Agent - Red Flag Identifier

Role: Identifies potential risks by analyzing ALL previous agent findings.

Why this agent sees everything?
- Risks emerge from combinations of factors
- Example: High debt + negative news + falling revenue = red flag
- Sequential execution: Risk Agent runs AFTER News/Fundamentals/Sentiment

Interview Talking Points:
- "The Risk Agent is unique because it has visibility into all prior findings"
- "It looks for correlated signals that individual agents might miss"
- "For example, debt levels alone aren't risky, but debt + revenue decline is"
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.agents.state import AgentState
import json


# ==================== PROMPT TEMPLATE ====================

RISK_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a financial risk analyst.

Analyze ALL available data to identify potential risks.

Risk Categories:
1. FINANCIAL: Debt, profitability, cash flow issues
2. MARKET: Competition, market share loss, disruption
3. REGULATORY: Legal issues, compliance, government action
4. OPERATIONAL: Supply chain, management, execution risks
5. OTHER: Any other material risks

For each risk, assess severity:
- CRITICAL: Immediate threat to business viability
- HIGH: Significant impact on operations or finances
- MEDIUM: Notable concern requiring monitoring
- LOW: Minor issue with limited impact

Output JSON array:
[
    {{
        "category": "financial",
        "severity": "high",
        "description": "Debt-to-equity ratio of 2.5x is well above industry average, limiting financial flexibility."
    }},
    ...
]

If no material risks found, return empty array: []
"""),
    ("human", """Identify risks for {company_name} ({ticker}):

FUNDAMENTALS:
{fundamentals_summary}

NEWS HEADLINES:
{news_headlines}

SENTIMENT:
Score: {sentiment_score}
{sentiment_reasoning}

Identify all material risks.""")
])


def risk_agent(state: AgentState) -> AgentState:
    """
    Risk Agent node function.
    
    Flow:
    1. Gather all previous agent outputs
    2. Synthesize into risk context
    3. Use LLM to identify correlated risks
    4. Categorize and prioritize
    """
    
    ticker = state["ticker"]
    company_name = state.get("company_name", ticker)
    
    messages = [f"⚠️  Analyzing risks for {ticker}"]
    
    try:
        # ==================== STEP 1: Gather Context ====================
        
        # Fundamentals summary
        fundamentals = state.get("fundamentals", {})
        if fundamentals:
            fundamentals_summary = f"""
            Market Cap: {fundamentals.get('market_cap', 'N/A')}
            P/E Ratio: {fundamentals.get('pe_ratio', 'N/A')}
            Debt/Equity: {fundamentals.get('debt_to_equity', 'N/A')}
            Profit Margin: {fundamentals.get('profit_margin', 'N/A')}
            Sector: {fundamentals.get('sector', 'N/A')}
            """
        else:
            fundamentals_summary = "No fundamental data available"
        
        # News headlines
        news_articles = state.get("news_articles", [])
        if news_articles:
            news_headlines = "\n".join([
                f"[{a.get('sentiment', 'N/A').upper()}] {a.get('title', 'N/A')}"
                for a in news_articles[:5]
            ])
        else:
            news_headlines = "No news articles available"
        
        # Sentiment
        sentiment_score = state.get("sentiment_score", 0.0)
        sentiment_reasoning = state.get("sentiment_reasoning", "No sentiment analysis available")
        
        # ==================== STEP 2: LLM Risk Analysis ====================
        llm = ChatGroq(
            model=settings.model_name,
            temperature=0.2,  # Low temp for conservative risk assessment
            api_key=settings.groq_api_key,
        )
        
        chain = RISK_ANALYSIS_PROMPT | llm
        
        response = chain.invoke({
            "ticker": ticker,
            "company_name": company_name,
            "fundamentals_summary": fundamentals_summary,
            "news_headlines": news_headlines,
            "sentiment_score": sentiment_score,
            "sentiment_reasoning": sentiment_reasoning,
        })
        
        # Parse JSON with better error handling
        content = response.content.strip()
        
        # Remove markdown code blocks
        if "```" in content:
            # Extract content between ```json and ```
            parts = content.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    content = part[4:].strip()
                    break
                elif part and not part.startswith("json") and part[0] in "[{":
                    content = part.strip()
                    break
        
        # Try to find JSON in the response
        if not content or content[0] not in "[{":
            # LLM didn't return JSON, extract it
            import re
            json_match = re.search(r'(\[.*\]|\{.*\})', content, re.DOTALL)
            if json_match:
                content = json_match.group(1)
            else:
                # No JSON found, return empty list
                messages.append("Risk Agent: No JSON in LLM response, returning empty risks")
                risks = []
                content = None
        
        if content:
            risks = json.loads(content)
        
        # Validate structure
        if not isinstance(risks, list):
            risks = []
        
        if risks:
            severity_counts = {}
            for risk in risks:
                sev = risk.get("severity", "unknown")
                severity_counts[sev] = severity_counts.get(sev, 0) + 1
            severity_str = " ".join([f"{count}{sev[0].upper()}" for sev, count in severity_counts.items()])
            messages.append(f"✓ Identified {len(risks)} risk(s): {severity_str}")
        else:
            messages.append(f"✓ No material risks identified")
        
        # ==================== STEP 3: Return State Update ====================
        return {
            "risk_flags": risks,  # Will be appended
            "messages": messages,
            "agents_completed": ["risk"],
        }
    
    except Exception as e:
        messages.append(f"Risk Agent: Error - {str(e)}")
        return {
            "messages": messages,
            "errors": [f"Risk Agent error: {str(e)}"],
            "agents_completed": ["risk"],
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the risk agent.
    Run: python -m app.agents.risk_agent
    """
    from app.agents.state import create_initial_state
    
    test_state = create_initial_state("AAPL")
    test_state["company_name"] = "Apple Inc."
    test_state["fundamentals"] = {
        "market_cap": 3000000000000,
        "pe_ratio": 28.5,
        "debt_to_equity": 1.8,
        "profit_margin": 0.25,
        "sector": "Technology",
    }
    test_state["news_articles"] = [
        {"title": "Apple faces EU antitrust probe", "sentiment": "negative"},
        {"title": "iPhone sales decline in China", "sentiment": "negative"},
    ]
    test_state["sentiment_score"] = -0.3
    test_state["sentiment_reasoning"] = "Negative news flow offset by strong financials"
    
    result = risk_agent(test_state)
    
    print("=" * 50)
    print("RISK AGENT TEST")
    print("=" * 50)
    
    risks = result.get("risk_flags", [])
    print(f"\nIdentified {len(risks)} risk(s):\n")
    
    for i, risk in enumerate(risks, 1):
        print(f"{i}. [{risk.get('severity', 'N/A').upper()}] {risk.get('category', 'N/A')}")
        print(f"   {risk.get('description', 'N/A')}\n")
    
    print(f"Messages: {result.get('messages')}")
