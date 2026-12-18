import React, { useEffect, useState } from "react";
import { Bot, FileText, FileUp, Loader2, MessageSquare, Plus, Send, Sparkles, Trash2 } from "lucide-react";
import { api, extractErrorMessage } from "../services/apiClient";
import type { ChatMessage, ChatResponse, ChatSession } from "../types/api";
import { ErrorBanner, PageHeader } from "../components/UI";

const SAMPLE_PROMPTS = [
  {
    title: "Production Delay Root Cause",
    prompt: "Why is production delayed?",
  },
  {
    title: "Inventory & Bearings Check",
    prompt: "What is the current stock of material MAT-1002?",
  },
  {
    title: "Procurement Pipeline",
    prompt: "Show pending purchase orders.",
  },
  {
    title: "Compressor Maintenance SOP",
    prompt: "Find the maintenance procedure for compressor failure.",
  },
];

export function AIAssistantPage() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [query, setQuery] = useState("");
  const [useAgents, setUseAgents] = useState(true);
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = async () => {
    try {
      const res = await api.get<ChatSession[]>("/assistant/conversations");
      setSessions(res.data);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    void loadSessions();
  }, []);

  const selectSession = async (id: string) => {
    setError(null);
    setActiveSessionId(id);
    try {
      const res = await api.get<ChatSession>(`/assistant/conversations/${id}`);
      setMessages(res.data.messages || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleSend = async (textOverride?: string) => {
    const prompt = (textOverride ?? query).trim();
    if (!prompt || sending) return;
    setError(null);
    setSending(true);
    setQuery("");

    const optimisticUser: ChatMessage = {
      id: `temp-${Date.now()}`,
      session_id: activeSessionId || "new",
      role: "user",
      content: prompt,
      citations: [],
      agent_used: null,
      data_sources: [],
      execution_id: null,
      grounded: true,
      latency_ms: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const res = await api.post<ChatResponse>("/assistant/chat", {
        query: prompt,
        session_id: activeSessionId,
        use_agents: useAgents,
      });
      setActiveSessionId(res.data.session_id);
      setMessages((prev) => [...prev, res.data.message]);
      await loadSessions();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const handleQuickUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("auto_index", "true");
      await api.post("/documents/upload", formData);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDeleteSession = async (id: string) => {
    try {
      await api.delete(`/assistant/conversations/${id}`);
      if (activeSessionId === id) {
        setActiveSessionId(null);
        setMessages([]);
      }
      await loadSessions();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col">
      <PageHeader
        title="Enterprise AI Assistant"
        subtitle="ForgeMind Copilot • Multi-agent LangGraph + ChromaDB RAG with verified citations."
        right={
          <div className="flex items-center gap-3">
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:border-cyan-400/40 hover:bg-white/[0.07]">
              <FileUp className="h-3.5 w-3.5 text-cyan-400" />
              <span>{uploading ? "Indexing..." : "Upload Doc"}</span>
              <input type="file" className="hidden" onChange={handleQuickUpload} />
            </label>
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs text-slate-200">
              <input
                type="checkbox"
                checked={useAgents}
                onChange={(e) => setUseAgents(e.target.checked)}
                className="rounded border-white/20 bg-navy-950 text-cyan-500"
              />
              <span>LangGraph Agents</span>
            </label>
          </div>
        }
      />

      {error && (
        <div className="mb-3">
          <ErrorBanner message={error} />
        </div>
      )}

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-4">
        {/* Session Drawer */}
        <div className="glass-panel flex flex-col p-3.5">
          <button
            onClick={() => {
              setActiveSessionId(null);
              setMessages([]);
            }}
            className="mb-3 flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 py-2.5 text-xs font-semibold text-white shadow transition hover:from-cyan-400 hover:to-blue-500"
          >
            <Plus className="h-4 w-4" /> New Conversation
          </button>
          <div className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            History
          </div>
          <div className="flex-1 space-y-1.5 overflow-y-auto">
            {sessions.map((s) => (
              <div
                key={s.id}
                className={`group flex items-center justify-between rounded-xl px-3 py-2.5 text-xs transition ${
                  activeSessionId === s.id
                    ? "border border-cyan-400/30 bg-cyan-500/15 text-white"
                    : "border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                }`}
              >
                <button
                  onClick={() => void selectSession(s.id)}
                  className="flex flex-1 items-center gap-2 truncate text-left"
                >
                  <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                  <span className="truncate">{s.title}</span>
                </button>
                <button
                  onClick={() => void handleDeleteSession(s.id)}
                  className="ml-2 text-slate-500 opacity-70 transition hover:text-rose-400 group-hover:opacity-100"
                  title="Delete conversation"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
            {sessions.length === 0 && (
              <div className="px-2 py-4 text-center text-xs text-slate-500">
                No previous sessions yet.
              </div>
            )}
          </div>
        </div>

        {/* Chat Workspace */}
        <div className="glass-panel flex min-h-0 flex-col lg:col-span-3">
          <div className="flex-1 space-y-5 overflow-y-auto p-5">
            {messages.length === 0 && (
              <div className="flex h-full flex-col items-center justify-center px-4 text-center">
                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-cyan-400/30 bg-cyan-500/10 shadow-[0_0_30px_rgba(6,182,212,0.2)]">
                  <Sparkles className="h-7 w-7 text-cyan-400" />
                </div>
                <h3 className="text-base font-bold text-white">
                  What operational insight can ForgeMind find for you?
                </h3>
                <p className="mt-1 max-w-md text-xs text-slate-400">
                  Routes across SAP MM, PP, PM and ChromaDB RAG documents with zero fabricated citations.
                </p>
                <div className="mt-6 grid w-full max-w-2xl grid-cols-1 gap-3 sm:grid-cols-2">
                  {SAMPLE_PROMPTS.map((item) => (
                    <button
                      key={item.prompt}
                      onClick={() => void handleSend(item.prompt)}
                      className="rounded-xl border border-white/10 bg-white/[0.03] p-3.5 text-left transition hover:border-cyan-400/40 hover:bg-white/[0.06]"
                    >
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-cyan-400">
                        {item.title}
                      </div>
                      <div className="mt-1 text-xs text-slate-200">{item.prompt}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-3xl rounded-2xl px-4 py-3.5 text-sm shadow ${
                    m.role === "user"
                      ? "bg-gradient-to-r from-cyan-600 to-blue-600 text-white"
                      : "border border-white/10 bg-[#070D19]/90 text-slate-200"
                  }`}
                >
                  {m.role === "assistant" && (
                    <div className="mb-2.5 flex flex-wrap items-center gap-2 text-[11px]">
                      <span className="inline-flex items-center gap-1 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2.5 py-0.5 font-medium text-cyan-300">
                        <Bot className="h-3 w-3" /> {m.agent_used || "assistant"}
                      </span>
                      {m.data_sources.map((ds) => (
                        <span
                          key={ds}
                          className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-slate-300"
                        >
                          {ds}
                        </span>
                      ))}
                      {m.latency_ms && (
                        <span className="font-mono text-slate-500">{m.latency_ms} ms</span>
                      )}
                    </div>
                  )}

                  <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

                  {m.citations && m.citations.length > 0 && (
                    <div className="mt-4 border-t border-white/10 pt-3">
                      <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        <FileText className="h-3.5 w-3.5 text-cyan-400" /> Verified Document Citations
                      </div>
                      <div className="grid grid-cols-1 gap-2">
                        {m.citations.map((c, idx) => (
                          <div
                            key={`${c.document_id}-${c.chunk_index}-${idx}`}
                            className="rounded-xl border border-white/10 bg-white/[0.03] p-2.5 text-xs"
                          >
                            <div className="flex items-center justify-between font-medium text-cyan-300">
                              <span>
                                {c.filename} (Page {c.page_number ?? 1}, Chunk {c.chunk_index})
                              </span>
                              <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] text-emerald-300">
                                Score: {c.score}
                              </span>
                            </div>
                            <div className="mt-1 text-slate-400">{c.excerpt}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {sending && (
              <div className="flex items-center gap-2 text-xs text-cyan-300">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>ForgeMind agents are querying SAP &amp; Knowledge Base...</span>
              </div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void handleSend();
            }}
            className="flex items-center gap-2.5 border-t border-white/[0.08] bg-[#070D1A]/70 p-3.5"
          >
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask an operational, SAP, or document question..."
              className="glass-input flex-1"
            />
            <button
              type="submit"
              disabled={sending || !query.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow transition hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span>{sending ? "Running..." : "Send"}</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
