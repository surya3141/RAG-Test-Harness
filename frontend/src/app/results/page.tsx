'use client';

import { useEffect, useState, useCallback } from 'react';
import { fetchEvaluations, fetchEvaluationResults } from '@/lib/api';
import type { EvaluationSummary, CaseResultOut, DiffResult } from '@/lib/api';
import { DiffViewer } from '@/components/DiffViewer';
import { MetricsRadar } from '@/components/MetricsRadar';
import { formatScore } from '@/lib/utils';

export default function ResultsPage() {
  const [evaluations, setEvaluations] = useState<EvaluationSummary[]>([]);
  const [selectedEval, setSelectedEval] = useState<string>('');
  const [results, setResults] = useState<CaseResultOut[]>([]);
  const [selectedResult, setSelectedResult] = useState<CaseResultOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingResults, setLoadingResults] = useState(false);
  const [filter, setFilter] = useState<'all' | 'pass' | 'fail'>('all');

  useEffect(() => {
    async function load() {
      try {
        const res = await fetchEvaluations(0, 50);
        setEvaluations(res.items.filter((e) => e.status === 'completed'));
      } catch (err) {
        console.error('Failed to load evaluations:', err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const loadResults = useCallback(async (evalId: string) => {
    setLoadingResults(true);
    setSelectedResult(null);
    try {
      const res = await fetchEvaluationResults(evalId);
      setResults(res);
    } catch (err) {
      console.error('Failed to load results:', err);
    } finally {
      setLoadingResults(false);
    }
  }, []);

  const handleSelectEval = (evalId: string) => {
    setSelectedEval(evalId);
    if (evalId) loadResults(evalId);
    else setResults([]);
  };

  const filteredResults = results.filter((r) => {
    if (filter === 'pass') return r.passed;
    if (filter === 'fail') return !r.passed;
    return true;
  });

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
        <h1 className="text-2xl font-bold text-white">Results</h1>
        <p className="text-dark-400 mt-1">Browse evaluation results and compare outputs</p>
      </div>

      <div className="flex gap-4">
        <select
          value={selectedEval}
          onChange={(e) => handleSelectEval(e.target.value)}
          className="flex-1 px-3 py-2 bg-dark-800/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
        >
          <option value="">Select an evaluation...</option>
          {evaluations.map((ev) => (
            <option key={ev.id} value={ev.id}>
              {ev.name || `Eval ${ev.id.slice(0, 8)}`} — {formatScore(ev.overall_score)} — {new Date(ev.created_at).toLocaleDateString()}
            </option>
          ))}
        </select>

        <div className="flex bg-dark-800/50 border border-dark-700/50 rounded-lg overflow-hidden">
          {(['all', 'pass', 'fail'] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-2 text-xs font-medium transition-colors ${
                filter === f
                  ? 'bg-indigo-600 text-white'
                  : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
              }`}
            >
              {f === 'all' ? `All (${results.length})` : f === 'pass' ? `Pass (${results.filter((r) => r.passed).length})` : `Fail (${results.filter((r) => !r.passed).length})`}
            </button>
          ))}
        </div>
      </div>

      {loadingResults && (
        <div className="flex items-center justify-center h-32">
          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-indigo-500" />
        </div>
      )}

      {!loadingResults && selectedEval && (
        <div className="grid grid-cols-12 gap-4">
          {/* Results list */}
          <div className="col-span-4 space-y-2 max-h-[70vh] overflow-y-auto pr-2">
            {filteredResults.map((r) => (
              <button
                key={r.id}
                onClick={() => setSelectedResult(r)}
                className={`w-full text-left p-3 rounded-lg border transition-colors ${
                  selectedResult?.id === r.id
                    ? 'bg-indigo-900/30 border-indigo-500/50'
                    : 'bg-dark-800/50 border-dark-700/50 hover:border-dark-600'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm text-white font-medium truncate max-w-[70%]">
                    {r.question?.slice(0, 60) || `Case ${r.test_case_id.slice(0, 8)}`}
                  </span>
                  <span className={`text-xs px-1.5 py-0.5 rounded ${r.passed ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
                    {r.passed ? 'PASS' : 'FAIL'}
                  </span>
                </div>
                <div className="text-xs text-dark-500">
                  Score: {formatScore(r.overall_score)} · {r.failure_reasons?.length || 0} issues
                </div>
              </button>
            ))}
            {filteredResults.length === 0 && (
              <div className="text-center text-dark-400 text-sm py-8">No results match filter</div>
            )}
          </div>

          {/* Detail panel */}
          <div className="col-span-8 space-y-4">
            {selectedResult ? (
              <>
                <MetricsRadar
                  metrics={{
                    grounding_score: selectedResult.grounding_score,
                    correctness_score: selectedResult.correctness_score,
                    relevancy_score: selectedResult.relevancy_score,
                    hallucination_score: selectedResult.hallucination_score,
                    faithfulness_score: selectedResult.faithfulness_score,
                    overall_score: selectedResult.overall_score,
                  }}
                  title="Case Metrics"
                />

                <DiffViewer
                  expected={selectedResult.expected_answer || ''}
                  actual={selectedResult.actual_answer || ''}
                  diffResult={selectedResult.diff_result || undefined}
                  failureReasons={selectedResult.failure_reasons || undefined}
                />

                {selectedResult.retrieved_contexts && selectedResult.retrieved_contexts.length > 0 && (
                  <div className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-5">
                    <h3 className="text-sm font-semibold text-white mb-3">Retrieved Contexts</h3>
                    <div className="space-y-2">
                      {selectedResult.retrieved_contexts.map((ctx, i) => (
                        <div key={i} className="p-3 bg-dark-900/50 rounded-lg text-xs text-dark-300 font-mono whitespace-pre-wrap">
                          {ctx}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="flex items-center justify-center h-64 text-dark-400 text-sm">
                Select a result to view details
              </div>
            )}
          </div>
        </div>
      )}

      {!selectedEval && (
        <div className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-12 text-center">
          <p className="text-dark-400">Select a completed evaluation to browse results</p>
        </div>
      )}
    </div>
  );
}
