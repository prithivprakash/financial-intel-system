import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

/**
 * Merge Tailwind CSS classes with proper precedence
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Format large numbers with K, M, B, T suffixes
 */
export function formatLargeNumber(num: number | null | undefined): string {
  if (num === null || num === undefined) return 'N/A';
  
  const absNum = Math.abs(num);
  
  if (absNum >= 1e12) return `$${(num / 1e12).toFixed(2)}T`;
  if (absNum >= 1e9) return `$${(num / 1e9).toFixed(2)}B`;
  if (absNum >= 1e6) return `$${(num / 1e6).toFixed(2)}M`;
  if (absNum >= 1e3) return `$${(num / 1e3).toFixed(2)}K`;
  
  return `$${num.toFixed(2)}`;
}

/**
 * Format percentage with sign
 */
export function formatPercentage(num: number | null | undefined, decimals: number = 1): string {
  if (num === null || num === undefined) return 'N/A';
  
  const formatted = (num * 100).toFixed(decimals);
  return `${num >= 0 ? '+' : ''}${formatted}%`;
}

/**
 * Format number with commas
 */
export function formatNumber(num: number | null | undefined, decimals: number = 2): string {
  if (num === null || num === undefined) return 'N/A';
  
  return num.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/**
 * Get color for sentiment score (-1 to 1)
 */
export function getSentimentColor(score: number): string {
  if (score >= 0.5) return 'text-green-600';
  if (score >= 0) return 'text-blue-600';
  if (score >= -0.5) return 'text-orange-600';
  return 'text-red-600';
}

/**
 * Get color for recommendation
 */
export function getRecommendationColor(recommendation: string): string {
  const colors: Record<string, string> = {
    strong_buy: 'bg-green-500',
    buy: 'bg-green-400',
    hold: 'bg-yellow-500',
    sell: 'bg-orange-500',
    strong_sell: 'bg-red-500',
  };
  return colors[recommendation] || 'bg-gray-500';
}

/**
 * Get color for risk severity
 */
export function getRiskColor(severity: string): string {
  const colors: Record<string, string> = {
    critical: 'bg-red-100 text-red-800 border-red-200',
    high: 'bg-orange-100 text-orange-800 border-orange-200',
    medium: 'bg-yellow-100 text-yellow-800 border-yellow-200',
    low: 'bg-blue-100 text-blue-800 border-blue-200',
  };
  return colors[severity] || 'bg-gray-100 text-gray-800 border-gray-200';
}

/**
 * Format timestamp to readable date
 */
export function formatTimestamp(timestamp: string): string {
  return new Date(timestamp).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
