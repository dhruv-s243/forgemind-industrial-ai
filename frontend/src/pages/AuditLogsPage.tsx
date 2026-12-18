import { useEffect, useState } from "react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { AuditLogItem, PaginatedResponse } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get<PaginatedResponse<AuditLogItem>>("/audit-logs", {
          params: { action: actionFilter || undefined, page_size: 50 },
        });
        setLogs(res.data.items);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [actionFilter]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Security & Operations Audit Logs"
        subtitle="Immutable record of authentication, document governance, SAP queries, and agent approvals."
      />
      <input
        type="text"
        value={actionFilter}
        onChange={(e) => setActionFilter(e.target.value)}
        placeholder="Filter by action (e.g. auth.login, document.upload)..."
        className="w-full max-w-md rounded-lg border border-navy-600 bg-navy-900 px-3 py-2 text-sm text-white"
      />
      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-navy-700 bg-navy-950/60 uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-400">
                    {new Date(l.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-white">{l.username || "system"}</td>
                  <td className="px-4 py-2.5 font-mono text-cyan-300">{l.action}</td>
                  <td className="px-4 py-2.5 text-slate-300">{l.resource_type}</td>
                  <td className="px-4 py-2.5">
                    <StatusPill status={l.status} />
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[11px] text-slate-400">
                    {JSON.stringify(l.details)}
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
