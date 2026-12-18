import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Bot, Database, Lock, Mail, ShieldCheck, Sparkles, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../services/apiClient";
import { ErrorBanner } from "../components/UI";
import { BrandLogo } from "../components/BrandLogo";

export function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [usernameOrEmail, setUsernameOrEmail] = useState("");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [department, setDepartment] = useState("Operations");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (mode === "login") {
      if (!usernameOrEmail.trim() || !password) {
        setError("Please enter your username/email and password.");
        return;
      }
    } else {
      if (!email.trim() || !username.trim() || !fullName.trim() || password.length < 8) {
        setError("All registration fields are required and password must be at least 8 characters.");
        return;
      }
    }

    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(usernameOrEmail.trim(), password);
      } else {
        await register({
          email: email.trim(),
          username: username.trim(),
          full_name: fullName.trim(),
          password,
          department: department.trim() || "Operations",
        });
      }
      navigate("/");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen overflow-hidden bg-[#050A14]">
      {/* Ambient radial lighting */}
      <div className="pointer-events-none absolute -left-32 top-0 h-[520px] w-[520px] rounded-full bg-cyan-500/15 blur-[130px]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] rounded-full bg-blue-600/15 blur-[130px]" />

      {/* Left Showcase Panel */}
      <div className="hidden flex-1 flex-col justify-between border-r border-white/[0.08] p-12 lg:flex">
        <BrandLogo />

        <div className="max-w-xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3.5 py-1 text-xs font-medium text-cyan-200">
            <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
            Enterprise Manufacturing Intelligence Suite
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white xl:text-5xl">
            Unify{" "}
            <span className="bg-gradient-to-r from-cyan-400 via-sky-400 to-indigo-400 bg-clip-text text-transparent">
              SAP Operations
            </span>{" "}
            &amp; Technical Knowledge.
          </h1>
          <p className="text-base leading-relaxed text-slate-400">
            Connect LangGraph multi-agent orchestration, OCR document intelligence, ChromaDB
            semantic retrieval, and SAP S/4HANA telemetry inside one zero-trust industrial workspace.
          </p>

          <div className="grid grid-cols-3 gap-4 pt-4">
            <div className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4">
              <Bot className="mb-2.5 h-5 w-5 text-cyan-400" />
              <div className="text-xs font-semibold text-white">LangGraph Agents</div>
              <div className="mt-1 text-[11px] text-slate-400">Supervisor &amp; 5 domain specialists</div>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4">
              <Database className="mb-2.5 h-5 w-5 text-blue-400" />
              <div className="text-xs font-semibold text-white">SAP MM / PP / PM</div>
              <div className="mt-1 text-[11px] text-slate-400">OData &amp; Simulated Twin</div>
            </div>
            <div className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4">
              <ShieldCheck className="mb-2.5 h-5 w-5 text-emerald-400" />
              <div className="text-xs font-semibold text-white">Verified Citations</div>
              <div className="mt-1 text-[11px] text-slate-400">Role-filtered RAG &amp; RBAC</div>
            </div>
          </div>
        </div>

        <div className="text-xs text-slate-500">
          ForgeMind AI Industrial OS • Zero-Trust RBAC &amp; Audit Governance
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-10">
        <div className="glass-panel w-full max-w-md p-8">
          <div className="mb-6 flex items-center justify-between lg:hidden">
            <BrandLogo />
          </div>

          <div className="mb-6">
            <h2 className="text-xl font-bold text-white">
              {mode === "login" ? "Welcome back" : "Create operator account"}
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              {mode === "login"
                ? "Sign in with your enterprise credentials to access plant intelligence."
                : "Register a new account (provisioned with Viewer access by default)."}
            </p>
          </div>

          <div className="mb-6 grid grid-cols-2 rounded-xl border border-white/10 bg-[#050A14] p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-lg py-2 text-xs font-semibold transition ${
                mode === "login"
                  ? "bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`rounded-lg py-2 text-xs font-semibold transition ${
                mode === "register"
                  ? "bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Register
            </button>
          </div>

          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "login" ? (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">
                  Username or Email
                </label>
                <div className="relative">
                  <UserIcon className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
                  <input
                    type="text"
                    value={usernameOrEmail}
                    onChange={(e) => setUsernameOrEmail(e.target.value)}
                    placeholder="admin"
                    className="glass-input w-full pl-10"
                  />
                </div>
              </div>
            ) : (
              <>
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-300">
                    Full Name
                  </label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Jane Engineer"
                    className="glass-input w-full"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-300">Email</label>
                  <div className="relative">
                    <Mail className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
                    <input
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="jane@plant.io"
                      className="glass-input w-full pl-10"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">
                      Username
                    </label>
                    <input
                      type="text"
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="jengineer"
                      className="glass-input w-full"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-300">
                      Department
                    </label>
                    <input
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      className="glass-input w-full"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="glass-input w-full pl-10"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 py-2.5 text-sm font-semibold text-white shadow-[0_0_24px_rgba(6,182,212,0.28)] transition hover:from-cyan-400 hover:to-blue-500 disabled:opacity-60"
            >
              <span>
                {submitting
                  ? "Authenticating..."
                  : mode === "login"
                    ? "Sign In to Platform"
                    : "Create Account"}
              </span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
