'use client';

import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign, 
  BarChart3, 
  AlertTriangle,
  CheckCircle2,
  XCircle,
  MinusCircle,
  Clock,
  Target,
  ExternalLink,
  FileText
} from 'lucide-react';
import type { AnalysisResponse } from '@/types/analysis';
import {
  formatLargeNumber,
  formatPercentage,
  formatNumber,
  getSentimentColor,
  getRecommendationColor,
  getRiskColor,
  formatTimestamp,
  cn,
} from '@/lib/utils';
import SentimentGauge from './SentimentGauge';
import FundamentalsChart from './FundamentalsChart';

interface Props {
  data: AnalysisResponse;
}

export default function AnalysisResults({ data }: Props) {
  const getRecommendationIcon = () => {
    switch (data.verdict.recommendation) {
      case 'strong_buy':
      case 'buy':
        return <TrendingUp className="w-6 h-6" />;
      case 'hold':
        return <MinusCircle className="w-6 h-6" />;
      case 'sell':
      case 'strong_sell':
        return <TrendingDown className="w-6 h-6" />;
    }
  };

  const getRecommendationText = () => {
    return data.verdict.recommendation
      .split('_')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header Card */}
      <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-200">
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h2 className="text-3xl font-bold text-gray-900">
                {data.company_name}
              </h2>
              <span className="px-3 py-1 bg-gray-100 text-gray-700 font-mono text-sm rounded-lg">
                {data.ticker}
              </span>
            </div>
            <div className="flex items-center gap-4 text-sm text-gray-500">
              <div className="flex items-center gap-1">
                <Clock className="w-4 h-4" />
                {formatTimestamp(data.analysis_timestamp)}
              </div>
              <div>•</div>
              <div>Processed in {data.processing_time_seconds.toFixed(1)}s</div>
              <div>•</div>
              <div>{data.agents_executed.length} agents executed</div>
            </div>
          </div>

          {/* Recommendation Badge */}
          <div className="text-right">
            <div
              className={cn(
                'inline-flex items-center gap-2 px-6 py-3 rounded-xl text-white font-bold',
                getRecommendationColor(data.verdict.recommendation)
              )}
            >
              {getRecommendationIcon()}
              {getRecommendationText()}
            </div>
            <div className="mt-2 text-sm text-gray-600">
              Confidence: {(data.verdict.confidence * 100).toFixed(0)}%
            </div>
          </div>
        </div>

        {/* Key Points */}
        <div className="mt-6 p-4 bg-blue-50 rounded-xl border border-blue-100">
          <h3 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-blue-600" />
            Key Investment Points
          </h3>
          <ul className="space-y-2">
            {data.verdict.key_points.map((point, index) => (
              <li key={index} className="flex items-start gap-2 text-gray-700">
                <span className="text-blue-600 font-bold mt-0.5">•</span>
                <span>{point}</span>
              </li>
            ))}
          </ul>
          {data.verdict.price_target_range && (
            <div className="mt-4 pt-4 border-t border-blue-200 flex items-center gap-2">
              <Target className="w-5 h-5 text-blue-600" />
              <span className="font-semibold text-gray-900">Price Target:</span>
              <span className="text-blue-600 font-bold">
                {data.verdict.price_target_range}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sentiment Analysis */}
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-gray-200">
          <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <TrendingUp className="w-6 h-6 text-blue-600" />
            Market Sentiment
          </h3>
          
          <SentimentGauge 
            score={data.sentiment.overall_score} 
            confidence={data.sentiment.confidence}
          />

          <div className="mt-6 p-4 bg-gray-50 rounded-xl">
            <p className="text-sm text-gray-700 leading-relaxed">
              {data.sentiment.reasoning}
            </p>
          </div>
        </div>

        {/* Fundamentals */}
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-gray-200">
          <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-blue-600" />
            Financial Fundamentals
          </h3>

          <div className="space-y-3">
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">Market Cap</span>
              <span className="font-semibold text-gray-900">
                {formatLargeNumber(data.fundamentals.market_cap)}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">Current Price</span>
              <span className="font-semibold text-gray-900">
                ${formatNumber(data.fundamentals.current_price)}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">P/E Ratio</span>
              <span className="font-semibold text-gray-900">
                {formatNumber(data.fundamentals.pe_ratio)}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">Profit Margin</span>
              <span className="font-semibold text-gray-900">
                {formatPercentage(data.fundamentals.profit_margin)}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">Debt/Equity</span>
              <span className="font-semibold text-gray-900">
                {formatNumber(data.fundamentals.debt_to_equity)}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-600">52-Week Range</span>
              <span className="font-semibold text-gray-900">
                ${formatNumber(data.fundamentals.fifty_two_week_low)} - ${formatNumber(data.fundamentals.fifty_two_week_high)}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Risk Analysis */}
      {data.risks.length > 0 && (
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-gray-200">
          <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <AlertTriangle className="w-6 h-6 text-orange-600" />
            Risk Analysis
            <span className="ml-2 px-2 py-1 bg-orange-100 text-orange-700 text-sm rounded-lg font-normal">
              {data.risks.length} {data.risks.length === 1 ? 'risk' : 'risks'} identified
            </span>
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {data.risks.map((risk, index) => (
              <div
                key={index}
                className={cn(
                  'p-4 rounded-xl border-2',
                  getRiskColor(risk.severity)
                )}
              >
                <div className="flex items-start justify-between mb-2">
                  <span className="font-semibold uppercase text-xs tracking-wide">
                    {risk.category}
                  </span>
                  <span className="px-2 py-1 bg-white rounded text-xs font-bold">
                    {risk.severity}
                  </span>
                </div>
                <p className="text-sm leading-relaxed">{risk.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* News Articles */}
      {data.news.length > 0 && (
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-gray-200">
          <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <FileText className="w-6 h-6 text-blue-600" />
            Recent News
            <span className="ml-2 px-2 py-1 bg-blue-100 text-blue-700 text-sm rounded-lg font-normal">
              {data.news.length} articles
            </span>
          </h3>

          <div className="space-y-4">
            {data.news.map((article, index) => {
              const getSentimentIcon = () => {
                switch (article.sentiment) {
                  case 'positive':
                    return <TrendingUp className="w-4 h-4 text-green-600" />;
                  case 'negative':
                    return <TrendingDown className="w-4 h-4 text-red-600" />;
                  case 'neutral':
                    return <MinusCircle className="w-4 h-4 text-gray-600" />;
                }
              };

              const getSentimentBg = () => {
                switch (article.sentiment) {
                  case 'positive':
                    return 'bg-green-50 text-green-700 border-green-200';
                  case 'negative':
                    return 'bg-red-50 text-red-700 border-red-200';
                  case 'neutral':
                    return 'bg-gray-50 text-gray-700 border-gray-200';
                }
              };

              return (
                <div
                  key={index}
                  className="p-4 border border-gray-200 rounded-xl hover:border-blue-300 transition-colors"
                >
                  <div className="flex items-start justify-between gap-4 mb-2">
                    <h4 className="font-semibold text-gray-900 flex-1">
                      {article.title}
                    </h4>
                    <span
                      className={cn(
                        'flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium border whitespace-nowrap',
                        getSentimentBg()
                      )}
                    >
                      {getSentimentIcon()}
                      {article.sentiment}
                    </span>
                  </div>
                  <p className="text-sm text-gray-600 mb-3 line-clamp-2">
                    {article.summary}
                  </p>
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-blue-600 hover:text-blue-700 font-medium"
                  >
                    Read full article
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
