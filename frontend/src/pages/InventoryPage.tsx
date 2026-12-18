import { useEffect, useState } from "react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { SAPDataEnvelope } from "../types/api";
import { DataSourceBadge, ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function InventoryPage() {
  const [inventory, setInventory] = useState<SAPDataEnvelope | null>(null);
  const [pos, setPos] = useState<SAPDataEnvelope | null>(null);
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [invRes, poRes] = await Promise.all([
          api.get<SAPDataEnvelope>("/sap/inventory", { params: { low_stock_only: lowStockOnly } }),
          api.get<SAPDataEnvelope>("/sap/purchase-orders"),
        ]);
        setInventory(invRes.data);
        setPos(poRes.data);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [lowStockOnly]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="SAP MM Inventory & Procurement"
        subtitle="Real-time material stock levels, reorder alerts, and purchase orders."
        right={
          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={lowStockOnly}
                onChange={(e) => setLowStockOnly(e.target.checked)}
              />
              <span>Low-Stock Only</span>
            </label>
            {inventory && (
              <DataSourceBadge
                isSimulated={inventory.is_simulated}
                source={inventory.data_source}
              />
            )}
          </div>
        }
      />

      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
            <div className="border-b border-navy-700 px-4 py-3 text-sm font-semibold text-white">
              Material Stock Levels
            </div>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">Material</th>
                  <th className="px-4 py-3">Plant / Loc</th>
                  <th className="px-4 py-3">Available</th>
                  <th className="px-4 py-3">Reorder Pt</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800">
                {(inventory?.items || []).map((item) => (
                  <tr key={String(item.material_id)}>
                    <td className="px-4 py-3">
                      <div className="font-medium text-white">{String(item.material_id)}</div>
                      <div className="text-xs text-slate-400">{String(item.material_name)}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {String(item.plant)} / {String(item.storage_location)}
                    </td>
                    <td className="px-4 py-3 text-white">
                      {String(item.available_qty)} {String(item.uom)}
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      {String(item.reorder_point)} {String(item.uom)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill status={String(item.stock_status)} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
            <div className="border-b border-navy-700 px-4 py-3 text-sm font-semibold text-white">
              Purchase Orders
            </div>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">PO Number</th>
                  <th className="px-4 py-3">Vendor</th>
                  <th className="px-4 py-3">Material</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">ETA</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800">
                {(pos?.items || []).map((po) => (
                  <tr key={String(po.po_number)}>
                    <td className="px-4 py-3 font-medium text-white">{String(po.po_number)}</td>
                    <td className="px-4 py-3 text-slate-300">{String(po.vendor)}</td>
                    <td className="px-4 py-3 text-slate-300">
                      {String(po.material_id)} ({String(po.quantity)} {String(po.uom)})
                    </td>
                    <td className="px-4 py-3 text-white">${String(po.total_value_usd)}</td>
                    <td className="px-4 py-3 text-slate-400">{String(po.expected_delivery)}</td>
                    <td className="px-4 py-3">
                      <StatusPill status={String(po.status)} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
