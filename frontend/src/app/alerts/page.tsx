'use client';

import { useEffect, useState, useCallback } from 'react';
import { fetchDashboardAlerts, acknowledgeAlert } from '@/lib/api';
import type { AlertOut } from '@/lib/api';

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<AlertOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'critical' | 'warning' | 'info'>('all');

  const load = useCallback(async () => {
    try {
      const res = await fetchDashboardAlerts(100);
      setAlerts(res);
    } catch (err) {
      console.error('Failed to load alerts:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleAcknowledge = async (id: string) => {
    try {
      await acknowledgeAlert(id);
      await load();
    } catch (err) {
      console.error('Failed to acknowledge alert:', err);
    }
  };

  const filteredAlerts = alerts.filter((a) => {
    if (filter === 'all') return true;
    return a.severity === filter;
  });

  const getSeverityStyles = (severity: string) => {
    switch (severity) {
      case 'critical':
        return { bg: 'bg-red-900/30', text: 'text-red-400', border: 'border-red-500/30', icon: '!!' };
      case 'warning':
        return { bg: 'bg-amber-900/30', text: 'text-amber-400', border: 'border-amber-500/30', icon: '!' };
      case 'info':
      default:
        return { bg: 'bg-blue-900/30', text: 'text-blue-400', border: 'border-blue-500/30', icon: 'i' };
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
          <h1 className="text-2xl font-bold text-white">Alerts</h1>
          <p className="text-dark-400 mt-1">
            {alerts.filter((a) => !a.acknowledged_at).length} unacknowledged alerts
          </p>
        </div>
        <div className="flex bg-dark-800/50 border border-dark-700/50 rounded-lg overflow-hidden">
          {(['all', 'critical', 'warning', 'info'] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-2 text-xs font-medium transition-colors capitalize ${
                filter === f
                  ? 'bg-indigo-600 text-white'
                  : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
              }`}
            >
              {f} ({f === 'all' ? alerts.length : alerts.filter((a) => a.severity === f).length})
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        {filteredAlerts.length === 0 ? (
          <div className="bg-dark-800/50 border border-dark-700/50 rounded-xl p-12 text-center">
            <p className="text-dark-400">No alerts match the current filter</p>
          </div>
        ) : (
          filteredAlerts.map((alert) => {
            const styles = getSeverityStyles(alert.severity);
            return (
              <div
                key={alert.id}
                className={`${styles.bg} border ${styles.border} rounded-xl p-5 ${
                  alert.acknowledged_at ? 'opacity-50' : ''
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${styles.bg} ${styles.text}`}>
                      {styles.icon}
                    </div>
                    <div>
                      <h3 className="text-white font-medium text-sm">{alert.title}</h3>
                      <p className="text-dark-300 text-sm mt-1">{alert.message}</p>
                      <div className="flex items-center gap-3 mt-2 text-xs text-dark-500">
                        <span className={`capitalize ${styles.text}`}>{alert.severity}</span>
                        <span>{new Date(alert.created_at).toLocaleString()}</span>
                        {alert.evaluation_id && (
                          <a href={`/results?eval=${alert.evaluation_id}`} className="text-indigo-400 hover:text-indigo-300">
                            View Evaluation
                          </a>
                        )}
                      </div>
                    </div>
                  </div>
                  {!alert.acknowledged_at && (
                    <button
                      onClick={() => handleAcknowledge(alert.id)}
                      className="px-3 py-1.5 text-xs bg-dark-700/50 hover:bg-dark-600/50 text-dark-300 rounded-lg transition-colors shrink-0"
                    >
                      Acknowledge
                    </button>
                  )}
                  {alert.acknowledged_at && (
                    <span className="px-3 py-1.5 text-xs text-dark-500">
                      Ack&apos;d {new Date(alert.acknowledged_at).toLocaleDateString()}
                    </span>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
