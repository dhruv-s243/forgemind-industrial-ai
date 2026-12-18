import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bell,
  Bot,
  BookOpen,
  Boxes,
  Cpu,
  Factory,
  FileText,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareCode,
  ScrollText,
  Settings,
  ShieldCheck,
  Users,
  Wrench,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "../components/BrandLogo";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  permission?: string;
}

interface NavGroup {
  section: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    section: "Command Center",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard },
      { to: "/assistant", label: "AI Assistant", icon: MessageSquareCode },
      { to: "/agents", label: "AI Agents", icon: Bot },
    ],
  },
  {
    section: "Knowledge & Docs",
    items: [
      { to: "/knowledge-base", label: "Knowledge Base", icon: BookOpen },
      { to: "/documents", label: "Documents & OCR", icon: FolderKanban },
      { to: "/reports", label: "Reports", icon: FileText },
    ],
  },
  {
    section: "SAP Operations",
    items: [
      { to: "/production", label: "Production (PP)", icon: Factory },
      { to: "/inventory", label: "Inventory (MM)", icon: Boxes },
      { to: "/maintenance", label: "Maintenance (PM)", icon: Wrench },
      { to: "/sap-settings", label: "SAP Integration", icon: Cpu },
    ],
  },
  {
    section: "Governance",
    items: [
      { to: "/notifications", label: "Notifications", icon: Bell },
      { to: "/users", label: "User Management", icon: Users, permission: "users:read" },
      { to: "/audit-logs", label: "Audit Logs", icon: ScrollText, permission: "audit:read" },
      { to: "/settings", label: "System Settings", icon: Settings },
    ],
  },
];

export function DashboardLayout() {
  const { user, logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col border-r border-white/[0.08] bg-[#070D1A]/95 backdrop-blur-xl">
      <div className="border-b border-white/[0.08] px-5 py-4">
        <BrandLogo />
      </div>

      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
        {NAV_GROUPS.map((group) => {
          const visible = group.items.filter(
            (item) => !item.permission || hasPermission(item.permission)
          );
          if (visible.length === 0) return null;
          return (
            <div key={group.section}>
              <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
                {group.section}
              </div>
              <div className="space-y-1">
                {visible.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === "/"}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `group flex items-center gap-3 rounded-xl px-3 py-2 text-[13px] font-medium transition-all ${
                          isActive
                            ? "bg-gradient-to-r from-cyan-500/20 via-blue-500/15 to-transparent text-white border border-cyan-400/30 shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]"
                            : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100 border border-transparent"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={`h-4 w-4 shrink-0 transition-colors ${
                              isActive ? "text-cyan-400" : "text-slate-500 group-hover:text-slate-300"
                            }`}
                          />
                          <span>{item.label}</span>
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      <div className="border-t border-white/[0.08] p-3.5">
        <div className="flex items-center justify-between rounded-xl border border-white/[0.07] bg-white/[0.03] px-3 py-2.5">
          <div className="min-w-0">
            <div className="truncate text-xs font-semibold text-white">{user?.full_name}</div>
            <div className="mt-0.5 flex items-center gap-1.5 text-[11px] text-slate-400">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              <span className="uppercase tracking-wider">{user?.role}</span>
            </div>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/15 hover:text-rose-400"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex h-screen overflow-hidden text-slate-100">
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{sidebarContent}</div>
          <button
            aria-label="Close navigation"
            className="flex-1 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          >
            <X className="m-4 h-6 w-6 text-white" />
          </button>
        </div>
      )}

      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex items-center justify-between border-b border-white/[0.08] bg-[#070D1A]/75 px-4 py-3 backdrop-blur-md lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-white/10 p-1.5 text-slate-300 hover:bg-white/5 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-xs">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-2.5 py-0.5 font-medium text-emerald-300">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Platform Online
              </span>
              <span className="hidden text-slate-500 sm:inline">•</span>
              <span className="hidden text-slate-400 sm:inline">
                Dept: <strong className="text-slate-200">{user?.department || "Operations"}</strong>
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <NavLink
              to="/notifications"
              className="rounded-lg border border-white/10 bg-white/[0.03] p-2 text-slate-300 transition hover:border-cyan-400/40 hover:text-white"
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
            </NavLink>
            <div className="flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs">
              <div className="flex h-5 w-5 items-center justify-center rounded-full bg-gradient-to-br from-cyan-400 to-blue-600 text-[10px] font-bold text-white uppercase">
                {(user?.username || "U").slice(0, 1)}
              </div>
              <span className="font-medium text-white">{user?.username}</span>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-8">
          <div className="mx-auto max-w-7xl">{<Outlet />}</div>
        </main>
      </div>
    </div>
  );
}
