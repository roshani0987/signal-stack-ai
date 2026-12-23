import React, { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, AlertTriangle, BarChart3, CheckCircle2, Radar, TrendingUp } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { MetricCard } from "../components/MetricCard";
import { ChartCard } from "../components/ChartCard";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

const PIE_COLORS = ["#7C3AED", "#2563EB", "#059669", "#D97706", "#DB2777"];
const LIGHT_TOOLTIP = {
  backgroundColor: "#FFFFFF",
  border: "1px solid #E2E8F0",
  borderRadius: "10px",
  color: "#0F172A",
};

export function AnalyticsDashboardPage() {
  const { activeCompany } = useActiveCompany();
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const ov = await api.getOverview(activeCompany.id);
      setOverview(ov);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  if (!activeCompany) {
    return <EmptyState icon={BarChart3} title="No Company Selected" description="Select a company to inspect database-backed analytics." />;
  }

  const an = overview?.analytics || {};
  const categoryData = Object.entries(an.by_category || {}).map(([name, value]) => ({ name, value }));
  const polarityData = Object.entries(an.by_polarity || {}).map(([name, value]) => ({ name, value }));
  const healthData = Object.entries(overview?.source_health_breakdown || {}).map(([name, value]) => ({ name, value }));
  const dimData = Object.entries(an.dimension_averages || {}).map(([k, v]) => ({
    dimension: k.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase()),
    score: v,
  }));
  const trendData = an.sentiment_trend || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Analytics Dashboard — ${activeCompany.name}`}
        subtitle="Real-time metrics computed directly from stored SQLite database records."
        badge={<Badge tone="blue">Live DB Connected</Badge>}
      />

      <ErrorBanner error={error} onRetry={load} />

      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <MetricCard title="Monitored Sources" value={overview?.total_sources ?? 0} subtitle={`${overview?.active_sources ?? 0} active`} icon={Radar} accent="blue" />
            <MetricCard title="Failed / Blocked" value={overview?.failed_sources ?? 0} subtitle="Sources needing review" icon={AlertTriangle} accent="rose" />
            <MetricCard title="Total Signals" value={overview?.signals_collected ?? 0} subtitle={`${overview?.high_priority_developments ?? 0} high priority`} icon={Activity} accent="purple" />
            <MetricCard title="Opportunities" value={overview?.opportunities ?? 0} subtitle="Positive growth drivers" icon={TrendingUp} accent="emerald" />
            <MetricCard title="Competitors Tracked" value={overview?.competitors_count ?? 0} subtitle={`${overview?.briefs_count ?? 0} saved briefs`} icon={CheckCircle2} accent="amber" />
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard title="Signals by Signal Stack Pillar" subtitle="Distribution across Customers, Competitors, Market & Internal">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categoryData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" stroke="#475569" fontSize={12} />
                    <YAxis stroke="#475569" fontSize={12} allowDecimals={false} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP} />
                    <Bar dataKey="value" radius={[8, 8, 0, 0]} fill="#7C3AED" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title="7-Dimension Signal Score Averages" subtitle="Transparent score profile across collected intelligence">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dimData} layout="vertical" margin={{ left: 30 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" domain={[0, 100]} stroke="#475569" fontSize={11} />
                    <YAxis type="category" dataKey="dimension" stroke="#475569" fontSize={11} width={115} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP} />
                    <Bar dataKey="score" radius={[0, 8, 8, 0]} fill="#2563EB" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title="Customer & Market Sentiment Trend" subtitle="Average sentiment score & signal volume over discovery dates">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="date" stroke="#475569" fontSize={11} />
                    <YAxis stroke="#475569" fontSize={11} />
                    <Tooltip contentStyle={LIGHT_TOOLTIP} />
                    <Area type="monotone" dataKey="avg_score" stroke="#7C3AED" fill="#7C3AED" fillOpacity={0.18} name="Avg Signal Score" />
                    <Area type="monotone" dataKey="signals_count" stroke="#2563EB" fill="#2563EB" fillOpacity={0.14} name="Signals Count" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title="Signal Polarity & Source Health" subtitle="Opportunities vs Threats vs Neutral and Source Health breakdown">
              <div className="grid h-64 grid-cols-2 gap-2">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={polarityData} dataKey="value" nameKey="name" innerRadius={42} outerRadius={72} paddingAngle={3}>
                      {polarityData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={LIGHT_TOOLTIP} />
                  </PieChart>
                </ResponsiveContainer>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={healthData} dataKey="value" nameKey="name" innerRadius={42} outerRadius={72} paddingAngle={3}>
                      {healthData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[(i + 2) % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={LIGHT_TOOLTIP} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>

          <div className="glass-card rounded-2xl p-6">
            <h3 className="mb-3 text-sm font-bold text-slate-900">Top Ranked Recent Developments</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 uppercase text-slate-500">
                  <tr>
                    <th className="py-2.5 pr-4">Title</th>
                    <th className="py-2.5 pr-4">Category</th>
                    <th className="py-2.5 pr-4">Polarity</th>
                    <th className="py-2.5 pr-4">Priority</th>
                    <th className="py-2.5 pr-4">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(overview?.recent_developments || []).map((r) => (
                    <tr key={r.id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{r.title}</td>
                      <td className="py-2.5 pr-4"><Badge tone="blue">{r.category}</Badge></td>
                      <td className="py-2.5 pr-4"><Badge tone={r.signal_polarity === "OPPORTUNITY" ? "emerald" : r.signal_polarity === "THREAT" ? "rose" : "slate"}>{r.signal_polarity}</Badge></td>
                      <td className="py-2.5 pr-4 text-slate-700">{r.priority_tier}</td>
                      <td className="py-2.5 pr-4 font-bold text-purple-700">{r.total_score?.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
