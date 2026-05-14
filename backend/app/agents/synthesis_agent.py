"""
Synthesis Agent - The Report Writer

Role: Combines all agent findings into a structured investment brief.

Why a dedicated Synthesis Agent?
- Ensures consistent report format
- Can prioritize what matters most
- Provides executive summary for quick scanning
- Makes final bull/bear recommendation

Interview Talking Points:
- "The Synthesis Agent is the final step that creates investor-ready output"
- "It doesn't do new research - it's a pure synthesis role"
- "The recommendation logic is transparent and based on scoring thresholds"
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.agents.state import AgentState
import json


# ==================== PROMPT TEMPLATE ====================

SYNTHESIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an investment analyst synthesizing research into a final recommendation.

Given all research findings, create a structured investment brief.

Output JSON:
{{
    "recommendation": "buy",  // Options: strong_buy, buy, hold, sell, strong_sell
    "confidence": 0.75,       // 0.0 to 1.0
    "key_points": [
        "Strong revenue growth of 15% YoY",
        "Market-leading position in smartphone segment",
        "Concerns around China market slowdown"
    ],  // 3-5 bullet points
    "price_target_range": "$175-$190"  // Optional, based on current price and outlook
}}

Recommendation Logic:
- strong_buy: Overwhelming positive signals, minimal risks
- buy: More positives than negatives, manageable risks
- hold: Balanced or unclear outlook
- sell: More negatives than positives
- strong_sell: Severe risks or fundamentally broken

Consider:
1. Sentiment score (weighted 25%)
2. Fundamental health (weighted 35%)
3. Risk severity (weighted 30%)
4. News momentum (weighted 10%)
"""),
    ("human", """Create investment brief for {company_name} ({ticker}):

FUNDAMENTALS:
{fundamentals_summary}

NEWS SUMMARY:
{news_summary}

SENTIMENT:
Score: {sentiment_score}/1.0
{sentiment_reasoning}

RISKS:
{risks_summary}

Current Price: ${current_price}

Provide final recommendation.""")
])


def calculate_recommendation(
    sentiment_score: float,
    fundamentals: dict,
    risks: list,
    news_articles: list
) -> tuple[str, float]:
    """
    Quantitative scoring to determine recommendation.
    
    This provides a baseline before LLM refinement.
    
    Scoring:
    - Sentiment: -1 to +1 (normalized)
    - Fundamentals: 0 to 1 (based on health metrics)
    - Risk: 0 to -1 (penalty based on severity)
    - News: -0.5 to +0.5 (sentiment balance)
    
    Returns:
        (recommendation, confidence_score)
    """
    
    # Sentiment contribution (25%)
    sentiment_contribution = sentiment_score * 0.25
    
    # Fundamentals contribution (35%)
    fundamental_score = 0.0
    if fundamentals:
        # Positive signals
        if fundamentals.get("profit_margin", 0) > 0.15:
            fundamental_score += 0.3
        if fundamentals.get("pe_ratio", 0) < 25:
            fundamental_score += 0.2
        if fundamentals.get("debt_to_equity", 100) < 1.0:
            fundamental_score += 0.3
        
        # Normalize to 0-1, then scale by weight
        fundamental_contribution = min(fundamental_score, 1.0) * 0.35
    else:
        fundamental_contribution = 0.0
    
    # Risk penalty (30%)
    risk_penalty = 0.0
    for risk in risks:
        severity = risk.get("severity", "low")
        if severity == "critical":
            risk_penalty += 0.15
        elif severity == "high":
            risk_penalty += 0.10
        elif severity == "medium":
            risk_penalty += 0.05
        elif severity == "low":
            risk_penalty += 0.02
    risk_contribution = -min(risk_penalty, 0.3)  # Cap at -0.3
    
    # News momentum (10%)
    if news_articles:
        positive = sum(1 for a in news_articles if a.get("sentiment") == "positive")
        negative = sum(1 for a in news_articles if a.get("sentiment") == "negative")
        total = len(news_articles)
        news_balance = (positive - negative) / total if total > 0 else 0
        news_contribution = news_balance * 0.10
    else:
        news_contribution = 0.0
    
    # Total score
    total_score = (
        sentiment_contribution +
        fundamental_contribution +
        risk_contribution +
        news_contribution
    )
    
    # Map to recommendation
    if total_score >= 0.6:
        recommendation = "strong_buy"
    elif total_score >= 0.3:
        recommendation = "buy"
    elif total_score >= -0.2:
        recommendation = "hold"
    elif total_score >= -0.5:
        recommendation = "sell"
    else:
        recommendation = "strong_sell"
    
    # Confidence based on data availability
    data_points = sum([
        1 if sentiment_score != 0 else 0,
        1 if fundamentals else 0,
        1 if risks else 0,
        1 if news_articles else 0,
    ])
    confidence = min(data_points / 4.0 * 0.8 + 0.2, 1.0)  # 0.2 to 1.0 range
    
    return recommendation, confidence


