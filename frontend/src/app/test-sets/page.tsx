'use client';

import { useEffect, useState, useCallback } from 'react';
import { fetchTestSets, createTestSet, deleteTestSet } from '@/lib/api';
import type { TestSetOut } from '@/lib/api';

export default function TestSetsPage() {
  const [testSets, setTestSets] = useState<TestSetOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', tags: '' });
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await fetchTestSets(0, 100);
      setTestSets(res.items);
    } catch (err) {
      console.error('Failed to load test sets:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await createTestSet({
        name: form.name,
        description: form.description || undefined,
        tags: form.tags ? form.tags.split(',').map((t) => t.trim()) : undefined,
      });
      setForm({ name: '', description: '', tags: '' });
      setShowCreate(false);
      await load();
    } catch (err) {
      console.error('Failed to create test set:', err);
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this test set?')) return;
    try {
      await deleteTestSet(id);
      await load();
    } catch (err) {
      console.error('Failed to delete test set:', err);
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
          <h1 className="text-2xl font-bold text-white">Test Sets</h1>
          <p className="text-dark-400 mt-1">Manage your RAG evaluation test sets</p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {showCreate ? 'Cancel' : '+ New Test Set'}
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Name *</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="e.g., Product Knowledge Base v2"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Description</label>
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 h-20"
              placeholder="Optional description..."
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Tags (comma-separated)</label>
            <input
              type="text"
              value={form.tags}
              onChange={(e) => setForm({ ...form, tags: e.target.value })}
              className="w-full px-3 py-2 bg-dark-900/50 border border-dark-600 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="e.g., production, v2, knowledge-base"
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
          >
            {creating ? 'Creating...' : 'Create Test Set'}
          </button>
        </form>
      )}

      <div className="grid gap-4">
        {testSets.length === 0 ? (
          <div className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-12 text-center">
            <p className="text-dark-400">No test sets yet. Create your first one to get started.</p>
          </div>
        ) : (
          testSets.map((ts) => (
            <div key={ts.id} className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-5 hover:border-dark-600 transition-colors">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-white font-semibold">{ts.name}</h3>
                  {ts.description && <p className="text-dark-400 text-sm mt-1">{ts.description}</p>}
                  <div className="flex items-center gap-3 mt-3 text-xs text-dark-500">
                    <span>{ts.case_count ?? 0} test cases</span>
                    <span>Created {new Date(ts.created_at).toLocaleDateString()}</span>
                  </div>
                  {ts.tags && ts.tags.length > 0 && (
                    <div className="flex gap-1.5 mt-2">
                      {ts.tags.map((tag) => (
                        <span key={tag} className="px-2 py-0.5 bg-dark-700/50 text-dark-300 text-xs rounded-full">
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <a
                    href={`/test-sets/${ts.id}`}
                    className="px-3 py-1.5 text-xs bg-dark-700 hover:bg-dark-600 text-dark-200 rounded-lg transition-colors"
                  >
                    View Cases
                  </a>
                  <button
                    onClick={() => handleDelete(ts.id)}
                    className="px-3 py-1.5 text-xs bg-red-900/30 hover:bg-red-900/50 text-red-400 rounded-lg transition-colors"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
