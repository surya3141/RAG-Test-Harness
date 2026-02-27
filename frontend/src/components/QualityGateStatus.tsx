'use client';

import { cn } from '@/lib/utils';

interface QualityGateDetail {
  metric: string;
  name: string;
  score: number | null;
  min_threshold: number;
  max_threshold: number | null;
  passed: boolean;
  skipped: boolean;
  is_blocking: boolean;
}

interface QualityGateStatusProps {
  result: string;
  releaseBlocked: boolean;
  details: QualityGateDetail[];
}

export function QualityGateStatus({ result, releaseBlocked, details }: QualityGateStatusProps) {
  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl overflow-hidden">
      {/* Header */}
      <div className={cn(
        'px-6 py-4 border-b',
        result === 'passed' ? 'border-green-500/30 bg-green-500/5' :
        result === 'failed' ? 'border-red-500/30 bg-red-500/5' :
        result === 'warning' ? 'border-amber-500/30 bg-amber-500/5' :
        'border-dark-700/50'
      )}>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-white">Quality Gate</h3>
            <p className="text-xs text-dark-400 mt-1">
              {releaseBlocked
                ? 'Release BLOCKED — quality thresholds not met'
                : result === 'passed'
                  ? 'All quality thresholds met'
                  : result === 'warning'
                    ? 'Some non-blocking thresholds not met'
                    : 'Quality gate skipped'}
            </p>
          </div>
          <span className={cn(
            'px-3 py-1.5 rounded-lg text-sm font-bold uppercase',
            result === 'passed' ? 'bg-green-500/20 text-green-400' :
            result === 'failed' ? 'bg-red-500/20 text-red-400' :
            result === 'warning' ? 'bg-amber-500/20 text-amber-400' :
            'bg-dark-700/50 text-dark-400'
          )}>
            {result}
          </span>
        </div>
      </div>

      {/* Details table */}
      {details.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-dark-700/30">
                <th className="text-left px-6 py-3 text-xs font-medium text-dark-400 uppercase">Metric</th>
                <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Score</th>
                <th className="text-right px-6 py-3 text-xs font-medium text-dark-400 uppercase">Threshold</th>
                <th className="text-center px-6 py-3 text-xs font-medium text-dark-400 uppercase">Status</th>
                <th className="text-center px-6 py-3 text-xs font-medium text-dark-400 uppercase">Blocking</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-700/30">
              {details.map((d, i) => (
                <tr key={i} className="hover:bg-dark-700/20">
                  <td className="px-6 py-3 text-white">{d.name}</td>
                  <td className="px-6 py-3 text-right font-mono">
                    {d.score !== null ? `${(d.score * 100).toFixed(1)}%` : '—'}
                  </td>
                  <td className="px-6 py-3 text-right font-mono text-dark-400">
                    {d.max_threshold !== null
                      ? `≤ ${(d.max_threshold * 100).toFixed(0)}%`
                      : `≥ ${(d.min_threshold * 100).toFixed(0)}%`}
                  </td>
                  <td className="px-6 py-3 text-center">
                    {d.skipped ? (
                      <span className="text-dark-500 text-xs">Skipped</span>
                    ) : d.passed ? (
                      <span className="text-green-400 text-xs font-medium">PASS</span>
                    ) : (
                      <span className="text-red-400 text-xs font-medium">FAIL</span>
                    )}
                  </td>
                  <td className="px-6 py-3 text-center">
                    {d.is_blocking ? (
                      <span className="text-red-400 text-xs">Yes</span>
                    ) : (
                      <span className="text-dark-500 text-xs">No</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
