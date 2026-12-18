import { useEffect, useState } from "react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { SAPDataEnvelope } from "../types/api";
import {
  DataSourceBadge,
  ErrorBanner,
  LoadingSpinner,
  PageHeader,
  StatCard,
  StatusPill,
} from "../components/UI";

export function MaintenancePage() {
  const [analytics, setAnalytics] = useState<{
    summary: {
      total_equipment: number;
      open_orders: number;
      avg_health_score: number;
      repeated_issue_alerts: number;
    };
    equipment: Array<Record<string, unknown>>;
    repeated_issues: Array<Record<string, unknown>>;
    is_simulated: boolean;
    data_source: string;
  } | null>(null);
  const [orders, setOrders] = useState<SAPDataEnvelope | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [aRes, oRes] = await Promise.all([
          api.get("/analytics/maintenance"),
          api.get<SAPDataEnvelope>("/sap/maintenance-orders"),
        ]);
        setAnalytics(aRes.data);
        setOrders(oRes.data);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="SAP PM Plant Maintenance"
        subtitle="Equipment health telemetry, corrective/preventive PM orders, and recurring fault tracking."
        right={
          analytics && (
            <DataSourceBadge
              isSimulated={analytics.is_simulated}
              source={analytics.data_source}
            />
          )
        }
      />

      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        analytics && (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
              <StatCard label="Tracked Equipment" value={analytics.summary.total_equipment} accent="blue" />
              <StatCard label="Open PM Orders" value={analytics.summary.open_orders} accent="amber" />
              <StatCard
                label="Avg Health Score"
                value={`${analytics.summary.avg_health_score}/100`}
                accent="emerald"
              />
              <StatCard
                label="Repeat Fault Alerts"
                value={analytics.summary.repeated_issue_alerts}
                accent="rose"
              />
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
                <h2 className="mb-3 text-sm font-semibold text-white">Equipment Status</h2>
                <div className="space-y-2.5">
                  {analytics.equipment.map((eq) => (
                    <div
                      key={String(eq.equipment_id)}
                      className="flex items-center justify-between rounded-lg border border-navy-700 bg-navy-950 p-3"
                    >
                      <div>
                        <div className="text-sm font-medium text-white">
                          {String(eq.equipment_id)} — {String(eq.name)}
                        </div>
                        <div className="text-xs text-slate-400">
                          Work Center: {String(eq.work_center)} • Health: {String(eq.health_score)}/100
                        </div>
                      </div>
                      <StatusPill status={String(eq.status)} />
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-navy-700 bg-navy-900 p-4">
                <h2 className="mb-3 text-sm font-semibold text-white">Maintenance Orders</h2>
                <div className="space-y-2.5">
                  {(orders?.items || []).map((o) => (
                    <div
                      key={String(o.order_id)}
                      className="rounded-lg border border-navy-700 bg-navy-950 p-3"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-white">
                          {String(o.order_id)} ({String(o.equipment_id)})
                        </span>
                        <StatusPill status={String(o.status)} />
                      </div>
                      <p className="mt-1 text-xs text-slate-300">{String(o.description)}</p>
                      <div className="mt-1.5 text-[11px] text-slate-400">
                        Priority: {String(o.priority)} • Tech: {String(o.assigned_technician)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
}
