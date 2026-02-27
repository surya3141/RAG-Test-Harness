'use client';

import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Legend,
  Tooltip,
} from 'recharts';

interface MetricsRadarProps {
  metrics: Record<string, number | null>;
  comparisonMetrics?: Record<string, number | null>;
  title?: string;
}

const METRIC_LABELS: Record<string, string> = {
  grounding_score: 'Grounding',
  correctness_score: 'Correctness',
  relevancy_score: 'Relevancy',
  hallucination_score: 'Hallucination',
  faithfulness_score: 'Faithfulness',
  tool_accuracy_score: 'Tool Accuracy',
  overall_score: 'Overall',
};

export function MetricsRadar({ metrics, comparisonMetrics, title = 'Metric Overview' }: MetricsRadarProps) {
  const keys = Object.keys(METRIC_LABELS).filter((k) => metrics[k] !== null && metrics[k] !== undefined);

  const data = keys.map((key) => ({
    metric: METRIC_LABELS[key] || key,
    current: metrics[key] !== null ? +((metrics[key]! * 100).toFixed(1)) : 0,
    ...(comparisonMetrics ? { previous: comparisonMetrics[key] !== null ? +((comparisonMetrics[key]! * 100).toFixed(1)) : 0 } : {}),
  }));

  if (data.length < 3) {
    return (
      <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl p-6">
        <h3 className="text-sm font-semibold text-white mb-4">{title}</h3>
        <div className="flex items-center justify-center h-60 text-dark-400 text-sm">
          Not enough metrics for radar view (need at least 3)
        </div>
      </div>
    );
  }

  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl p-6">
      <h3 className="text-sm font-semibold text-white mb-4">{title}</h3>
      <ResponsiveContainer width="100%" height={320}>
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data}>
          <PolarGrid stroke="rgba(51, 65, 85, 0.5)" />
          <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11, fill: '#94a3b8' }} />
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748b' }} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid rgba(51, 65, 85, 0.5)',
              borderRadius: '8px',
              fontSize: '12px',
            }}
            formatter={(value: number) => `${value}%`}
          />
          <Radar name="Current" dataKey="current" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} strokeWidth={2} />
          {comparisonMetrics && (
            <Radar name="Previous" dataKey="previous" stroke="#94a3b8" fill="#94a3b8" fillOpacity={0.1} strokeWidth={1.5} strokeDasharray="4 4" />
          )}
          <Legend wrapperStyle={{ fontSize: '12px' }} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
