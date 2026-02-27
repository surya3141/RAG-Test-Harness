'use client';

import { useEffect, useState } from 'react';
import { fetchDashboardTrends } from '@/lib/api';
import type { TrendDataPoint } from '@/lib/api';
import { TrendChart } from '@/components/TrendChart';
import { MetricsRadar } from '@/components/MetricsRadar';

export default function TrendsPage() {
  const [trends7, setTrends7] = useState<TrendDataPoint[]>([]);
  const [trends30, setTrends30] = useState<TrendDataPoint[]>([]);
  const [trends90, setTrends90] = useState<TrendDataPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [range, setRange] = useState<7 | 30 | 90>(30);

  useEffect(() => {
    async function load() {
      try {
        const [t7, t30, t90] = await Promise.all([
          fetchDashboardTrends(7),
          fetchDashboardTrends(30),
          fetchDashboardTrends(90),
        ]);
        setTrends7(t7);
        setTrends30(t30);
        setTrends90(t90);
      } catch (err) {
        console.error('Failed to load trends:', err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const currentTrends = range === 7 ? trends7 : range === 30 ? trends30 : trends90;

  const latestSnapshot = currentTrends.length > 0 ? currentTrends[currentTrends.length - 1] : null;
  const previousSnapshot = currentTrends.length > 1 ? currentTrends[0] : null;

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Trends</h1>
          <p className="text-dark-400 mt-1">Historical quality metric analysis</p>
        </div>
        <div className="flex bg-dark-800/50 border border-dark-700/50 rounded-lg overflow-hidden">
          {([7, 30, 90] as const).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-3 py-2 text-xs font-medium transition-colors ${
                range === r
                  ? 'bg-indigo-600 text-white'
                  : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
              }`}
            >
              {r}d
            </button>
          ))}
        </div>
      </div>

      <TrendChart data={currentTrends} title={`Quality Trends (${range} days)`} />

      <div className="grid grid-cols-2 gap-4">
        {latestSnapshot && (
          <MetricsRadar
            metrics={{
              grounding_score: latestSnapshot.grounding_score,
              correctness_score: latestSnapshot.correctness_score,
              relevancy_score: latestSnapshot.relevancy_score,
              hallucination_score: latestSnapshot.hallucination_score,
              faithfulness_score: latestSnapshot.faithfulness_score,
              overall_score: latestSnapshot.overall_score,
            }}
            comparisonMetrics={previousSnapshot ? {
              grounding_score: previousSnapshot.grounding_score,
              correctness_score: previousSnapshot.correctness_score,
              relevancy_score: previousSnapshot.relevancy_score,
              hallucination_score: previousSnapshot.hallucination_score,
              faithfulness_score: previousSnapshot.faithfulness_score,
              overall_score: previousSnapshot.overall_score,
            } : undefined}
            title="Latest vs Earliest in Range"
          />
        )}

        <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl p-6">
          <h3 className="text-sm font-semibold text-white mb-4">Summary Statistics</h3>
          {currentTrends.length === 0 ? (
            <div className="flex items-center justify-center h-60 text-dark-400 text-sm">
              No trend data available for this range
            </div>
          ) : (
            <div className="space-y-3">
              {[
                { label: 'Overall Score', key: 'overall_score' },
                { label: 'Grounding', key: 'grounding_score' },
                { label: 'Correctness', key: 'correctness_score' },
                { label: 'Relevancy', key: 'relevancy_score' },
                { label: 'Hallucination', key: 'hallucination_score' },
                { label: 'Pass Rate', key: 'pass_rate' },
              ].map(({ label, key }) => {
                const values = currentTrends
                  .map((t) => (t as Record<string, number | null>)[key])
                  .filter((v): v is number => v !== null);
                const avg = values.length > 0 ? values.reduce((a, b) => a + b, 0) / values.length : null;
                const min = values.length > 0 ? Math.min(...values) : null;
                const max = values.length > 0 ? Math.max(...values) : null;
                const latest = values.length > 0 ? values[values.length - 1] : null;
                const first = values.length > 0 ? values[0] : null;
                const delta = latest !== null && first !== null ? latest - first : null;

                return (
                  <div key={key} className="flex items-center justify-between py-1.5 border-b border-dark-700/30 last:border-0">
                    <span className="text-sm text-dark-300">{label}</span>
                    <div className="flex items-center gap-3 text-xs">
                      {avg !== null && <span className="text-dark-400">avg {(avg * 100).toFixed(1)}%</span>}
                      {min !== null && <span className="text-dark-500">min {(min * 100).toFixed(1)}%</span>}
                      {max !== null && <span className="text-dark-500">max {(max * 100).toFixed(1)}%</span>}
                      {delta !== null && (
                        <span className={delta >= 0 ? 'text-green-400' : 'text-red-400'}>
                          {delta >= 0 ? '+' : ''}{(delta * 100).toFixed(1)}%
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
