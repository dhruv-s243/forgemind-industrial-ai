import React, { useEffect, useState } from "react";
import { Activity, Save } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import type { SAPConfig, SAPHealth } from "../types/api";
import { DataSourceBadge, ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function SAPSettingsPage() {
  const { hasPermission } = useAuth();
  const [health, setHealth] = useState<SAPHealth | null>(null);
  const [config, setConfig] = useState<SAPConfig | null>(null);
  const [logs, setLogs] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [hRes, cRes] = await Promise.all([
        api.get<SAPHealth>("/sap/health"),
        api.get<SAPConfig[]>("/sap/config"),
      ]);
      setHealth(hRes.data);
      if (cRes.data.length > 0) setConfig(cRes.data[0]);
      if (hasPermission("audit:read")) {
        const lRes = await api.get("/sap/logs");
        setLogs(lRes.data.items || []);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!config) return;
    setSaving(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await api.post<SAPConfig>("/sap/config", config);
      setConfig(res.data);
      setStatusMsg("SAP configuration updated.");
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setError(null);
    setStatusMsg(null);
    try {
      const res = await api.post<SAPHealth>("/sap/config/test");
      setHealth(res.data);
      setStatusMsg(`Health check: ${res.data.status} — ${res.data.message}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="SAP S/4HANA Integration Settings"
        subtitle="Configure read-only SAP OData endpoints or MockSAPAdapter for development."
        right={
          health && <DataSourceBadge isSimulated={health.is_simulated} source={health.data_source} />
        }
      />

      {error && <ErrorBanner message={error} />}
      {statusMsg && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">
          {statusMsg}
        </div>
      )}

      {health && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-navy-700 bg-navy-900 p-4">
          <div className="space-y-1 text-sm">
            <div className="flex items-center gap-2 font-medium text-white">
              <Activity className="h-4 w-4 text-blue-400" />
              <span>Adapter Mode: {health.adapter_mode.toUpperCase()}</span>
              <StatusPill status={health.status} />
            </div>
            <p className="text-xs text-slate-400">{health.message}</p>
          </div>
          {hasPermission("sap:config") && (
            <button
              onClick={() => void handleTest()}
              className="rounded-lg border border-blue-500/40 bg-blue-600/20 px-4 py-2 text-xs font-semibold text-blue-300 hover:bg-blue-600/30"
            >
              Test Connection
            </button>
          )}
        </div>
      )}

      {config && (
        <form
          onSubmit={handleSave}
          className="grid grid-cols-1 gap-4 rounded-xl border border-navy-700 bg-navy-900 p-5 md:grid-cols-2"
        >
          <div>
            <label className="mb-1 block text-xs text-slate-400">Adapter Mode</label>
            <select
              disabled={!hasPermission("sap:config")}
              value={config.adapter_mode}
              onChange={(e) =>
                setConfig({ ...config, adapter_mode: e.target.value as "mock" | "odata" })
              }
              className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            >
              <option value="mock">MockSAPAdapter (Simulated)</option>
              <option value="odata">Real SAP S/4HANA OData</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Base URL</label>
            <input
              disabled={!hasPermission("sap:config")}
              value={config.base_url}
              onChange={(e) => setConfig({ ...config, base_url: e.target.value })}
              className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">MM Service Path</label>
            <input
              disabled={!hasPermission("sap:config")}
              value={config.mm_service_path}
              onChange={(e) => setConfig({ ...config, mm_service_path: e.target.value })}
              className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">PP Service Path</label>
            <input
              disabled={!hasPermission("sap:config")}
              value={config.pp_service_path}
              onChange={(e) => setConfig({ ...config, pp_service_path: e.target.value })}
              className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">PM Service Path</label>
            <input
              disabled={!hasPermission("sap:config")}
              value={config.pm_service_path}
              onChange={(e) => setConfig({ ...config, pm_service_path: e.target.value })}
              className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Auth Type &amp; Client</label>
            <div className="grid grid-cols-2 gap-2">
              <select
                disabled={!hasPermission("sap:config")}
                value={config.auth_type}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    auth_type: e.target.value as "basic" | "oauth2" | "api_key",
                  })
                }
                className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
              >
                <option value="basic">Basic Auth (Env)</option>
                <option value="api_key">API Key (Env)</option>
                <option value="oauth2">OAuth2 (Env)</option>
              </select>
              <input
                disabled={!hasPermission("sap:config")}
                value={config.sap_client}
                onChange={(e) => setConfig({ ...config, sap_client: e.target.value })}
                className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          {hasPermission("sap:config") && (
            <div className="md:col-span-2">
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
              >
                <Save className="h-4 w-4" />
                <span>{saving ? "Saving..." : "Save SAP Profile"}</span>
              </button>
            </div>
          )}
        </form>
      )}

      {logs.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-navy-700 bg-navy-950/60 text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Domain</th>
                <th className="px-4 py-2.5">Endpoint</th>
                <th className="px-4 py-2.5">Mode</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {logs.map((l) => (
                <tr key={String(l.id)}>
                  <td className="px-4 py-2 font-medium text-white">{String(l.domain)}</td>
                  <td className="px-4 py-2 text-slate-300">{String(l.endpoint)}</td>
                  <td className="px-4 py-2 text-slate-400">
                    {l.is_simulated ? "Simulated" : "OData"}
                  </td>
                  <td className="px-4 py-2">
                    <StatusPill status={l.success ? "HEALTHY" : "FAILED"} />
                  </td>
                  <td className="px-4 py-2 text-slate-300">{String(l.latency_ms)} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
