import React from "react";
import { AlertCircle, Database, Loader2 } from "lucide-react";

export function DataSourceBadge({
  isSimulated,
  source,
}: {
  isSimulated?: boolean;
  source?: string;
}) {
  const sim = isSimulated ?? source === "simulated";
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium backdrop-blur-sm ${
        sim
          ? "border-amber-400/30 bg-amber-500/10 text-amber-200"
          : "border-emerald-400/30 bg-emerald-500/10 text-emerald-200"
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          sim ? "bg-amber-400 animate-pulse" : "bg-emerald-400 animate-pulse"
        }`}
      />
      <Database className="h-3 w-3 opacity-80" />
      <span>{sim ? "Simulated SAP Data" : `Live (${source || "sap_odata"})`}</span>
    </span>
  );
}

export function StatusPill({ status }: { status: string }) {
  const s = status.toUpperCase();
  let cls = "border-white/10 bg-slate-800/80 text-slate-300";
  let dot = "bg-slate-400";
  if (
    ["COMPLETED", "HEALTHY", "VERIFIED", "OPERATIONAL", "APPROVED", "DELIVERED", "ACTIVE"].includes(
      s
    )
  ) {
    cls = "border-emerald-400/30 bg-emerald-500/10 text-emerald-300";
    dot = "bg-emerald-400";
  } else if (
    ["DELAYED", "CRITICAL", "CRITICAL_LOW", "REJECTED", "FAILED", "BLOCKED", "DISABLED"].includes(
      s
    )
  ) {
    cls = "border-rose-400/30 bg-rose-500/10 text-rose-300";
    dot = "bg-rose-400";
  } else if (
    [
      "LOW_STOCK",
      "WARNING",
      "PENDING_APPROVAL",
      "AWAITING_APPROVAL",
      "PENDING_REVIEW",
      "MAINTENANCE_REQUIRED",
    ].includes(s)
  ) {
    cls = "border-amber-400/30 bg-amber-500/10 text-amber-300";
    dot = "bg-amber-400";
  } else if (["IN_PROGRESS", "OPEN", "PENDING_DELIVERY"].includes(s)) {
    cls = "border-cyan-400/30 bg-cyan-500/10 text-cyan-300";
    dot = "bg-cyan-400";
  }
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${cls}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {status}
    </span>
  );
}

export function LoadingSpinner({ label = "Loading enterprise telemetry..." }: { label?: string }) {
  return (
    <div className="glass-panel flex flex-col items-center justify-center gap-3 py-16 text-slate-400">
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-cyan-500/10 border border-cyan-400/20">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
      </div>
      <span className="text-sm font-medium text-slate-300">{label}</span>
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 backdrop-blur-sm">
      <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
      <span>{message}</span>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  right,
}: {
  title: string;
  subtitle: string;
  right?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-white/[0.08] pb-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1>
        <p className="mt-1 text-sm text-slate-400">{subtitle}</p>
      </div>
      {right && <div className="flex flex-wrap items-center gap-3">{right}</div>}
    </div>
  );
}

export function StatCard({
  label,
  value,
  hint,
  accent = "blue",
  icon,
}: {
  label: string;
  value: string | number;
  hint?: string;
  accent?: "blue" | "emerald" | "amber" | "rose" | "cyan";
  icon?: React.ReactNode;
}) {
  const styles = {
    blue: {
      ring: "from-blue-500/20 to-indigo-500/5 border-blue-500/20",
      iconBg: "bg-blue-500/15 text-blue-400 border-blue-400/20",
      bar: "bg-blue-500",
    },
    emerald: {
      ring: "from-emerald-500/20 to-teal-500/5 border-emerald-500/20",
      iconBg: "bg-emerald-500/15 text-emerald-400 border-emerald-400/20",
      bar: "bg-emerald-500",
    },
    amber: {
      ring: "from-amber-500/20 to-orange-500/5 border-amber-500/20",
      iconBg: "bg-amber-500/15 text-amber-400 border-amber-400/20",
      bar: "bg-amber-500",
    },
    rose: {
      ring: "from-rose-500/20 to-pink-500/5 border-rose-500/20",
      iconBg: "bg-rose-500/15 text-rose-400 border-rose-400/20",
      bar: "bg-rose-500",
    },
    cyan: {
      ring: "from-cyan-500/20 to-sky-500/5 border-cyan-500/20",
      iconBg: "bg-cyan-500/15 text-cyan-400 border-cyan-400/20",
      bar: "bg-cyan-500",
    },
  }[accent];

  return (
    <div
      className={`group relative overflow-hidden rounded-2xl border bg-gradient-to-br ${styles.ring} bg-[#0B1324]/90 p-5 shadow-lg transition hover:-translate-y-0.5 hover:border-white/20`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-400">
            {label}
          </div>
          <div className="mt-2.5 text-3xl font-extrabold tracking-tight text-white">{value}</div>
        </div>
        {icon && (
          <div
            className={`flex h-10 w-10 items-center justify-center rounded-xl border ${styles.iconBg}`}
          >
            {icon}
          </div>
        )}
      </div>
      {hint && <div className="mt-2.5 text-xs text-slate-400">{hint}</div>}
      <div className={`absolute bottom-0 left-0 h-[2px] w-full opacity-60 ${styles.bar}`} />
    </div>
  );
}
