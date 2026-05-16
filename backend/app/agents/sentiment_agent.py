"""
Sentiment Agent - Market Mood Analyzer

Role: Analyzes overall market sentiment from multiple sources.

Why separate from News Agent?
- News Agent: Individual article sentiment (tactical)
- Sentiment Agent: Overall market mood (strategic)
- Considers: news + price action + volume + social signals

Interview Talking Points:
- "The Sentiment Agent synthesizes multiple data points into a single score"
- "It uses both quantitative (price momentum) and qualitative (news tone) signals"
- "Output is normalized to -1 (bearish) to +1 (bullish) for consistency"
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.agents.state import AgentState
import yfinance as yf
from datetime import datetime, timedelta


# ==================== PROMPT TEMPLATE ====================

SENTIMENT_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a market sentiment analyst.

Given:
- Recent news articles with sentiment tags
- Price momentum (recent price trend)
- Trading volume patterns

Determine overall market sentiment for the stock.

Output JSON only:
{{
    "overall_score": 0.7,  // -1.0 (very bearish) to +1.0 (very bullish)
    "confidence": 0.85,    // 0.0 to 1.0
    "reasoning": "Strong positive news flow combined with upward price momentum suggests bullish sentiment. However, volume is below average."
}}

Scoring guide:
- Strong bullish: +0.7 to +1.0
- Moderate bullish: +0.3 to +0.7
- Neutral: -0.3 to +0.3
- Moderate bearish: -0.7 to -0.3
- Strong bearish: -1.0 to -0.7
"""),
    ("human", """Analyze sentiment for {company_name} ({ticker}):

NEWS SENTIMENT:
{news_summary}

PRICE MOMENTUM:
{price_momentum}

VOLUME TREND:
{volume_trend}

Provide overall sentiment assessment.""")
])


def get_price_momentum(ticker: str) -> dict:
    """
    Calculate price momentum over different timeframes.
    
    Returns:
        dict with 1-week, 1-month, 3-month returns
    """
    try:
        stock = yf.Ticker(ticker)
        
        # Get historical data
        hist = stock.history(period="3mo")  # Last 3 months
        
        if hist.empty:
            return {"error": "No price data available"}
        
        current_price = hist['Close'].iloc[-1]
        
        # Calculate returns
        week_ago_price = hist['Close'].iloc[-5] if len(hist) >= 5 else current_price
        month_ago_price = hist['Close'].iloc[-20] if len(hist) >= 20 else current_price
        three_month_price = hist['Close'].iloc[0]
        
        return {
            "1_week_return": ((current_price - week_ago_price) / week_ago_price * 100),
            "1_month_return": ((current_price - month_ago_price) / month_ago_price * 100),
            "3_month_return": ((current_price - three_month_price) / three_month_price * 100),
        }
    except:
        return {"error": "Could not calculate price momentum"}


def get_volume_trend(ticker: str) -> dict:
    """
    Analyze trading volume trends.
    
    High volume + price up = Strong bullish
    High volume + price down = Strong bearish
    Low volume = Weak signal
    """
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1mo")
        
        if hist.empty or 'Volume' not in hist:
            return {"error": "No volume data"}
        
        avg_volume = hist['Volume'].mean()
        recent_volume = hist['Volume'].iloc[-5:].mean()  # Last 5 days
        
        volume_change = ((recent_volume - avg_volume) / avg_volume * 100)
        
        return {
            "avg_volume": int(avg_volume),
            "recent_volume": int(recent_volume),
            "volume_change_pct": volume_change,
        }
    except:
        return {"error": "Could not analyze volume"}


