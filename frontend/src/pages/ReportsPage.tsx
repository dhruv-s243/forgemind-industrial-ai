import React, { useEffect, useState } from "react";
import { Download, FilePlus2 } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import type { PaginatedResponse, ReportItem } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader } from "../components/UI";

export function ReportsPage() {
  const { hasPermission } = useAuth();
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [reportType, setReportType] = useState("daily_production");
  const [format, setFormat] = useState<"pdf" | "xlsx" | "csv">("pdf");
  const [title, setTitle] = useState("");
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<ReportItem>>("/reports");
      setReports(res.data.items);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      await api.post("/reports/generate", {
        report_type: reportType,
        export_format: format,
        title: title.trim() || undefined,
      });
      setTitle("");
      await loadReports();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (report: ReportItem) => {
    try {
      const res = await api.get(`/reports/${report.id}/download`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `${report.report_type}_${report.id.slice(0, 8)}.${report.export_format}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operational Reports & Exports"
        subtitle="Generate auditable PDF, Excel (XLSX), and CSV reports with source provenance."
      />

      {error && <ErrorBanner message={error} />}

      {hasPermission("reports:generate") && (
        <form
          onSubmit={handleGenerate}
          className="grid grid-cols-1 gap-3 rounded-xl border border-navy-700 bg-navy-900 p-4 md:grid-cols-4"
        >
          <select
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="daily_production">Daily Production Report</option>
            <option value="inventory_summary">Inventory Summary</option>
            <option value="maintenance_summary">Maintenance Report</option>
            <option value="purchase_orders">Purchase Orders Summary</option>
            <option value="operational_ai">AI Operational Summary</option>
          </select>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value as "pdf" | "xlsx" | "csv")}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="pdf">PDF Document</option>
            <option value="xlsx">Excel Workbook (.xlsx)</option>
            <option value="csv">CSV Export (.csv)</option>
          </select>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Optional custom title..."
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            disabled={generating}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
          >
            <FilePlus2 className="h-4 w-4" />
            <span>{generating ? "Generating..." : "Generate Report"}</span>
          </button>
        </form>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Report</th>
                <th className="px-4 py-3">Format</th>
                <th className="px-4 py-3">Data Source</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {reports.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{r.title}</div>
                    <div className="text-xs text-slate-400">
                      {new Date(r.created_at).toLocaleString()}
                    </div>
                  </td>
                  <td className="px-4 py-3 uppercase text-cyan-300">{r.export_format}</td>
                  <td className="px-4 py-3 text-xs text-slate-300">{r.data_source}</td>
                  <td className="px-4 py-3 text-slate-400">{(r.file_size / 1024).toFixed(1)} KB</td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => void handleDownload(r)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-navy-600 bg-navy-800 px-3 py-1.5 text-xs text-white hover:bg-navy-700"
                    >
                      <Download className="h-3.5 w-3.5 text-blue-400" /> Download
                    </button>
                  </td>
                </tr>
              ))}
              {reports.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                    No reports generated yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
