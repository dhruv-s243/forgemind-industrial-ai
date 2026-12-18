import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ScanText, Trash2, Upload } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import type { DocumentItem, PaginatedResponse } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function DocumentManagementPage() {
  const { hasPermission } = useAuth();
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [category, setCategory] = useState("Maintenance");
  const [ocrProvider, setOcrProvider] = useState("auto");
  const [chunkSize, setChunkSize] = useState(800);
  const [chunkOverlap, setChunkOverlap] = useState(120);

  const fetchDocs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<DocumentItem>>("/documents", {
        params: { page: 1, page_size: 50, search: search || undefined },
      });
      setDocs(res.data.items);
      setTotal(res.data.total);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void fetchDocs();
  }, [fetchDocs]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_category", category);
      fd.append("ocr_provider", ocrProvider);
      fd.append("chunk_size", String(chunkSize));
      fd.append("chunk_overlap", String(chunkOverlap));
      fd.append("auto_index", "true");
      await api.post("/documents/upload", fd);
      await fetchDocs();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleVerify = async (id: string, status: "verified" | "rejected") => {
    try {
      await api.post(`/documents/${id}/verify`, { status });
      await fetchDocs();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleOCR = async (id: string) => {
    try {
      await api.post(`/documents/${id}/ocr`, { ocr_provider: ocrProvider });
      await fetchDocs();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleReindex = async (id: string) => {
    try {
      await api.post(`/documents/${id}/reindex`, {
        chunk_size: chunkSize,
        chunk_overlap: chunkOverlap,
      });
      await fetchDocs();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/documents/${id}`);
      await fetchDocs();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Document Intelligence & OCR"
        subtitle={`Upload PDF, DOCX, TXT, CSV, XLSX, or scanned images (${total} authorized documents).`}
      />

      {error && <ErrorBanner message={error} />}

      {hasPermission("documents:write") && (
        <div className="grid grid-cols-1 gap-3 rounded-xl border border-navy-700 bg-navy-900 p-4 md:grid-cols-5">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="Maintenance">Maintenance</option>
            <option value="SOP">SOP</option>
            <option value="Inventory">Inventory</option>
            <option value="Safety">Safety</option>
            <option value="General">General</option>
          </select>
          <select
            value={ocrProvider}
            onChange={(e) => setOcrProvider(e.target.value)}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="auto">OCR: Auto</option>
            <option value="tesseract">OCR: Tesseract</option>
            <option value="paddleocr">OCR: PaddleOCR</option>
            <option value="fallback">OCR: Metadata Fallback</option>
          </select>
          <input
            type="number"
            value={chunkSize}
            onChange={(e) => setChunkSize(Number(e.target.value))}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            title="Chunk size"
          />
          <input
            type="number"
            value={chunkOverlap}
            onChange={(e) => setChunkOverlap(Number(e.target.value))}
            className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
            title="Chunk overlap"
          />
          <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500">
            <Upload className="h-4 w-4" />
            <span>{uploading ? "Processing..." : "Upload & Index"}</span>
            <input type="file" className="hidden" onChange={handleUpload} />
          </label>
        </div>
      )}

      <div className="flex items-center gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by title or filename..."
          className="w-full max-w-sm rounded-lg border border-navy-600 bg-navy-900 px-3 py-2 text-sm text-white"
        />
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Classification</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Chunks</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {docs.map((d) => (
                <tr key={d.id} className="hover:bg-navy-800/40">
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{d.title}</div>
                    <div className="text-xs text-slate-400">
                      {d.filename} • {(d.file_size / 1024).toFixed(1)} KB
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    <div>{d.classification}</div>
                    <div className="text-xs text-slate-500">{d.doc_category}</div>
                  </td>
                  <td className="px-4 py-3">
                    <StatusPill status={d.verification_status} />
                  </td>
                  <td className="px-4 py-3 text-slate-300">{d.chunk_count}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      {hasPermission("documents:verify") && (
                        <button
                          onClick={() => void handleVerify(d.id, "verified")}
                          title="Verify document"
                          className="rounded p-1.5 text-emerald-400 hover:bg-navy-800"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                        </button>
                      )}
                      {hasPermission("documents:write") && (
                        <>
                          <button
                            onClick={() => void handleOCR(d.id)}
                            title="Run OCR"
                            className="rounded p-1.5 text-cyan-400 hover:bg-navy-800"
                          >
                            <ScanText className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => void handleReindex(d.id)}
                            title="Re-index vectors"
                            className="rounded p-1.5 text-blue-400 hover:bg-navy-800"
                          >
                            <RefreshCw className="h-4 w-4" />
                          </button>
                        </>
                      )}
                      {hasPermission("documents:delete") && (
                        <button
                          onClick={() => void handleDelete(d.id)}
                          title="Delete document"
                          className="rounded p-1.5 text-rose-400 hover:bg-navy-800"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {docs.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                    No documents uploaded yet.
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