def sentiment_agent(state: AgentState) -> AgentState:
    """
    Sentiment Agent node function.
    
    Flow:
    1. Analyze news sentiment from News Agent output
    2. Get price momentum
    3. Analyze volume trends
    4. Synthesize into overall sentiment score
    """
    
    ticker = state["ticker"]
    company_name = state.get("company_name", ticker)
    news_articles = state.get("news_articles", [])
    
    messages = [f"📊 Analyzing sentiment for {ticker}"]
    
    try:
        # ==================== STEP 1: Summarize News Sentiment ====================
        if news_articles:
            positive_count = sum(1 for a in news_articles if a.get("sentiment") == "positive")
            negative_count = sum(1 for a in news_articles if a.get("sentiment") == "negative")
            neutral_count = sum(1 for a in news_articles if a.get("sentiment") == "neutral")
            
            news_summary = f"""
            Total articles: {len(news_articles)}
            Positive: {positive_count}
            Negative: {negative_count}
            Neutral: {neutral_count}
            
            Sample headlines:
            {chr(10).join([f"- [{a.get('sentiment', 'N/A').upper()}] {a.get('title', 'N/A')}" for a in news_articles[:3]])}
            """
        else:
            news_summary = "No news articles available"
        
        # ==================== STEP 2: Get Price Momentum ====================
        momentum = get_price_momentum(ticker)
        price_momentum = f"""
        1-week return: {momentum.get('1_week_return', 0):.2f}%
        1-month return: {momentum.get('1_month_return', 0):.2f}%
        3-month return: {momentum.get('3_month_return', 0):.2f}%
        """ if "error" not in momentum else momentum.get("error")
        
        # ==================== STEP 3: Get Volume Trends ====================
        volume = get_volume_trend(ticker)
        volume_trend = f"""
        Average volume: {volume.get('avg_volume', 0):,}
        Recent volume: {volume.get('recent_volume', 0):,}
        Change: {volume.get('volume_change_pct', 0):+.1f}%
        """ if "error" not in volume else volume.get("error")
        
        # ==================== STEP 4: LLM Synthesis ====================
        llm = ChatGroq(
            model=settings.model_name,
            temperature=0.3,  # Slight creativity for reasoning
            api_key=settings.groq_api_key,
        )
        
        chain = SENTIMENT_ANALYSIS_PROMPT | llm
        
        response = chain.invoke({
            "ticker": ticker,
            "company_name": company_name,
            "news_summary": news_summary,
            "price_momentum": price_momentum,
            "volume_trend": volume_trend,
        })
        
        # Parse JSON with better error handling
        import json
        content = response.content.strip()
        
        # Remove markdown code blocks if present
        if "```" in content:
            parts = content.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    content = part[4:].strip()
                    break
                elif part and not part.startswith("json") and part[0] == "{":
                    content = part.strip()
                    break
        
        # Try to find JSON in the response
        if not content or content[0] != "{":
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
            else:
                # No JSON found, return neutral sentiment
                messages.append("Sentiment Agent: No JSON in LLM response, defaulting to neutral")
                return {
                    "sentiment_score": 0.0,
                    "sentiment_reasoning": "Unable to parse LLM response",
                    "messages": messages,
                    "errors": ["Sentiment Agent: Could not parse JSON from LLM"],
                    "agents_completed": ["sentiment"],
                }
        
        sentiment_data = json.loads(content)
        
        score = sentiment_data.get('overall_score', 0.0)
        label = "Bullish" if score > 0.3 else "Bearish" if score < -0.3 else "Neutral"
        messages.append(f"✓ Sentiment: {score:+.2f} ({label})")
        
        # ==================== STEP 5: Return State Update ====================
        return {
            "sentiment_score": sentiment_data.get("overall_score"),
            "sentiment_reasoning": sentiment_data.get("reasoning"),
            "messages": messages,
            "agents_completed": ["sentiment"],
        }
    
    except Exception as e:
        messages.append(f"Sentiment Agent: Error - {str(e)}")
        return {
            "sentiment_score": 0.0,  # Default to neutral on error
            "sentiment_reasoning": f"Error analyzing sentiment: {str(e)}",
            "messages": messages,
            "errors": [f"Sentiment Agent error: {str(e)}"],
            "agents_completed": ["sentiment"],
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the sentiment agent.
    Run: python -m app.agents.sentiment_agent
    """
    from app.agents.state import create_initial_state
    
    test_state = create_initial_state("AAPL")
    test_state["company_name"] = "Apple Inc."
    test_state["news_articles"] = [
        {"title": "Apple launches new iPhone", "sentiment": "positive"},
        {"title": "Strong Q4 earnings beat", "sentiment": "positive"},
        {"title": "Supply chain concerns", "sentiment": "negative"},
    ]
    
    result = sentiment_agent(test_state)
    
    print("=" * 50)
    print("SENTIMENT AGENT TEST")
    print("=" * 50)
    print(f"Overall Score: {result.get('sentiment_score')}")
    print(f"Reasoning: {result.get('sentiment_reasoning')}")
    print(f"\nMessages: {result.get('messages')}")
