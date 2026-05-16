'use client';

import { useState } from 'react';
import { Search, TrendingUp, AlertCircle } from 'lucide-react';
import type { AnalysisResponse, AnalysisError } from '@/types/analysis';
import AnalysisResults from '@/components/AnalysisResults';
import LoadingState from '@/components/LoadingState';

export default function Home() {
  const [ticker, setTicker] = useState('');
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const analyzeStock = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!ticker.trim()) return;

    setLoading(true);
    setError(null);
    setAnalysis(null);

    try {
      const response = await fetch('http://localhost:8000/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ ticker: ticker.toUpperCase().trim() }),
      });

      if (!response.ok) {
        const errorData: AnalysisError = await response.json();
        throw new Error(errorData.detail || errorData.error || 'Analysis failed');
      }

      const data: AnalysisResponse = await response.json();
      setAnalysis(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const handleExampleClick = (exampleTicker: string) => {
    setTicker(exampleTicker);
  };

  return (
    <main className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="flex items-center justify-center gap-3 mb-4">
            <TrendingUp className="w-12 h-12 text-blue-600" />
            <h1 className="text-5xl font-bold text-gray-900">
              Financial Intelligence
            </h1>
          </div>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Multi-agent AI system analyzing stocks in real-time
          </p>
          <p className="text-sm text-gray-500 mt-2">
            Powered by LangGraph + Groq LLaMA 3.3 + Tavily + yfinance
          </p>
        </div>

        {/* Search Form */}
        <div className="max-w-2xl mx-auto mb-12">
          <form onSubmit={analyzeStock} className="relative">
            <div className="flex gap-3">
              <div className="relative flex-1">
                <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
                <input
                  type="text"
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value.toUpperCase())}
                  placeholder="Enter stock ticker (e.g., AAPL, TSLA, NVDA)"
                  className="w-full pl-12 pr-4 py-4 text-lg border-2 border-gray-300 rounded-xl focus:border-blue-500 focus:ring-2 focus:ring-blue-200 outline-none transition-all"
                  disabled={loading}
                />
              </div>
              <button
                type="submit"
                disabled={loading || !ticker.trim()}
                className="px-8 py-4 bg-blue-600 text-white font-semibold rounded-xl hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
              >
                {loading ? 'Analyzing...' : 'Analyze'}
              </button>
            </div>
          </form>

          {/* Example Tickers */}
          <div className="mt-4 space-y-2">
            <div className="flex items-center justify-center gap-2 flex-wrap">
              <span className="text-sm text-gray-500">US Stocks:</span>
              {['AAPL', 'TSLA', 'NVDA', 'MSFT', 'GOOGL', 'AMZN'].map((example) => (
                <button
                  key={example}
                  onClick={() => handleExampleClick(example)}
                  className="px-3 py-1 text-sm bg-white border border-gray-300 rounded-lg hover:border-blue-500 hover:text-blue-600 transition-colors"
                  disabled={loading}
                >
                  {example}
                </button>
              ))}
            </div>
            <div className="flex items-center justify-center gap-2 flex-wrap">
              <span className="text-sm text-gray-500">🇮🇳 Indian Stocks:</span>
              {['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'TATAMOTORS.NS'].map((example) => (
                <button
                  key={example}
                  onClick={() => handleExampleClick(example)}
                  className="px-3 py-1 text-sm bg-white border border-orange-300 rounded-lg hover:border-orange-500 hover:text-orange-600 transition-colors"
                  disabled={loading}
                >
                  {example}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Error State */}
        {error && (
          <div className="max-w-2xl mx-auto mb-8 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-red-900">Analysis Failed</h3>
              <p className="text-red-700 text-sm mt-1">{error}</p>
            </div>
          </div>
        )}

        {/* Loading State */}
        {loading && <LoadingState />}

        {/* Analysis Results */}
        {analysis && !loading && <AnalysisResults data={analysis} />}

        {/* Footer */}
        <footer className="mt-16 text-center text-sm text-gray-500">
          <p>Built with Next.js, Tailwind CSS, LangGraph, and Groq</p>
          <p className="mt-1">
            Data from Tavily (news) and yfinance (fundamentals)
          </p>
        </footer>
      </div>
    </main>
  );
}
