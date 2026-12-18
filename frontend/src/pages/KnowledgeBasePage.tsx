import React, { useState } from "react";
import { BookOpen, Search } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { ChatResponse } from "../types/api";
import { ErrorBanner, PageHeader } from "../components/UI";

export function KnowledgeBasePage() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [topK, setTopK] = useState(5);
  const [result, setResult] = useState<ChatResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<ChatResponse>("/assistant/chat", {
        query: query.trim(),
        doc_category: category || undefined,
        top_k: topK,
        use_agents: false,
      });
      setResult(res.data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Enterprise Knowledge Base (RAG)"
        subtitle="Direct semantic search and citation inspection across role-authorized ChromaDB vector chunks."
      />

      <form
        onSubmit={handleSearch}
        className="grid grid-cols-1 gap-3 rounded-xl border border-navy-700 bg-navy-900 p-4 md:grid-cols-6"
      >
        <div className="relative md:col-span-3">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search SOPs, maintenance procedures, specs..."
            className="w-full rounded-lg border border-navy-600 bg-navy-950 py-2 pl-9 pr-3 text-sm text-white focus:border-blue-500 focus:outline-none"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-slate-200"
        >
          <option value="">All Categories</option>
          <option value="Maintenance">Maintenance</option>
          <option value="SOP">SOP</option>
          <option value="Safety">Safety</option>
          <option value="Inventory">Inventory</option>
          <option value="General">General</option>
        </select>
        <input
          type="number"
          min={1}
          max={20}
          value={topK}
          onChange={(e) => setTopK(Number(e.target.value))}
          className="rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          title="Top K chunks"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60"
        >
          {loading ? "Searching..." : "Query Knowledge Base"}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}

      {result && (
        <div className="space-y-4">
          <div className="rounded-xl border border-navy-700 bg-navy-900 p-5">
            <div className="mb-2 flex items-center justify-between">
              <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-300">
                <BookOpen className="h-4 w-4" /> Grounded Answer
              </span>
              <span className="text-xs text-slate-400">
                Grounded: {result.grounded ? "Yes" : "No"} • {result.latency_ms} ms
              </span>
            </div>
            <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">
              {result.message.content}
            </p>
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-white">
              Retrieved Vector Chunks ({result.citations.length})
            </h3>
            {result.citations.map((c, idx) => (
              <div
                key={`${c.document_id}-${c.chunk_index}-${idx}`}
                className="rounded-xl border border-navy-700 bg-navy-900 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-cyan-300">
                    {c.title} ({c.filename})
                  </span>
                  <span className="text-slate-400">
                    Page {c.page_number ?? 1} • Chunk #{c.chunk_index} • Similarity{" "}
                    <strong className="text-emerald-300">{c.score}</strong>
                  </span>
                </div>
                <p className="mt-2 text-sm text-slate-300">{c.excerpt}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
