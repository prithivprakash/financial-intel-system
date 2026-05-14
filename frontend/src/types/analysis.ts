// Types matching the backend Pydantic models

export interface NewsArticle {
  title: string;
  url: string;
  published_date: string | null;
  sentiment: 'positive' | 'negative' | 'neutral';
  summary: string;
}

export interface Fundamentals {
  market_cap: number | null;
  pe_ratio: number | null;
  revenue_ttm: number | null;
  profit_margin: number | null;
  debt_to_equity: number | null;
  current_price: number | null;
  fifty_two_week_high: number | null;
  fifty_two_week_low: number | null;
}

export interface SentimentAnalysis {
  overall_score: number;
  confidence: number;
  reasoning: string;
}

export interface RiskFlag {
  category: 'financial' | 'regulatory' | 'market' | 'operational' | 'other';
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
}

export interface FinalVerdict {
  recommendation: 'strong_buy' | 'buy' | 'hold' | 'sell' | 'strong_sell';
  confidence: number;
  key_points: string[];
  price_target_range: string | null;
}

export interface AnalysisResponse {
  ticker: string;
  company_name: string;
  analysis_timestamp: string;
  news: NewsArticle[];
  fundamentals: Fundamentals;
  sentiment: SentimentAnalysis;
  risks: RiskFlag[];
  verdict: FinalVerdict;
  processing_time_seconds: number;
  agents_executed: string[];
}

export interface AnalysisError {
  error: string;
  detail?: string;
  ticker?: string;
}
