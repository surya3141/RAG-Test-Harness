'use client';

import { useEffect, useState, useCallback } from 'react';
import { fetchQualityThresholds, createQualityThreshold, deleteQualityThreshold, updateQualityThreshold } from '@/lib/api';
import type { QualityThresholdOut } from '@/lib/api';

const METRIC_OPTIONS = [
  { value: 'grounding', label: 'Grounding' },
  { value: 'correctness', label: 'Correctness' },
  { value: 'hallucination', label: 'Hallucination' },
  { value: 'relevancy', label: 'Relevancy' },
  { value: 'faithfulness', label: 'Faithfulness' },
  { value: 'tool_accuracy', label: 'Tool Accuracy' },
  { value: 'overall', label: 'Overall Score' },
  { value: 'pass_rate', label: 'Pass Rate' },
];

export default function QualityGatesPage() {
  const [thresholds, setThresholds] = useState<QualityThresholdOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ metric_name: '', min_threshold: '', max_threshold: '', block_release: true });
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await fetchQualityThresholds();
      setThresholds(res);
    } catch (err) {
      console.error('Failed to load thresholds:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await createQualityThreshold({
        metric_name: form.metric_name,
        min_threshold: form.min_threshold ? parseFloat(form.min_threshold) : undefined,
        max_threshold: form.max_threshold ? parseFloat(form.max_threshold) : undefined,
        block_release: form.block_release,
      });
      setForm({ metric_name: '', min_threshold: '', max_threshold: '', block_release: true });
      setShowCreate(false);
      await load();
    } catch (err) {
      console.error('Failed to create threshold:', err);
    } finally {
      setSaving(false);
    }
  };

  const handleToggleBlock = async (t: QualityThresholdOut) => {
    try {
      await updateQualityThreshold(t.id, { block_release: !t.block_release });
      await load();
    } catch (err) {
      console.error('Failed to update threshold:', err);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this quality threshold?')) return;
    try {
      await deleteQualityThreshold(id);
      await load();
    } catch (err) {
      console.error('Failed to delete threshold:', err);
    }
  };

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
          <h1 className="text-2xl font-bold text-white">Quality Gates</h1>
          <p className="text-dark-400 mt-1">Configure thresholds that block releases when quality drops</p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {showCreate ? 'Cancel' : '+ New Threshold'}
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-dark-300 mb-1">Metric *</label>
              <select
                required
                value={form.metric_name}
                onChange={(e) => setForm({ ...form, metric_name: e.target.value })}
                className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="">Select metric...</option>
                {METRIC_OPTIONS.map((m) => (
                  <option key={m.value} value={m.value}>{m.label}</option>
                ))}
              </select>
            </div>
            <div className="flex items-end gap-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.block_release}
                  onChange={(e) => setForm({ ...form, block_release: e.target.checked })}
                  className="rounded border-dark-600 bg-dark-900/50 text-indigo-500 focus:ring-indigo-500"
                />
                <span className="text-sm text-dark-300">Block release on failure</span>
              </label>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-dark-300 mb-1">Min Threshold (0.0 – 1.0)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={form.min_threshold}
                onChange={(e) => setForm({ ...form, min_threshold: e.target.value })}
                className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                placeholder="e.g., 0.8"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-dark-300 mb-1">Max Threshold (0.0 – 1.0)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={form.max_threshold}
                onChange={(e) => setForm({ ...form, max_threshold: e.target.value })}
                className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                placeholder="e.g., 0.3 (for hallucination)"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            {saving ? 'Saving...' : 'Create Threshold'}
          </button>
        </form>
      )}

      <div className="bg-dark-800/50 border border-dark-700/50 rounded-xl overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-dark-700/50">
              <th className="text-left px-5 py-3 text-xs font-semibold text-dark-400 uppercase tracking-wider">Metric</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-dark-400 uppercase tracking-wider">Min</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-dark-400 uppercase tracking-wider">Max</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-dark-400 uppercase tracking-wider">Blocks Release</th>
              <th className="text-right px-5 py-3 text-xs font-semibold text-dark-400 uppercase tracking-wider">Actions</th>
            </tr>
          </thead>
          <tbody>
            {thresholds.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-5 py-12 text-center text-dark-400 text-sm">
                  No quality thresholds configured yet.
                </td>
              </tr>
            ) : (
              thresholds.map((t) => (
                <tr key={t.id} className="border-b border-dark-700/30 hover:bg-dark-700/20 transition-colors">
                  <td className="px-5 py-3 text-sm text-white font-medium capitalize">{t.metric_name.replace('_', ' ')}</td>
                  <td className="px-5 py-3 text-sm text-dark-300">
                    {t.min_threshold !== null ? `≥ ${(t.min_threshold * 100).toFixed(0)}%` : '—'}
                  </td>
                  <td className="px-5 py-3 text-sm text-dark-300">
                    {t.max_threshold !== null ? `≤ ${(t.max_threshold * 100).toFixed(0)}%` : '—'}
                  </td>
                  <td className="px-5 py-3">
                    <button
                      onClick={() => handleToggleBlock(t)}
                      className={`text-xs px-2 py-1 rounded-full font-medium ${
                        t.block_release
                          ? 'bg-red-900/30 text-red-400'
                          : 'bg-dark-700/50 text-dark-400'
                      }`}
                    >
                      {t.block_release ? 'Blocking' : 'Advisory'}
                    </button>
                  </td>
                  <td className="px-5 py-3 text-right">
                    <button
                      onClick={() => handleDelete(t.id)}
                      className="text-xs text-red-400 hover:text-red-300 transition-colors"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
