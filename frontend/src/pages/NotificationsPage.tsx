import { useEffect, useState } from "react";
import { BellRing, CheckCheck } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { NotificationItem } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/notifications");
      setItems(res.data.items || []);
      setUnread(res.data.unread_count || 0);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleCheckAlerts = async () => {
    setError(null);
    try {
      await api.post("/notifications/check-alerts");
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const markRead = async (id: string) => {
    try {
      await api.patch(`/notifications/${id}/read`);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications & Operational Alerts"
        subtitle={`Low-stock thresholds, SAP integration alerts, and background worker notices (${unread} unread).`}
        right={
          <button
            onClick={() => void handleCheckAlerts()}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-500"
          >
            <BellRing className="h-4 w-4" /> Evaluate Live Alerts
          </button>
        }
      />

      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 rounded-xl border p-4 ${
                n.is_read
                  ? "border-navy-800 bg-navy-900/50 opacity-75"
                  : "border-navy-600 bg-navy-900"
              }`}
            >
              <div>
                <div className="flex items-center gap-2">
                  <StatusPill status={n.severity} />
                  <span className="text-sm font-semibold text-white">{n.title}</span>
                </div>
                <p className="mt-1 text-sm text-slate-300">{n.message}</p>
                <div className="mt-1.5 text-xs text-slate-500">
                  Source: {n.source} • {new Date(n.created_at).toLocaleString()}
                </div>
              </div>
              {!n.is_read && (
                <button
                  onClick={() => void markRead(n.id)}
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-navy-600 bg-navy-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-navy-700"
                >
                  <CheckCheck className="h-3.5 w-3.5 text-emerald-400" /> Mark Read
                </button>
              )}
            </div>
          ))}
          {items.length === 0 && (
            <div className="rounded-xl border border-navy-700 bg-navy-900 p-8 text-center text-sm text-slate-400">
              No notifications yet. Click &quot;Evaluate Live Alerts&quot; to inspect SAP thresholds.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
