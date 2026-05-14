'use client';

import { Brain, TrendingUp, FileText, BarChart3, Shield, CheckCircle2 } from 'lucide-react';

const agents = [
  { name: 'Orchestrator', icon: Brain, description: 'Validating ticker and creating research plan' },
  { name: 'News Agent', icon: FileText, description: 'Searching recent news and analyzing sentiment' },
  { name: 'Fundamentals', icon: BarChart3, description: 'Fetching financial metrics and ratios' },
  { name: 'Sentiment', icon: TrendingUp, description: 'Analyzing market mood and momentum' },
  { name: 'Risk Analysis', icon: Shield, description: 'Identifying potential red flags' },
  { name: 'Synthesis', icon: CheckCircle2, description: 'Generating final recommendation' },
];

export default function LoadingState() {
  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-200">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-4">
            <Brain className="w-8 h-8 text-blue-600 animate-pulse" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            Multi-Agent Analysis in Progress
          </h2>
          <p className="text-gray-600">
            6 specialized agents working autonomously...
          </p>
        </div>

        <div className="space-y-4">
          {agents.map((agent, index) => (
            <div
              key={agent.name}
              className="flex items-start gap-4 p-4 bg-gray-50 rounded-xl border border-gray-200 animate-pulse"
              style={{
                animationDelay: `${index * 200}ms`,
                animationDuration: '2s',
              }}
            >
              <div className="flex-shrink-0 w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <agent.icon className="w-5 h-5 text-blue-600" />
              </div>
              <div className="flex-1 min-w-0">
                <h3 className="font-semibold text-gray-900">{agent.name}</h3>
                <p className="text-sm text-gray-600 mt-0.5">{agent.description}</p>
              </div>
              <div className="flex-shrink-0">
                <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse" />
              </div>
            </div>
          ))}
        </div>

        <div className="mt-6 text-center text-sm text-gray-500">
          <p>Typical analysis time: 15-20 seconds</p>
        </div>
      </div>
    </div>
  );
}
