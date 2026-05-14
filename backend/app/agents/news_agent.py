"""
News Agent - Recent News Researcher

Role: Searches for recent news about the company and tags sentiment.

Why Tavily?
- Purpose-built for LLM applications (vs. generic Google search)
- Returns clean, summarized results
- Fast (< 1 second typically)
- Includes publication dates and relevance scoring

Interview Talking Points:
- "We use Tavily instead of Google because it's optimized for LLM consumption"
- "The agent not only fetches news but also tags sentiment (positive/negative/neutral)"
- "This runs in parallel with Fundamentals and Sentiment agents for speed"
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from tavily import TavilyClient
from app.config import settings
from app.agents.state import AgentState
from typing import Literal
import json


# ==================== TAVILY CLIENT ====================

tavily_client = TavilyClient(api_key=settings.tavily_api_key)


# ==================== LLM FOR SENTIMENT TAGGING ====================

SENTIMENT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a financial news sentiment analyzer.

For each news article, determine if it's POSITIVE, NEGATIVE, or NEUTRAL for the company.

Positive: Good earnings, partnerships, innovations, positive analyst upgrades
Negative: Lawsuits, recalls, layoffs, losses, negative analyst downgrades
Neutral: Factual reporting with no clear positive/negative impact

Output ONLY the sentiment word: POSITIVE, NEGATIVE, or NEUTRAL"""),
    ("human", "Article title: {title}\n\nSummary: {summary}\n\nSentiment:")
])


def tag_sentiment(title: str, summary: str) -> Literal["positive", "negative", "neutral"]:
    """
    Use LLM to tag article sentiment.
    
    Why LLM instead of simple keyword matching?
    - Context awareness: "lawsuit settled" vs "lawsuit filed"
    - Nuance: "stock falls but analysts bullish" is complex
    - Sarcasm/negation: "not a bad quarter" is positive
    """
    try:
        llm = ChatGroq(
            model=settings.model_name,
            temperature=0,
            api_key=settings.groq_api_key,
        )
        chain = SENTIMENT_PROMPT | llm
        response = chain.invoke({"title": title, "summary": summary})
        
        sentiment = response.content.strip().upper()
        
        if "POSITIVE" in sentiment:
            return "positive"
        elif "NEGATIVE" in sentiment:
            return "negative"
        else:
            return "neutral"
    except:
        return "neutral"  # Default on error


# ==================== AGENT LOGIC ====================

def news_agent(state: AgentState) -> AgentState:
    """
    News Agent node function.
    
    Flow:
    1. Search Tavily for recent news
    2. Tag sentiment for each article
    3. Add to state
    """
    
    ticker = state["ticker"]
    company_name = state.get("company_name", ticker)
    messages = state.get("messages", [])
    
    messages.append(f"News Agent: Searching news for {company_name}")
    
    try:
        # ==================== STEP 1: Search Tavily ====================
        # Search query includes both ticker and company name for better results
        query = f"{company_name} {ticker} stock news"
        
        search_results = tavily_client.search(
            query=query,
            max_results=5,  # Top 5 most relevant articles
            search_depth="basic",  # "basic" or "advanced" (advanced is slower)
            include_domains=[],  # Could filter to trusted sources
            exclude_domains=["reddit.com", "twitter.com"],  # Avoid social media
        )
        
        articles = []
        
        # ==================== STEP 2: Process Results ====================
        for result in search_results.get("results", []):
            title = result.get("title", "")
            url = result.get("url", "")
            content = result.get("content", "")  # Tavily's summary
            
            # Tag sentiment using LLM
            sentiment = tag_sentiment(title, content)
            
            article = {
                "title": title,
                "url": url,
                "summary": content[:500],  # Limit summary length
                "sentiment": sentiment,
                "published_date": result.get("published_date"),
            }
            articles.append(article)
        
        messages.append(f"News Agent: Found {len(articles)} articles")
        
        # Count sentiment distribution
        sentiment_counts = {
            "positive": sum(1 for a in articles if a["sentiment"] == "positive"),
            "negative": sum(1 for a in articles if a["sentiment"] == "negative"),
            "neutral": sum(1 for a in articles if a["sentiment"] == "neutral"),
        }
        messages.append(f"News Agent: Sentiment - {sentiment_counts}")
        
        # ==================== STEP 3: Return State Update ====================
        return {
            "news_articles": articles,  # Will be appended due to 'add' annotation
            "messages": messages,
            "agents_completed": ["news"],
        }
    
    except Exception as e:
        messages.append(f"News Agent: Error - {str(e)}")
        return {
            "messages": messages,
            "errors": [f"News Agent error: {str(e)}"],
            "agents_completed": ["news"],
        }


# ==================== TESTING ====================

if __name__ == "__main__":
    """
    Test the news agent in isolation.
    Run: python -m app.agents.news_agent
    """
    from app.agents.state import create_initial_state
    
    test_state = create_initial_state("AAPL")
    test_state["company_name"] = "Apple Inc."
    
    result = news_agent(test_state)
    
    print("=" * 50)
    print("NEWS AGENT TEST")
    print("=" * 50)
    print(f"Articles found: {len(result.get('news_articles', []))}")
    print("\nSample articles:")
    for i, article in enumerate(result.get('news_articles', [])[:2], 1):
        print(f"\n{i}. {article['title']}")
        print(f"   Sentiment: {article['sentiment']}")
        print(f"   URL: {article['url']}")
    print(f"\nMessages: {result.get('messages')}")
