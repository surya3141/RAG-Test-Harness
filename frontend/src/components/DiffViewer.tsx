'use client';

import { cn } from '@/lib/utils';

interface DiffViewerProps {
  expected: string | null;
  actual: string | null;
  diffText: string | null;
  diffData: Record<string, unknown> | null;
  testCaseName: string;
  query: string;
  passed: boolean | null;
  failureReasons: string[] | null;
}

export function DiffViewer({
  expected,
  actual,
  diffText,
  diffData,
  testCaseName,
  query,
  passed,
  failureReasons,
}: DiffViewerProps) {
  return (
    <div className="bg-dark-800/50 backdrop-blur-sm border border-dark-700/50 rounded-xl overflow-hidden">
      {/* Header */}
      <div className="px-6 py-4 border-b border-dark-700/50 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-white">{testCaseName}</h3>
          <p className="text-xs text-dark-400 mt-1 line-clamp-1">{query}</p>
        </div>
        <span
          className={cn(
            'px-3 py-1 rounded-full text-xs font-medium border',
            passed
              ? 'bg-green-500/10 text-green-400 border-green-500/20'
              : 'bg-red-500/10 text-red-400 border-red-500/20'
          )}
        >
          {passed ? 'PASSED' : 'FAILED'}
        </span>
      </div>

      {/* Side-by-side diff */}
      <div className="grid grid-cols-2 divide-x divide-dark-700/30">
        {/* Expected */}
        <div className="p-4">
          <p className="text-xs font-medium text-dark-400 uppercase mb-2">Expected</p>
          <div className="bg-dark-900/50 rounded-lg p-3 text-sm text-dark-200 font-mono whitespace-pre-wrap max-h-64 overflow-y-auto">
            {expected || <span className="text-dark-500 italic">No expected answer</span>}
          </div>
        </div>

        {/* Actual */}
        <div className="p-4">
          <p className="text-xs font-medium text-dark-400 uppercase mb-2">Actual</p>
          <div className="bg-dark-900/50 rounded-lg p-3 text-sm text-dark-200 font-mono whitespace-pre-wrap max-h-64 overflow-y-auto">
            {actual || <span className="text-dark-500 italic">No response</span>}
          </div>
        </div>
      </div>

      {/* Unified diff */}
      {diffText && (
        <div className="px-6 py-4 border-t border-dark-700/30">
          <p className="text-xs font-medium text-dark-400 uppercase mb-2">Unified Diff</p>
          <pre className="bg-dark-900/50 rounded-lg p-3 text-xs font-mono overflow-x-auto max-h-48 overflow-y-auto">
            {diffText.split('\n').map((line, i) => (
              <div
                key={i}
                className={cn(
                  line.startsWith('+') && !line.startsWith('+++') ? 'diff-addition' :
                  line.startsWith('-') && !line.startsWith('---') ? 'diff-deletion' :
                  line.startsWith('@@') ? 'text-purple-400' :
                  'text-dark-300'
                )}
              >
                {line}
              </div>
            ))}
          </pre>
        </div>
      )}

      {/* Diff stats */}
      {diffData && (
        <div className="px-6 py-3 border-t border-dark-700/30 flex items-center gap-4 text-xs">
          <span className="text-dark-400">
            Similarity: <span className="text-white font-mono">{((diffData.similarity_ratio as number) * 100).toFixed(1)}%</span>
          </span>
          <span className="text-green-400">
            +{diffData.additions as number} additions
          </span>
          <span className="text-red-400">
            -{diffData.deletions as number} deletions
          </span>
          <span className="text-dark-400">
            {diffData.total_changes as number} changes
          </span>
        </div>
      )}

      {/* Failure reasons */}
      {failureReasons && failureReasons.length > 0 && (
        <div className="px-6 py-3 border-t border-dark-700/30">
          <p className="text-xs font-medium text-red-400 uppercase mb-2">Failure Reasons</p>
          <ul className="space-y-1">
            {failureReasons.map((reason, i) => (
              <li key={i} className="text-xs text-red-300 flex items-start gap-2">
                <span className="text-red-500 mt-0.5">•</span>
                {reason}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
