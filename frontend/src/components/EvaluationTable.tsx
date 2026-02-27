'use client';

import { cn, formatScore, formatDuration, formatDate, getStatusBg, getScoreColor } from '@/lib/utils';
import type { EvaluationSummary } from '@/lib/api';

interface EvaluationTableProps {
  evaluations: EvaluationSummary[];
  title?: string;
}

export function EvaluationTable({ evaluations, title = 'Recent Evaluations' }: EvaluationTableProps) {
  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl overflow-hidden">
      <div className="px-6 py-4 border-b border-dark-700/50">
        <h3 className="text-sm font-semibold text-white">{title}</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-dark-700/30">
              <th className="text-left px-6 py-3 text-xs font-medium text-dark-400 uppercase">Test Set</th>
              <th className="text-left px-6 py-3 text-xs font-medium text-dark-400 uppercase">Status</th>
              <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Score</th>
              <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Pass Rate</th>
              <th className="text-center px-6 py-3 text-xs font-medium text-dark-400 uppercase">Gate</th>
              <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Duration</th>
              <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-dark-700/30">
            {evaluations.map((ev) => (
              <tr key={ev.id} className="hover:bg-dark-700/20 transition-colors cursor-pointer">
                <td className="px-6 py-3 text-white font-medium">{ev.test_set_name}</td>
                <td className="px-6 py-3">
                  <span className={cn('px-2 py-0.5 rounded-full text-xs font-medium border', getStatusBg(ev.status))}>
                    {ev.status}
                  </span>
                </td>
                <td className={cn('px-6 py-3 text-right font-mono', getScoreColor(ev.overall_score))}>
                  {formatScore(ev.overall_score)}
                </td>
                <td className={cn('px-6 py-3 text-right font-mono', getScoreColor(ev.pass_rate))}>
                  {formatScore(ev.pass_rate)}
                </td>
                <td className="px-6 py-3 text-center">
                  {ev.quality_gate_result ? (
                    <span className={cn(
                      'px-2 py-0.5 rounded-full text-xs font-medium border',
                      getStatusBg(ev.quality_gate_result)
                    )}>
                      {ev.quality_gate_result}
                    </span>
                  ) : (
                    <span className="text-dark-500">—</span>
                  )}
                </td>
                <td className="px-6 py-3 text-right text-dark-300 font-mono text-xs">
                  {formatDuration(ev.duration_seconds)}
                </td>
                <td className="px-6 py-3 text-right text-dark-400 text-xs">
                  {formatDate(ev.created_at)}
                </td>
              </tr>
            ))}
            {evaluations.length === 0 && (
              <tr>
                <td colSpan={7} className="px-6 py-8 text-center text-dark-500">
                  No evaluations yet. Trigger one to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
