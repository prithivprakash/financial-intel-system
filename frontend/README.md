# Financial Intelligence System - Frontend

Beautiful Next.js + Tailwind CSS frontend for the multi-agent financial analysis system.

## Features

✨ **Real-time Analysis** - Watch agents work in real-time with animated loading states  
📊 **Interactive Charts** - Recharts visualizations for fundamentals and sentiment  
🎨 **Modern UI** - Tailwind CSS with custom design system  
📱 **Responsive** - Works beautifully on desktop, tablet, and mobile  
⚡ **Fast** - Next.js 15 with React 19 for optimal performance  

## Tech Stack

- **Next.js 15** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **Recharts** - Data visualization
- **Lucide React** - Beautiful icons

## Quick Start

### 1. Install Dependencies

```bash
# Using npm
npm install

# Using yarn
yarn install

# Using pnpm
pnpm install
```

### 2. Start Development Server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### 3. Make Sure Backend is Running

The frontend expects the backend API at `http://localhost:8000`

```bash
# In the backend directory
uvicorn app.main:app --reload
```

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          # Root layout
│   │   ├── page.tsx            # Main page with search
│   │   └── globals.css         # Global styles
│   ├── components/
│   │   ├── AnalysisResults.tsx # Main results display
│   │   ├── LoadingState.tsx    # Animated loading
│   │   ├── SentimentGauge.tsx  # Sentiment visualization
│   │   └── FundamentalsChart.tsx # Bar chart
│   ├── lib/
│   │   └── utils.ts            # Utility functions
│   └── types/
│       └── analysis.ts         # TypeScript types
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── next.config.js
```

## Key Components

### AnalysisResults
Main component displaying:
- Company header with recommendation badge
- Key investment points
- Sentiment gauge
- Financial fundamentals
- Risk analysis cards
- News articles with sentiment tags

### LoadingState
Shows 6 agents working:
- Orchestrator
- News Agent
- Fundamentals Agent
- Sentiment Agent
- Risk Agent
- Synthesis Agent

### SentimentGauge
Visual sentiment indicator:
- Score from -1 (bearish) to +1 (bullish)
- Color-coded bar
- Confidence meter

## Customization

### Change API Endpoint

Edit `src/app/page.tsx`:

```typescript
const response = await fetch('http://your-backend-url/analyze', {
  // ...
});
```

### Modify Colors

Edit `tailwind.config.js`:

```javascript
colors: {
  primary: {
    500: '#your-color',
  },
}
```

### Add New Sections

Create components in `src/components/` and import into `AnalysisResults.tsx`

## Build for Production

```bash
npm run build
npm start
```

## Environment Variables

Create `.env.local` (optional):

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Then use in code:

```typescript
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
```

## Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

### Other Platforms

Build static export:

```bash
npm run build
```

Deploy the `.next` folder to any static hosting.

## Troubleshooting

**CORS Error?**

Make sure backend CORS allows `http://localhost:3000`:

```python
# In backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    # ...
)
```

**Types Not Found?**

Restart TypeScript server in VS Code:
`Ctrl+Shift+P` → "TypeScript: Restart TS Server"

**Styles Not Loading?**

Clear Next.js cache:

```bash
rm -rf .next
npm run dev
```

## Interview Talking Points

**Q: Why Next.js over Create React App?**
> "Next.js gives us server components, built-in routing, and automatic code splitting. The App Router makes it easy to add API routes later for server-side caching. Plus, it's production-ready with Vercel deployment in one command."

**Q: How does the frontend handle loading states?**
> "We show a multi-agent progress indicator that mimics the backend execution. Users see exactly which agents are working. This transparency builds trust and makes the 15-20 second wait feel intentional, not broken."

**Q: Why Recharts?**
> "Recharts is lightweight, TypeScript-friendly, and requires zero configuration. It's perfect for financial data visualization without the complexity of D3.js."

## Next Steps

- [ ] Add real-time streaming with SSE
- [ ] Add historical analysis comparison
- [ ] Add user authentication
- [ ] Add analysis history/favorites
- [ ] Add export to PDF functionality

---

**Built with ❤️ using Next.js, Tailwind CSS, and TypeScript**
