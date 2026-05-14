# Multi-Agent Financial Intelligence System

A LangGraph-powered multi-agent system that autonomously researches companies and generates structured investment intelligence briefs.

## 🎯 What It Does

Input: **Company ticker** (e.g., AAPL, TSLA)

Output: **Investment brief** containing:
- Recent news with sentiment analysis
- Financial fundamentals (P/E, debt, margins, etc.)
- Market sentiment score (-1 to +1)
- Risk flags with severity ratings
- Final buy/sell/hold recommendation

## 🏗️ Architecture

### Agent Flow

```
User Input (Ticker)
    ↓
Orchestrator Agent → Validates ticker, creates research plan
    ↓
┌───────────────┬──────────────────┬─────────────────┐
│  News Agent   │ Fundamentals     │  Sentiment      │ ← Parallel Execution
│  (Tavily)     │ Agent (yfinance) │  Agent (LLM)    │
└───────────────┴──────────────────┴─────────────────┘
    ↓
Risk Agent → Analyzes all findings for red flags
    ↓
Synthesis Agent → Generates final recommendation
    ↓
Structured JSON Response
```

### Why This Design?

1. **Orchestrator** - Validates input before expensive operations
2. **Parallel Research** - News, Fundamentals, and Sentiment run simultaneously (3x faster)
3. **Risk Agent** - Sees ALL previous data to identify correlated risks
4. **Synthesis** - Produces consistent, investor-ready output

## 🛠️ Tech Stack

- **LangGraph + LangChain** - Multi-agent orchestration
- **Groq + LLaMA 3.3 70B** - Lightning-fast LLM inference
- **Tavily** - Web search optimized for LLMs
- **yfinance** - Financial data (free, no API key)
- **FastAPI** - High-performance API backend
- **Pydantic** - Type-safe data validation

## 📦 Setup Instructions

### Prerequisites

- Python 3.9+
- Groq API key (free at groq.com)
- Tavily API key (free at tavily.com)
- LangSmith account (optional, for observability)

### Step 1: Clone & Navigate

```bash
cd backend
```

### Step 2: Create Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment

Create `.env` file in `backend/` directory:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
# Required
GROQ_API_KEY=gsk_your_groq_api_key_here
TAVILY_API_KEY=tvly-your_tavily_api_key_here

# Optional (for observability)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key_here
LANGCHAIN_PROJECT=financial-intel-system
```

### Step 5: Test Individual Agents (Optional but Recommended)

Each agent can be tested independently:

```bash
# Test Orchestrator
python -m app.agents.orchestrator

# Test News Agent
python -m app.agents.news_agent

# Test Fundamentals Agent
python -m app.agents.fundamentals_agent

# Test Sentiment Agent
python -m app.agents.sentiment_agent

# Test Risk Agent
python -m app.agents.risk_agent

# Test Synthesis Agent
python -m app.agents.synthesis_agent
```

### Step 6: Test Complete Workflow

```bash
python -m app.graph.workflow
```

This will analyze AAPL and show the complete execution log.

### Step 7: Start the API Server

```bash
uvicorn app.main:app --reload --port 8000
```

Server will start at: `http://localhost:8000`

### Step 8: Test the API

**Using cURL:**

```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL"}'
```

**Using Python:**

```python
import requests

response = requests.post(
    "http://localhost:8000/analyze",
    json={"ticker": "AAPL"}
)

print(response.json())
```

**Using Swagger UI:**

Open `http://localhost:8000/docs` in your browser for interactive API testing.

## 📖 API Documentation

### POST /analyze

Analyze a company ticker.

**Request:**
```json
{
  "ticker": "AAPL"
}
```

**Response:**
```json
{
  "ticker": "AAPL",
  "company_name": "Apple Inc.",
  "analysis_timestamp": "2024-01-15T10:30:00",
  "news": [
    {
      "title": "Apple announces new AI features",
      "url": "https://...",
      "sentiment": "positive",
      "summary": "..."
    }
  ],
  "fundamentals": {
    "market_cap": 3000000000000,
    "pe_ratio": 28.5,
    "current_price": 180.50,
    "profit_margin": 0.25
  },
  "sentiment": {
    "overall_score": 0.7,
    "confidence": 0.85,
    "reasoning": "Strong positive momentum..."
  },
  "risks": [
    {
      "category": "market",
      "severity": "medium",
      "description": "China market headwinds"
    }
  ],
  "verdict": {
    "recommendation": "buy",
    "confidence": 0.8,
    "key_points": [
      "Strong revenue growth",
      "Market-leading position",
      "Innovation pipeline"
    ],
    "price_target_range": "$175-$190"
  },
  "processing_time_seconds": 4.2,
  "agents_executed": ["orchestrator", "news", "fundamentals", "sentiment", "risk", "synthesis"]
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "api_keys": {
    "groq": true,
    "tavily": true,
    "langsmith": false
  },
  "model": "llama-3.3-70b-versatile"
}
```

