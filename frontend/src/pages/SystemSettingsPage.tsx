import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner, LoadingSpinner, PageHeader } from "../components/UI";

export function SystemSettingsPage() {
  const { hasPermission } = useAuth();
  const [llmProvider, setLlmProvider] = useState("local_rule");
  const [llmModel, setLlmModel] = useState("llama3.1:8b");
  const [embeddingProvider, setEmbeddingProvider] = useState("deterministic");
  const [chunkSize, setChunkSize] = useState(800);
  const [chunkOverlap, setChunkOverlap] = useState(120);
  const [ragTopK, setRagTopK] = useState(5);
  const [ocrProvider, setOcrProvider] = useState("auto");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const res = await api.get("/settings");
        const ai = res.data.ai_config || {};
        const ocr = res.data.ocr_config || {};
        setLlmProvider(ai.llm_provider || "local_rule");
        setLlmModel(ai.llm_model || "llama3.1:8b");
        setEmbeddingProvider(ai.embedding_provider || "deterministic");
        setChunkSize(ai.default_chunk_size || 800);
        setChunkOverlap(ai.default_chunk_overlap || 120);
        setRagTopK(ai.rag_top_k || 5);
        setOcrProvider(ocr.ocr_provider || "auto");
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      await api.patch("/settings", {
        llm_provider: llmProvider,
        llm_model: llmModel,
        embedding_provider: embeddingProvider,
        default_chunk_size: chunkSize,
        default_chunk_overlap: chunkOverlap,
        rag_top_k: ragTopK,
        ocr_provider: ocrProvider,
      });
      setSavedMsg("System configuration saved.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform & AI System Settings"
        subtitle="Configure LLM providers, embeddings, RAG chunking parameters, and OCR engines."
      />
      {error && <ErrorBanner message={error} />}
      {savedMsg && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">
          {savedMsg}
        </div>
      )}

      <form
        onSubmit={handleSave}
        className="grid grid-cols-1 gap-4 rounded-xl border border-navy-700 bg-navy-900 p-5 md:grid-cols-2"
      >
        <div>
          <label className="mb-1 block text-xs text-slate-400">LLM Provider</label>
          <select
            disabled={!hasPermission("settings:write")}
            value={llmProvider}
            onChange={(e) => setLlmProvider(e.target.value)}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="local_rule">Local Grounded Engine (Offline)</option>
            <option value="ollama">Ollama Local LLM</option>
            <option value="openai">OpenAI Compatible Cloud API</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">LLM Model</label>
          <input
            disabled={!hasPermission("settings:write")}
            value={llmModel}
            onChange={(e) => setLlmModel(e.target.value)}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Embedding Provider</label>
          <select
            disabled={!hasPermission("settings:write")}
            value={embeddingProvider}
            onChange={(e) => setEmbeddingProvider(e.target.value)}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="deterministic">Deterministic Industrial Embedder</option>
            <option value="sentence_transformers">HuggingFace Sentence Transformers</option>
            <option value="ollama">Ollama Embeddings</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">OCR Provider</label>
          <select
            disabled={!hasPermission("settings:write")}
            value={ocrProvider}
            onChange={(e) => setOcrProvider(e.target.value)}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          >
            <option value="auto">Auto (Tesseract / PaddleOCR / Fallback)</option>
            <option value="tesseract">Tesseract OCR</option>
            <option value="paddleocr">PaddleOCR</option>
            <option value="fallback">Metadata Fallback</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Default Chunk Size</label>
          <input
            type="number"
            disabled={!hasPermission("settings:write")}
            value={chunkSize}
            onChange={(e) => setChunkSize(Number(e.target.value))}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">Default Chunk Overlap</label>
          <input
            type="number"
            disabled={!hasPermission("settings:write")}
            value={chunkOverlap}
            onChange={(e) => setChunkOverlap(Number(e.target.value))}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-400">RAG Top-K Chunks</label>
          <input
            type="number"
            disabled={!hasPermission("settings:write")}
            value={ragTopK}
            onChange={(e) => setRagTopK(Number(e.target.value))}
            className="w-full rounded-lg border border-navy-600 bg-navy-950 px-3 py-2 text-sm text-white"
          />
        </div>

        {hasPermission("settings:write") && (
          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
            >
              <Save className="h-4 w-4" />
              <span>{saving ? "Saving..." : "Save System Settings"}</span>
            </button>
          </div>
        )}
      </form>
    </div>
  );
}
