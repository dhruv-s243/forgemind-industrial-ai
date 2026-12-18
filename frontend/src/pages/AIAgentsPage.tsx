import React, { useEffect, useState } from "react";
import { Bot, Check, Play, X } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import type { AgentExecution, AgentInfo, PaginatedResponse } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function AIAgentsPage() {
  const { hasPermission } = useAuth();
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [executions, setExecutions] = useState<AgentExecution[]>([]);
  const [query, setQuery] = useState("Why is production delayed?");
  const [targetAgent, setTargetAgent] = useState("auto");
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, eRes] = await Promise.all([
        api.get<AgentInfo[]>("/agents"),
        api.get<PaginatedResponse<AgentExecution>>("/agents/executions"),
      ]);
      setAgents(aRes.data);
      setExecutions(eRes.data.items);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setRunning(true);
    setError(null);
    try {
      await api.post("/agents/run", {
        query: query.trim(),
        target_agent: targetAgent === "auto" ? null : targetAgent,
      });
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRunning(false);
    }
  };

  const handleApprove = async (id: string, approved: boolean) => {
    try {
      await api.post(`/agents/executions/${id}/approve`, {
        approved,
        comment: approved ? "Approved via AI Agents console" : "Rejected by reviewer",
      });
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="LangGraph Multi-Agent Orchestrator"
        subtitle="Inspect specialized industrial agents, execution traces, and human-in-the-loop approvals."
      />

      {error && <ErrorBanner message={error} />}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((ag) => (
          <div key={ag.name} className="rounded-xl border border-navy-700 bg-navy-900 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <Bot className="h-4 w-4 text-blue-400" />
              <span>{ag.display_name}</span>
            </div>
            <p className="mt-1.5 text-xs text-slate-400">{ag.description}</p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {ag.data_sources.map((ds) => (
                <span
                  key={ds}
                  className="rounded bg-navy-800 px-2 py-0.5 text-[11px] text-cyan-300 border border-navy-600"
                >
                  {ds}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      <form
        onSubmit={handleRun}
        className="flex flex-wrap items-center gap-3 rounded-xl border border-navy-700 bg-navy-900 p-4"
      >
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="min-w-[260px] flex-1 rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          placeholder="Run multi-agent workflow..."
        />
        <select
          value={targetAgent}
          onChange={(e) => setTargetAgent(e.target.value)}
          className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
        >
          <option value="auto">Supervisor Auto-Route</option>
          {agents.map((ag) => (
            <option key={ag.name} value={ag.name}>
              {ag.display_name}
            </option>
          ))}
        </select>
        <button
          type="submit"
          disabled={running}
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
        >
          <Play className="h-4 w-4" />
          <span>{running ? "Executing..." : "Execute Agent Graph"}</span>
        </button>
      </form>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-4">
          {executions.map((ex) => (
            <div key={ex.id} className="rounded-xl border border-navy-700 bg-navy-900 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-semibold text-white">{ex.query}</div>
                  <div className="text-xs text-slate-400">
                    Route: <span className="text-cyan-300">{ex.supervisor_route}</span> •{" "}
                    {ex.duration_ms} ms
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusPill status={ex.status} />
                  {ex.requires_approval &&
                    ex.approval_status === "pending_approval" &&
                    hasPermission("agents:approve") && (
                      <>
                        <button
                          onClick={() => void handleApprove(ex.id, true)}
                          className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-emerald-500"
                        >
                          <Check className="h-3.5 w-3.5" /> Approve
                        </button>
                        <button
                          onClick={() => void handleApprove(ex.id, false)}
                          className="inline-flex items-center gap-1 rounded bg-rose-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-rose-500"
                        >
                          <X className="h-3.5 w-3.5" /> Reject
                        </button>
                      </>
                    )}
                </div>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                {ex.trace_steps.map((t, idx) => (
                  <span
                    key={idx}
                    className="rounded-md border border-navy-700 bg-navy-950 px-2.5 py-1 text-[11px] text-slate-300"
                  >
                    <strong>{t.step}:</strong> {t.detail}
                  </span>
                ))}
              </div>

              {ex.final_answer && (
                <p className="mt-3 whitespace-pre-wrap rounded-lg border border-navy-800 bg-navy-950/70 p-3 text-xs text-slate-200">
                  {ex.final_answer}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