## 🎓 Interview Talking Points

### LangGraph Concepts

**Q: What is LangGraph and why use it?**

> "LangGraph is a framework for building stateful, multi-agent systems. Unlike simple LLM chains, it gives us fine-grained control over execution order, conditional routing, and state management. In our system, we use it to orchestrate 6 specialized agents that share state through a typed dictionary."

**Q: How does state management work?**

> "We define an `AgentState` TypedDict that flows through all agents. Fields can be Annotated with operators like `add` for lists, which means updates are appended rather than replaced. For example, when the News Agent adds articles, they're appended to the existing list, not overwriting it."

**Q: Why parallel execution for some agents?**

> "The News, Fundamentals, and Sentiment agents are independent - they don't depend on each other's outputs. Running them in parallel with ThreadPoolExecutor reduces total execution time from 6+ seconds to ~3 seconds. The Risk Agent runs sequentially after them because it needs to see all their findings."

### Agent Design

**Q: What makes a good agent?**

> "Single responsibility. Each agent does one thing well. The News Agent only fetches news, the Fundamentals Agent only gets financial data. This makes them easier to test, debug, and improve independently. If we want to add a new data source, we just add a new agent node."

**Q: How do you handle agent failures?**

> "Gracefully. Each agent wraps its logic in try-catch and returns partial state updates with error messages. The workflow continues even if one agent fails. For example, if Tavily times out, the News Agent returns an empty articles list, and the workflow proceeds with fundamentals and sentiment."

### Production Considerations

**Q: How would you scale this system?**

> "Three approaches: 1) Horizontal scaling with multiple FastAPI workers behind a load balancer, 2) Async execution using LangGraph's async support, 3) Redis for state caching to avoid re-analyzing the same ticker within a time window."

**Q: What about observability?**

> "We're using LangSmith for tracing. It shows exactly which agents ran, how long each took, what they returned, and where errors occurred. This is crucial for debugging multi-agent systems where the execution path isn't always obvious."

**Q: Cost optimization?**

> "Groq is extremely cost-effective (~$0.10 per 1M tokens with LLaMA 3). We use temperature=0 for deterministic financial analysis, reducing redundant API calls. yfinance is free. Tavily has a generous free tier. Total cost per analysis: < $0.01."

## 🔧 Troubleshooting

### API Key Errors

**Error:** `groq_api_key field required`

**Solution:** Ensure `.env` file exists and contains valid API keys.

### Import Errors

**Error:** `ModuleNotFoundError: No module named 'langgraph'`

**Solution:** Activate virtual environment and reinstall:
```bash
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### yfinance Timeout

**Error:** `yfinance timeout for ticker X`

**Solution:** This is usually temporary. The agent will continue with partial data. Check your internet connection.

### Empty News Results

**Error:** News Agent returns 0 articles

**Solution:** Tavily's results depend on recent news availability. Some tickers have less coverage. This is expected and the system handles it gracefully.

## 📁 Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI server
│   ├── config.py               # Environment config
│   ├── models.py               # Pydantic schemas
│   ├── agents/
│   │   ├── state.py            # Shared state schema
│   │   ├── orchestrator.py     # Orchestrator agent
│   │   ├── news_agent.py       # News research
│   │   ├── fundamentals_agent.py  # Financial data
│   │   ├── sentiment_agent.py  # Market sentiment
│   │   ├── risk_agent.py       # Risk analysis
│   │   └── synthesis_agent.py  # Final report
│   └── graph/
│       └── workflow.py         # LangGraph orchestration
├── requirements.txt
├── .env.example
└── .env                        # Your API keys (create this)
```

## 🚀 Next Steps

1. **Test with multiple tickers** - Try TSLA, NVDA, GOOGL
2. **Monitor LangSmith** - See the execution traces
3. **Customize agents** - Adjust prompts for your investment style
4. **Add frontend** - Build Next.js UI (instructions coming next)

## 📝 Notes

- The system uses Groq's LLaMA 3.3 70B which is extremely fast (< 1s per LLM call)
- All agents are designed to handle missing/incomplete data gracefully
- The recommendation logic is transparent and auditable
- You can run individual agents for testing without running the full workflow

## 🐛 Common Issues

**Issue:** Slow first run

**Explanation:** yfinance caches data locally. First run downloads data, subsequent runs are instant.

**Issue:** Different results for same ticker

**Explanation:** News and market data change constantly. This is expected behavior.

---

**Ready to build?** Start the server and test with your favorite ticker! 🚀
