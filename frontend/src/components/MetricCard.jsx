import React from "react";

export function MetricCard({ title, value, subtitle, icon: Icon, accent = "purple", trend }) {
  const accentStyles = {
    purple: "from-purple-50 to-indigo-50 text-purple-600 border-purple-200",
    blue: "from-blue-50 to-cyan-50 text-blue-600 border-blue-200",
    emerald: "from-emerald-50 to-teal-50 text-emerald-600 border-emerald-200",
    amber: "from-amber-50 to-orange-50 text-amber-600 border-amber-200",
    rose: "from-rose-50 to-pink-50 text-rose-600 border-rose-200",
  };

  return (
    <div className="glass-card rounded-2xl p-5 transition-all duration-200 hover:border-purple-300">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
          {trend && <p className="mt-2 text-xs font-medium text-emerald-600">{trend}</p>}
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
