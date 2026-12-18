import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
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
  StatusPill,
} from "../components/UI";

export function ProductionAnalyticsPage() {
  const [period, setPeriod] = useState<"daily" | "weekly" | "monthly">("daily");
  const [data, setData] = useState<{
    summary: {
      total_planned: number;
      total_actual: number;
      total_scrap: number;
      achievement_pct: number;
    };
    trends: Array<Record<string, unknown>>;
    orders: Array<Record<string, unknown>>;
    is_simulated: boolean;
    data_source: string;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get("/analytics/production", { params: { period } });
        setData(res.data);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [period]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="SAP PP Production Analytics"
        subtitle="Production targets, output achievement, scrap rates, and delay diagnostics."
        right={
          <div className="flex items-center gap-3">
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value as "daily" | "weekly" | "monthly")}
              className="rounded-lg border border-navy-600 bg-navy-900 px-3 py-1.5 text-xs text-white"
            >
              <option value="daily">Daily (Per Order)</option>
              <option value="weekly">Weekly (By Line)</option>
              <option value="monthly">Monthly (By Plant)</option>
            </select>
            {data && <DataSourceBadge isSimulated={data.is_simulated} source={data.data_source} />}
          </div>
        }
      />

      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        data && (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
              <StatCard label="Planned Output" value={data.summary.total_planned} accent="blue" />
              <StatCard label="Actual Output" value={data.summary.total_actual} accent="emerald" />
              <StatCard
                label="Achievement"
                value={`${data.summary.achievement_pct}%`}
                accent="cyan"
              />
              <StatCard label="Total Scrap" value={data.summary.total_scrap} accent="rose" />
            </div>

            <div className="rounded-xl border border-navy-700 bg-navy-900 p-5">
              <h2 className="mb-4 text-sm font-semibold text-white">
                Production Output vs. Target
              </h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
                    <YAxis stroke="#94A3B8" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1325",
                        borderColor: "#334155",
                        color: "#F8FAFC",
                      }}
                    />
                    <Legend />
                    <Bar dataKey="planned" fill="#3B82F6" name="Planned" />
                    <Bar dataKey="actual" fill="#10B981" name="Actual" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Line</th>
                    <th className="px-4 py-3">Actual / Planned</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Delay Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-800">
                  {data.orders.map((o) => (
                    <tr key={String(o.order_id)}>
                      <td className="px-4 py-3">
                        <div className="font-medium text-white">{String(o.order_id)}</div>
                        <div className="text-xs text-slate-400">{String(o.product_name)}</div>
                      </td>
                      <td className="px-4 py-3 text-slate-300">
                        {String(o.plant)} • {String(o.work_center)}
                      </td>
                      <td className="px-4 py-3 text-white">
                        {String(o.actual_qty)} / {String(o.planned_qty)}
                      </td>
                      <td className="px-4 py-3">
                        <StatusPill status={String(o.status)} />
                      </td>
                      <td className="px-4 py-3 text-xs text-amber-300">
                        {o.delay_reason ? String(o.delay_reason) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )
      )}
    </div>
  );
}
