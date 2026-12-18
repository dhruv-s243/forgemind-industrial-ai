import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  Bot,
  Boxes,
  Factory,
  MessageSquareCode,
  UploadCloud,
  Wrench,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, extractErrorMessage } from "../services/apiClient";
import {
  DataSourceBadge,
  ErrorBanner,
  LoadingSpinner,
  PageHeader,
  StatCard,
} from "../components/UI";

interface OverviewResponse {
  kpis: {
    production_achievement_pct: number;
    active_production_orders: number;
    delayed_production_orders: number;
    low_stock_materials: number;
    open_maintenance_orders: number;
    equipment_count: number;
    indexed_documents: number;
    total_ai_queries: number;
  };
  is_simulated: boolean;
  data_source: string;
}

export function DashboardPage() {
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [prodTrends, setProdTrends] = useState<Array<Record<string, unknown>>>([]);
  const [stockLevels, setStockLevels] = useState<Array<Record<string, unknown>>>([]);
  const [aiStats, setAiStats] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [ov, prod, inv, ai] = await Promise.all([
          api.get<OverviewResponse>("/analytics/overview"),
          api.get("/analytics/production?period=daily"),
          api.get("/analytics/inventory"),
          api.get("/analytics/ai"),
        ]);
        setOverview(ov.data);
        setProdTrends(prod.data.trends || []);
        setStockLevels(inv.data.stock_levels || []);
        setAiStats(ai.data.summary || null);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, []);

  if (loading) return <LoadingSpinner label="Loading ForgeMind AI telemetry..." />;
  if (error) return <ErrorBanner message={error} />;
  if (!overview) return null;

  const { kpis } = overview;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Operations Dashboard"
        subtitle="Real-time plant intelligence synthesized from SAP ERP telemetry & Enterprise RAG."
        right={
          <DataSourceBadge isSimulated={overview.is_simulated} source={overview.data_source} />
        }
      />

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Production Achievement"
          value={`${kpis.production_achievement_pct}%`}
          hint={`${kpis.delayed_production_orders} delayed of ${kpis.active_production_orders} active orders`}
          accent="blue"
          icon={<Factory className="h-5 w-5" />}
        />
        <StatCard
          label="Low-Stock Alerts"
          value={kpis.low_stock_materials}
          hint="Materials below SAP reorder point"
          accent={kpis.low_stock_materials > 0 ? "amber" : "emerald"}
          icon={<Boxes className="h-5 w-5" />}
        />
        <StatCard
          label="Open Maintenance"
          value={kpis.open_maintenance_orders}
          hint={`Monitoring ${kpis.equipment_count} critical plant assets`}
          accent="rose"
          icon={<Wrench className="h-5 w-5" />}
        />
        <StatCard
          label="AI & RAG Queries"
          value={kpis.total_ai_queries}
          hint={`${kpis.indexed_documents} docs indexed • ${String(aiStats?.avg_latency_ms ?? 0)} ms avg`}
          accent="cyan"
          icon={<Bot className="h-5 w-5" />}
        />
      </div>

      {/* Quick Launch Action Strip */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <Link
          to="/assistant"
          className="glass-panel group flex items-center justify-between p-4 transition hover:border-cyan-400/40"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/15 text-cyan-400">
              <MessageSquareCode className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-white">Ask ForgeMind Copilot</div>
              <div className="text-xs text-slate-400">Query SAP &amp; SOPs with citations</div>
            </div>
          </div>
          <ArrowUpRight className="h-4 w-4 text-slate-500 transition group-hover:text-cyan-400" />
        </Link>

        <Link
          to="/documents"
          className="glass-panel group flex items-center justify-between p-4 transition hover:border-blue-400/40"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 text-blue-400">
              <UploadCloud className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-white">Ingest Documents &amp; OCR</div>
              <div className="text-xs text-slate-400">Index PDFs, spreadsheets &amp; scans</div>
            </div>
          </div>
          <ArrowUpRight className="h-4 w-4 text-slate-500 transition group-hover:text-blue-400" />
        </Link>

        <Link
          to="/agents"
          className="glass-panel group flex items-center justify-between p-4 transition hover:border-amber-400/40"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-white">Inspect Agent Traces</div>
              <div className="text-xs text-slate-400">Review routing &amp; pending approvals</div>
            </div>
          </div>
          <ArrowUpRight className="h-4 w-4 text-slate-500 transition group-hover:text-amber-400" />
        </Link>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-panel p-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">
                Production Planned vs. Actual Output
              </h2>
              <p className="text-xs text-slate-400">Active SAP PP work-order fulfillment</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={prodTrends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#070D1A",
                    borderColor: "rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    color: "#F8FAFC",
                  }}
                />
                <Bar dataKey="planned" fill="#3B82F6" name="Planned" radius={[6, 6, 0, 0]} />
                <Bar dataKey="actual" fill="#10B981" name="Actual" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-panel p-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">
                Inventory Available vs. Reorder Threshold
              </h2>
              <p className="text-xs text-slate-400">SAP MM material stock health overview</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stockLevels}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="material_id" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#070D1A",
                    borderColor: "rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    color: "#F8FAFC",
                  }}
                />
                <Bar dataKey="available" fill="#06B6D4" name="Available" radius={[6, 6, 0, 0]} />
                <Bar
                  dataKey="reorder_point"
                  fill="#F59E0B"
                  name="Reorder Point"
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
