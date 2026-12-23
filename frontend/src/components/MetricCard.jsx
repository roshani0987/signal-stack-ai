import React from "react";

export function MetricCard({ title, value, subtitle, icon: Icon, accent = "purple", trend }) {
  const accentStyles = {
    purple: "from-purple-500/20 to-indigo-500/5 text-purple-400 border-purple-500/20",
    blue: "from-blue-500/20 to-cyan-500/5 text-blue-400 border-blue-500/20",
    emerald: "from-emerald-500/20 to-teal-500/5 text-emerald-400 border-emerald-500/20",
    amber: "from-amber-500/20 to-orange-500/5 text-amber-400 border-amber-500/20",
    rose: "from-rose-500/20 to-pink-500/5 text-rose-400 border-rose-500/20",
  };

  return (
    <div className="glass-card rounded-2xl p-5 transition-all duration-200 hover:border-purple-500/30">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-white">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-400">{subtitle}</p>}
          {trend && <p className="mt-2 text-xs font-medium text-emerald-400">{trend}</p>}
        </div>
        {Icon && (
          <div
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border bg-gradient-to-br ${
              accentStyles[accent] || accentStyles.purple
            }`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