def synthesis_agent(state: AgentState) -> AgentState:
    """
    Synthesis Agent node function.
    
    Flow:
    1. Gather all agent outputs
    2. Calculate quantitative recommendation
    3. Use LLM to refine and explain
    4. Return final report
    """
    
    ticker = state["ticker"]
    company_name = state.get("company_name", ticker)
    messages = state.get("messages", [])
    
    messages.append(f"Synthesis Agent: Creating final report for {ticker}")
    
    try:
        # ==================== STEP 1: Gather All Data ====================
        
        fundamentals = state.get("fundamentals", {})
        news_articles = state.get("news_articles", [])
        sentiment_score = state.get("sentiment_score", 0.0)
        sentiment_reasoning = state.get("sentiment_reasoning", "")
        risks = state.get("risk_flags", [])
        
        current_price = fundamentals.get("current_price", 0.0)
        
        # Format summaries for LLM
        fundamentals_summary = "\n".join([
            f"{k.replace('_', ' ').title()}: {v}"
            for k, v in fundamentals.items()
            if v is not None and k != "employee_count"
        ]) if fundamentals else "No data available"
        
        news_summary = f"""
        Total articles: {len(news_articles)}
        Positive: {sum(1 for a in news_articles if a.get('sentiment') == 'positive')}
        Negative: {sum(1 for a in news_articles if a.get('sentiment') == 'negative')}
        
        Top headlines:
        {chr(10).join([f"- {a.get('title')}" for a in news_articles[:3]])}
        """ if news_articles else "No news data"
        
        risks_summary = "\n".join([
            f"[{r.get('severity', 'N/A').upper()}] {r.get('category', 'N/A')}: {r.get('description', 'N/A')}"
            for r in risks
        ]) if risks else "No material risks identified"
        
        # ==================== STEP 2: Calculate Base Recommendation ====================
        base_recommendation, base_confidence = calculate_recommendation(
            sentiment_score, fundamentals, risks, news_articles
        )
        
        messages.append(f"Synthesis Agent: Quantitative score suggests {base_recommendation}")
        
        # ==================== STEP 3: LLM Refinement ====================
        llm = ChatGroq(
            model=settings.model_name,
            temperature=0.3,  # Some creativity for reasoning
            api_key=settings.groq_api_key,
        )
        
        chain = SYNTHESIS_PROMPT | llm
        
        response = chain.invoke({
            "ticker": ticker,
            "company_name": company_name,
            "fundamentals_summary": fundamentals_summary,
            "news_summary": news_summary,
            "sentiment_score": sentiment_score,
            "sentiment_reasoning": sentiment_reasoning,
            "risks_summary": risks_summary,
            "current_price": current_price or "N/A",
        })
        
        # Parse JSON with better error handling
        content = response.content.strip()
        
        # Remove markdown code blocks
        if "```" in content:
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
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
            else:
                # No JSON found, use quantitative recommendation
                messages.append("Synthesis Agent: No JSON in LLM response, using quantitative")
                final_report = {
                    "recommendation": base_recommendation,
                    "confidence": base_confidence,
                    "key_points": [
                        f"Sentiment score: {sentiment_score:.2f}",
                        f"Risk flags identified: {len(risks)}",
                        "Quantitative analysis suggests this position"
                    ],
                    "price_target_range": None,
                }
                content = None
        
        if content:
            final_report = json.loads(content)
        
        # Validate and default
        final_report.setdefault("recommendation", base_recommendation)
        final_report.setdefault("confidence", base_confidence)
        final_report.setdefault("key_points", [])
        
        messages.append(f"Synthesis Agent: Final recommendation - {final_report['recommendation'].upper()}")
        
        # ==================== STEP 4: Return State Update ====================
        return {
            "final_report": final_report,
            "messages": messages,
            "agents_completed": ["synthesis"],
            "should_continue": False,  # End the graph
        }
    
    except Exception as e:
        messages.append(f"Synthesis Agent: Error - {str(e)}")
        return {
            "final_report": {
                "recommendation": "hold",
                "confidence": 0.1,
                "key_points": [f"Error generating report: {str(e)}"],
                "price_target_range": None,
            },
            "messages": messages,
            "errors": [f"Synthesis Agent error: {str(e)}"],
            "agents_completed": ["synthesis"],
            "should_continue": False,
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the synthesis agent.
    Run: python -m app.agents.synthesis_agent
    """
    from app.agents.state import create_initial_state
    
    test_state = create_initial_state("AAPL")
    test_state["company_name"] = "Apple Inc."
    test_state["fundamentals"] = {
        "market_cap": 3000000000000,
        "current_price": 180.50,
        "pe_ratio": 28.5,
        "profit_margin": 0.25,
        "debt_to_equity": 1.8,
    }
    test_state["news_articles"] = [
        {"title": "Strong iPhone sales", "sentiment": "positive"},
        {"title": "New AI features announced", "sentiment": "positive"},
    ]
    test_state["sentiment_score"] = 0.6
    test_state["sentiment_reasoning"] = "Positive momentum from product launches"
    test_state["risk_flags"] = [
        {"category": "market", "severity": "medium", "description": "China market headwinds"}
    ]
    
    result = synthesis_agent(test_state)
    
    print("=" * 50)
    print("SYNTHESIS AGENT TEST")
    print("=" * 50)
    
    report = result.get("final_report", {})
    print(f"\nRecommendation: {report.get('recommendation', 'N/A').upper()}")
    print(f"Confidence: {report.get('confidence', 0):.0%}")
    print(f"\nKey Points:")
    for point in report.get('key_points', []):
        print(f"  • {point}")
    if report.get('price_target_range'):
        print(f"\nPrice Target: {report['price_target_range']}")
    
    print(f"\nMessages: {result.get('messages')}")