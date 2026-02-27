'use client';

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

interface TrendDataPoint {
  snapshot_at: string;
  overall_score: number | null;
  grounding_score: number | null;
  correctness_score: number | null;
  relevancy_score: number | null;
  hallucination_score: number | null;
  faithfulness_score: number | null;
  pass_rate: number | null;
}

interface TrendChartProps {
  data: TrendDataPoint[];
  title?: string;
}

export function TrendChart({ data, title = 'Quality Trends' }: TrendChartProps) {
  const chartData = data.map((d) => ({
    date: new Date(d.snapshot_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    overall: d.overall_score !== null ? +(d.overall_score * 100).toFixed(1) : null,
    grounding: d.grounding_score !== null ? +(d.grounding_score * 100).toFixed(1) : null,
    correctness: d.correctness_score !== null ? +(d.correctness_score * 100).toFixed(1) : null,
    relevancy: d.relevancy_score !== null ? +(d.relevancy_score * 100).toFixed(1) : null,
    hallucination: d.hallucination_score !== null ? +(d.hallucination_score * 100).toFixed(1) : null,
    passRate: d.pass_rate !== null ? +(d.pass_rate * 100).toFixed(1) : null,
  }));

  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl p-6">
      <h3 className="text-sm font-semibold text-white mb-4">{title}</h3>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(51, 65, 85, 0.4)" />
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#94a3b8' }} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#94a3b8' }} unit="%" />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid rgba(51, 65, 85, 0.5)',
              borderRadius: '8px',
              fontSize: '12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Line type="monotone" dataKey="overall" stroke="#6366f1" strokeWidth={2} name="Overall" dot={false} />
          <Line type="monotone" dataKey="grounding" stroke="#22c55e" strokeWidth={1.5} name="Grounding" dot={false} />
          <Line type="monotone" dataKey="correctness" stroke="#3b82f6" strokeWidth={1.5} name="Correctness" dot={false} />
          <Line type="monotone" dataKey="hallucination" stroke="#ef4444" strokeWidth={1.5} name="Hallucination" dot={false} strokeDasharray="5 5" />
          <Line type="monotone" dataKey="passRate" stroke="#f59e0b" strokeWidth={1.5} name="Pass Rate" dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
