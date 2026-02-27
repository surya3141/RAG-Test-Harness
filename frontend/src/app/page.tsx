'use client';

import { useEffect, useState } from 'react';
import { fetchDashboardStats, fetchDashboardTrends, fetchEvaluations } from '@/lib/api';
import type { DashboardStats, TrendDataPoint, EvaluationSummary } from '@/lib/api';
import { StatsCardsGrid } from '@/components/StatsCards';
import { EvaluationTable } from '@/components/EvaluationTable';
import { TrendChart } from '@/components/TrendChart';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [trends, setTrends] = useState<TrendDataPoint[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [s, t, e] = await Promise.all([
          fetchDashboardStats(),
          fetchDashboardTrends(30),
          fetchEvaluations(0, 10),
        ]);
        setStats(s);
        setTrends(t);
        setEvaluations(e.items);
      } catch (err) {
        console.error('Dashboard load error:', err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-dark-400 mt-1">RAG evaluation overview and quality metrics</p>
      </div>

      {stats && (
        <StatsCardsGrid
          stats={[
            { label: 'Total Evaluations', value: stats.total_evaluations, change: '+12%' },
            { label: 'Test Sets', value: stats.total_test_sets },
            { label: 'Avg Score', value: `${(stats.avg_overall_score * 100).toFixed(1)}%`, change: stats.avg_overall_score >= 0.8 ? '+' : '-' },
            { label: 'Pass Rate', value: `${(stats.pass_rate * 100).toFixed(0)}%` },
            { label: 'Active Alerts', value: stats.active_alerts, urgent: stats.active_alerts > 0 },
          ]}
        />
      )}

      <TrendChart data={trends} title="Quality Trends (30 days)" />

      <div>
        <h2 className="text-lg font-semibold text-white mb-3">Recent Evaluations</h2>
        <EvaluationTable evaluations={evaluations} />
      </div>
    </div>
  );
}
