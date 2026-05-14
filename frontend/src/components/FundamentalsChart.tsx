'use client';

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import type { Fundamentals } from '@/types/analysis';

interface Props {
  data: Fundamentals;
}

export default function FundamentalsChart({ data }: Props) {
  // Prepare data for visualization
  const chartData = [
    {
      name: 'P/E Ratio',
      value: data.pe_ratio || 0,
      color: '#3b82f6', // blue-500
    },
    {
      name: 'Profit Margin',
      value: (data.profit_margin || 0) * 100, // Convert to percentage
      color: '#22c55e', // green-500
    },
    {
      name: 'Debt/Equity',
      value: data.debt_to_equity || 0,
      color: '#f59e0b', // orange-500
    },
  ].filter((item) => item.value !== 0);

  if (chartData.length === 0) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-500">
        No chart data available
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis 
          dataKey="name" 
          tick={{ fill: '#6b7280', fontSize: 12 }}
          axisLine={{ stroke: '#d1d5db' }}
        />
        <YAxis 
          tick={{ fill: '#6b7280', fontSize: 12 }}
          axisLine={{ stroke: '#d1d5db' }}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: 'white',
            border: '1px solid #e5e7eb',
            borderRadius: '8px',
            padding: '8px 12px',
          }}
          formatter={(value: number) => value.toFixed(2)}
        />
        <Bar dataKey="value" radius={[8, 8, 0, 0]}>
          {chartData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={entry.color} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
