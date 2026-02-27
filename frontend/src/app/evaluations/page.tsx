'use client';

import { useEffect, useState, useCallback } from 'react';
import { fetchEvaluations, triggerEvaluation, fetchTestSets } from '@/lib/api';
import type { EvaluationSummary, TestSetOut } from '@/lib/api';
import { EvaluationTable } from '@/components/EvaluationTable';

export default function EvaluationsPage() {
  const [evaluations, setEvaluations] = useState<EvaluationSummary[]>([]);
  const [testSets, setTestSets] = useState<TestSetOut[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showTrigger, setShowTrigger] = useState(false);
  const [triggering, setTriggering] = useState(false);
  const [selectedTestSet, setSelectedTestSet] = useState('');
  const [evalName, setEvalName] = useState('');
  const pageSize = 20;

  const load = useCallback(async () => {
    try {
      const [evalRes, tsRes] = await Promise.all([
        fetchEvaluations(page * pageSize, pageSize),
        fetchTestSets(0, 100),
      ]);
      setEvaluations(evalRes.items);
      setTotal(evalRes.total);
      setTestSets(tsRes.items);
    } catch (err) {
      console.error('Failed to load evaluations:', err);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(); }, [load]);

  const handleTrigger = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTestSet) return;
    setTriggering(true);
    try {
      await triggerEvaluation({
        test_set_id: selectedTestSet,
        name: evalName || undefined,
      });
      setShowTrigger(false);
      setSelectedTestSet('');
      setEvalName('');
      await load();
    } catch (err) {
      console.error('Failed to trigger evaluation:', err);
    } finally {
      setTriggering(false);
    }
  };

  const totalPages = Math.ceil(total / pageSize);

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
          <h1 className="text-2xl font-bold text-white">Evaluations</h1>
          <p className="text-dark-400 mt-1">{total} total evaluations</p>
        </div>
        <button
          onClick={() => setShowTrigger(!showTrigger)}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {showTrigger ? 'Cancel' : 'Run Evaluation'}
        </button>
      </div>

      {showTrigger && (
        <form onSubmit={handleTrigger} className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Test Set *</label>
            <select
              required
              value={selectedTestSet}
              onChange={(e) => setSelectedTestSet(e.target.value)}
              className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select a test set...</option>
              {testSets.map((ts) => (
                <option key={ts.id} value={ts.id}>{ts.name} ({ts.case_count ?? 0} cases)</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Evaluation Name (optional)</label>
            <input
              type="text"
              value={evalName}
              onChange={(e) => setEvalName(e.target.value)}
              className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="e.g., Pre-release check v2.1"
            />
          </div>
          <button
            type="submit"
            disabled={triggering || !selectedTestSet}
            className="px-4 py-2 bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            {triggering ? 'Triggering...' : 'Start Evaluation'}
          </button>
        </form>
      )}

      <EvaluationTable evaluations={evaluations} />

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage(Math.max(0, page - 1))}
            disabled={page === 0}
            className="px-3 py-1.5 text-sm bg-dark-700 hover:bg-dark-600 disabled:opacity-40 text-dark-200 rounded-lg transition-colors"
          >
            Previous
          </button>
          <span className="text-dark-400 text-sm">
            Page {page + 1} of {totalPages}
          </span>
          <button
            onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
            disabled={page >= totalPages - 1}
            className="px-3 py-1.5 text-sm bg-dark-700 hover:bg-dark-600 disabled:opacity-40 text-dark-200 rounded-lg transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
