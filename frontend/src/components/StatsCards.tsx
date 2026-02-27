'use client';

import { cn, formatScore, getScoreColor, getScoreBg } from '@/lib/utils';

interface StatsCardProps {
  label: string;
  value: string | number | null;
  subtitle?: string;
  color?: string;
  icon?: React.ReactNode;
}

export function StatsCard({ label, value, subtitle, color, icon }: StatsCardProps) {
  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl p-5 hover:border-primary-500/30 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <p className="text-xs font-medium text-dark-400 uppercase tracking-wider">{label}</p>
        {icon && <div className="text-dark-500">{icon}</div>}
      </div>
      <p className={cn('text-2xl font-bold', color || 'text-white')}>
        {value ?? '—'}
      </p>
      {subtitle && <p className="text-xs text-dark-500 mt-1">{subtitle}</p>}
    </div>
  );
}

interface MetricCardProps {
  label: string;
  score: number | null;
  threshold?: number;
  inverted?: boolean; // true for metrics where lower is better (hallucination)
}

export function MetricCard({ label, score, threshold, inverted = false }: MetricCardProps) {
  const passed = score !== null && threshold !== undefined
    ? inverted ? score <= threshold : score >= threshold
    : null;

  return (
    <div className={cn(
      'rounded-lg border p-4',
      passed === true ? 'bg-green-500/5 border-green-500/20' :
      passed === false ? 'bg-red-500/5 border-red-500/20' :
      'bg-dark-800/50 border-dark-700/50'
    )}>
      <p className="text-xs text-dark-400 uppercase tracking-wider mb-2">{label}</p>
      <p className={cn('text-xl font-bold', getScoreColor(inverted && score !== null ? 1 - score : score))}>
        {formatScore(score)}
      </p>
      {threshold !== undefined && (
        <p className="text-xs text-dark-500 mt-1">
          Threshold: {inverted ? '≤' : '≥'} {(threshold * 100).toFixed(0)}%
        </p>
      )}
    </div>
  );
}

interface StatsCardsGridProps {
  stats: {
    total_test_sets: number;
    total_test_cases: number;
    total_evaluations: number;
    recent_pass_rate: number | null;
    recent_overall_score: number | null;
    active_alerts: number;
    releases_blocked: number;
    avg_evaluation_time: number | null;
  };
}

export function StatsCardsGrid({ stats }: StatsCardsGridProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <StatsCard
        label="Test Sets"
        value={stats.total_test_sets}
        subtitle={`${stats.total_test_cases} test cases`}
        color="text-primary-400"
      />
      <StatsCard
        label="Evaluations"
        value={stats.total_evaluations}
        subtitle={stats.avg_evaluation_time ? `Avg ${stats.avg_evaluation_time.toFixed(1)}s` : undefined}
        color="text-blue-400"
      />
      <StatsCard
        label="Pass Rate"
        value={formatScore(stats.recent_pass_rate)}
        subtitle="Last 30 days"
        color={getScoreColor(stats.recent_pass_rate)}
      />
      <StatsCard
        label="Overall Score"
        value={formatScore(stats.recent_overall_score)}
        subtitle={`${stats.active_alerts} active alerts`}
        color={getScoreColor(stats.recent_overall_score)}
      />
    </div>
  );
}
