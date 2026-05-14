'use client';

import { cn } from '@/lib/utils';

interface Props {
  score: number; // -1 to 1
  confidence: number; // 0 to 1
}

export default function SentimentGauge({ score, confidence }: Props) {
  // Map score from -1...1 to 0...100 for display
  const percentage = ((score + 1) / 2) * 100;
  
  // Get color based on score
  const getColor = () => {
    if (score >= 0.5) return 'text-green-600';
    if (score >= 0) return 'text-blue-600';
    if (score >= -0.5) return 'text-orange-600';
    return 'text-red-600';
  };

  const getLabel = () => {
    if (score >= 0.7) return 'Very Bullish';
    if (score >= 0.3) return 'Bullish';
    if (score >= -0.3) return 'Neutral';
    if (score >= -0.7) return 'Bearish';
    return 'Very Bearish';
  };

  const getBarColor = () => {
    if (score >= 0.5) return 'bg-green-500';
    if (score >= 0) return 'bg-blue-500';
    if (score >= -0.5) return 'bg-orange-500';
    return 'bg-red-500';
  };

  return (
    <div className="space-y-4">
      {/* Score Display */}
      <div className="text-center">
        <div className={cn('text-5xl font-bold', getColor())}>
          {score >= 0 ? '+' : ''}{score.toFixed(2)}
        </div>
        <div className="text-lg font-semibold text-gray-700 mt-1">
          {getLabel()}
        </div>
      </div>

      {/* Visual Bar */}
      <div className="relative">
        <div className="h-8 bg-gray-200 rounded-full overflow-hidden">
          <div
            className={cn('h-full transition-all duration-500', getBarColor())}
            style={{ width: `${percentage}%` }}
          />
        </div>
        
        {/* Scale Markers */}
        <div className="flex justify-between text-xs text-gray-500 mt-2">
          <span>-1.0 (Bearish)</span>
          <span>0.0 (Neutral)</span>
          <span>+1.0 (Bullish)</span>
        </div>
      </div>

      {/* Confidence */}
      <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
        <span className="text-sm text-gray-600">Confidence Level</span>
        <div className="flex items-center gap-2">
          <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-500"
              style={{ width: `${confidence * 100}%` }}
            />
          </div>
          <span className="text-sm font-semibold text-gray-900">
            {(confidence * 100).toFixed(0)}%
          </span>
        </div>
      </div>
    </div>
  );
}
