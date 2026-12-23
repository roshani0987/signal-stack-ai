import React, { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  Building2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Compass,
  FileSpreadsheet,
  FileText,
  Globe,
  Layers,
  Menu,
  MessageSquare,
  Radar,
  Search,
  Settings,
  Sparkles,
  Swords,
  UserCheck,
  X,
} from "lucide-react";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { api } from "../services/api";

const NAV_GROUPS = [
  {
    label: "Workspace",
    items: [
      { to: "/", label: "Landing Page", icon: Sparkles, end: true },
      { to: "/setup", label: "Company Setup", icon: Building2 },
      { to: "/research", label: "Company Research", icon: Compass },
      { to: "/interview", label: "AI Founder Interview", icon: MessageSquare },
      { to: "/profile", label: "Company Profile", icon: UserCheck },
    ],
  },
  {
    label: "Signal Stack",
    items: [
      { to: "/signal-stack", label: "Signal Stack", icon: Layers },
      { to: "/sources", label: "Source Manager", icon: Globe },
      { to: "/feed", label: "Intelligence Feed", icon: Activity },
      { to: "/competitors", label: "Competitors", icon: Swords },
      { to: "/internal", label: "Internal Upload", icon: FileSpreadsheet },
    ],
  },
  {
    label: "Executive & Ops",
    items: [
      { to: "/briefs", label: "Monday Brief", icon: FileText },
      { to: "/analytics", label: "Analytics", icon: BarChart3 },
      { to: "/automation", label: "Automation", icon: Clock },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function AppLayout({ children }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const navigate = useNavigate();

  const {
    companies,
    activeCompany,
    activeCompanyId,
    selectCompany,
    systemStatus,
    globalSearch,
    setGlobalSearch,
  } = useActiveCompany();

  useEffect(() => {
    if (!notifOpen) return;
    api
      .getAuditLogs(activeCompanyId)
      .then((rows) => setNotifications(rows.slice(0, 8)))
      .catch(() => setNotifications([]));
  }, [notifOpen, activeCompanyId]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    navigate("/feed");
  };

  return (
    <div className="flex min-h-screen bg-white text-slate-900">
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/30 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Collapsible Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex flex-col border-r border-slate-200 bg-slate-50 transition-all duration-200 lg:static ${
          collapsed ? "w-20" : "w-64"
        } ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4">
          <Link to="/" className="flex items-center gap-2.5 overflow-hidden">
            <div className="gradient-brand flex h-9 w-9 shrink-0 items-center justify-center rounded-xl shadow-md shadow-purple-500/20">
              <Radar className="h-5 w-5 text-white" />
            </div>
            {!collapsed && (
              <div className="truncate">
                <div className="text-sm font-bold tracking-tight text-slate-900">SIGNAL STACK</div>
                <div className="text-[10px] font-semibold uppercase tracking-widest text-purple-600">
                  Intelligence AI
                </div>
              </div>
            )}
          </Link>
          <button
            onClick={() => setCollapsed((v) => !v)}
            className="hidden rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:block"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
          <button
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              {!collapsed && (
                <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
                  {group.label}
                </div>
              )}
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.end}
                      onClick={() => setMobileOpen(false)}
                      title={collapsed ? item.label : undefined}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-all ${
                          isActive
                            ? "bg-gradient-to-r from-purple-50 to-blue-50 text-purple-700 ring-1 ring-purple-200 shadow-sm"
                            : "text-slate-600 hover:bg-white hover:text-slate-900"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {!collapsed && (
          <div className="border-t border-slate-200 p-3">
            <div className="rounded-xl border border-slate-200 bg-white p-3">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                AI Engine Mode
              </p>
              <p className="mt-1 truncate text-xs font-semibold text-purple-700">
                {systemStatus?.ai_mode || "Connecting..."}
              </p>
            </div>
          </div>
        )}
      </aside>

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col bg-white">
        {/* Top Navigation */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>

            <form onSubmit={handleSearchSubmit} className="relative hidden sm:block">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Search signals, competitors, sources..."
                className="w-64 rounded-xl border border-slate-200 bg-slate-50 py-1.5 pl-9 pr-3 text-sm text-slate-900 placeholder-slate-400 focus:border-purple-500 focus:bg-white focus:outline-none md:w-80"
              />
            </form>
          </div>

          <div className="flex items-center gap-3">
            {/* Active Company Selector */}
            <div className="flex items-center gap-2">
              <span className="hidden text-xs font-medium text-slate-500 md:inline">Company:</span>
              <select
                value={activeCompanyId || ""}
                onChange={(e) => selectCompany(e.target.value)}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-semibold text-slate-900 focus:border-purple-500 focus:bg-white focus:outline-none"
              >
                {companies.length === 0 && <option value="">No companies yet</option>}
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.industry || "Researching"})
                  </option>
                ))}
              </select>
            </div>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative rounded-xl border border-slate-200 bg-slate-50 p-2 text-slate-600 hover:border-purple-300 hover:bg-white hover:text-slate-900"
                title="Recent system & intelligence activity"
              >
                <Bell className="h-4 w-4" />
                <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-purple-600" />
              </button>

              {notifOpen && (
                <div className="glass-card absolute right-0 mt-2 w-80 rounded-2xl border border-slate-200 bg-white p-3 shadow-xl">
                  <div className="mb-2 flex items-center justify-between border-b border-slate-200 pb-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-700">
                      Recent Activity
                    </span>
                    <button
                      onClick={() => setNotifOpen(false)}
                      className="text-xs text-slate-500 hover:text-slate-900"
                    >
                      Close
                    </button>
                  </div>
                  <div className="max-h-72 space-y-2 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <p className="py-4 text-center text-xs text-slate-500">No recent events.</p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className="rounded-xl bg-slate-50 p-2.5 text-xs">
                          <div className="flex items-center justify-between font-semibold text-purple-700">
                            <span>{n.event_type}</span>
                            <span className="text-[10px] text-slate-400">
                              {n.created_at ? new Date(n.created_at).toLocaleDateString() : ""}
                            </span>
                          </div>
                          <p className="mt-1 text-slate-600">{n.details}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile badge */}
            <Link
              to="/settings"
              className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 hover:border-purple-300 hover:bg-white"
            >
              <div className="gradient-brand flex h-7 w-7 items-center justify-center rounded-lg text-xs font-bold text-white">
                {activeCompany ? activeCompany.name.slice(0, 2).toUpperCase() : "SS"}
              </div>
              <div className="hidden text-left sm:block">
                <div className="text-xs font-semibold text-slate-900">Executive</div>
                <div className="text-[10px] text-slate-500">Strategy Workspace</div>
              </div>
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 bg-white p-4 lg:p-6">{children}</main>
      </div>
    </div>
  );
}
