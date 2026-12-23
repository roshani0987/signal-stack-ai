import React, { useCallback, useEffect, useState } from "react";
import { Activity, ChevronDown, ChevronUp, ExternalLink, Search, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

const DIM_LABELS = [
  ["source_reliability", "Source Reliability"],
  ["evidence_strength", "Evidence Strength"],
  ["strategic_relevance", "Strategic Relevance"],
  ["business_impact", "Business Impact"],
  ["urgency_score", "Urgency"],
  ["recency_score", "Recency"],
  ["novelty_score", "Novelty"],
];

export function IntelligenceFeedPage() {
  const { activeCompany, globalSearch } = useActiveCompany();
  const [signals, setSignals] = useState([]);
  const [category, setCategory] = useState("ALL");
  const [priority, setPriority] = useState("ALL");
  const [polarity, setPolarity] = useState("ALL");
  const [search, setSearch] = useState(globalSearch || "");
  const [expandedId, setExpandedId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setSearch(globalSearch);
  }, [globalSearch]);

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const list = await api.listSignals(activeCompany.id, { category, priority, polarity, search });
      setSignals(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany, category, priority, polarity, search]);

  useEffect(() => {
    load();
  }, [load]);

  if (!activeCompany) {
    return <EmptyState icon={Activity} title="No Company Selected" description="Select a company to view its ranked intelligence feed." />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Intelligence Feed — ${activeCompany.name}`}
        subtitle="Ranked business developments with verbatim evidence, verification status, impact analysis, and 7-dimension scoring."
        badge={<Badge tone="purple">{signals.length} Signals</Badge>}
      />

      <ErrorBanner error={error} onRetry={load} />

      <div className="glass-card flex flex-wrap items-center gap-3 rounded-2xl p-4">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by title, evidence, area..."
            className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder-slate-400 focus:bg-white focus:outline-none"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
          <option value="ALL">All Categories</option>
          <option value="CUSTOMERS">Customers</option>
          <option value="COMPETITORS">Competitors</option>
          <option value="MARKET">Market</option>
          <option value="INTERNAL">Internal</option>
        </select>
        <select value={priority} onChange={(e) => setPriority(e.target.value)} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
          <option value="ALL">All Priorities</option>
          <option value="HIGH">HIGH Priority</option>
          <option value="MEDIUM">MEDIUM Priority</option>
          <option value="LOW">LOW Priority</option>
        </select>
        <select value={polarity} onChange={(e) => setPolarity(e.target.value)} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
          <option value="ALL">All Polarities</option>
          <option value="OPPORTUNITY">Opportunity</option>
          <option value="THREAT">Threat</option>
          <option value="NEUTRAL">Neutral</option>
        </select>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : signals.length === 0 ? (
        <EmptyState
          icon={Activity}
          title="No Signals Found"
          description="Run a monitoring crawl in Signal Stack or upload internal files to populate signals."
        />
      ) : (
        <div className="space-y-4">
          {signals.map((sig) => {
            const isOpen = expandedId === sig.id;
            return (
              <div key={sig.id} className="glass-card rounded-2xl p-5 transition hover:border-purple-300">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                  <div className="flex-1 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="blue">{sig.category}</Badge>
                      <Badge tone={sig.signal_polarity === "OPPORTUNITY" ? "emerald" : sig.signal_polarity === "THREAT" ? "rose" : "slate"}>
                        {sig.signal_polarity}
                      </Badge>
                      <Badge tone={sig.priority_tier === "HIGH" ? "rose" : sig.priority_tier === "MEDIUM" ? "amber" : "slate"}>
                        {sig.priority_tier} ({sig.total_score?.toFixed(1)}/100)
                      </Badge>
                      {sig.internal_theme && <Badge tone="purple">{sig.internal_theme}</Badge>}
                      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700">
                        <ShieldCheck className="h-3.5 w-3.5" /> {sig.verification_status}
                      </span>
                    </div>

                    <h3 className="text-base font-bold text-slate-900">{sig.title}</h3>
                    <p className="text-xs text-slate-700"><b className="text-slate-900">What happened:</b> {sig.what_happened}</p>
                    <p className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs italic text-slate-700">
                      "{sig.evidence_snippet}"
                    </p>
                    <div className="grid gap-2 pt-1 text-xs md:grid-cols-2">
                      <p className="text-slate-700"><b className="text-purple-700">Why it matters:</b> {sig.why_it_matters}</p>
                      <p className="text-emerald-700"><b>Recommended action:</b> {sig.recommended_action}</p>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-row items-center gap-2 lg:flex-col lg:items-end">
                    <div className="text-right text-[11px] text-slate-500">
                      <div>Area: <b className="text-slate-800">{sig.business_area}</b></div>
                      <div>Urgency: <b className="text-slate-800">{sig.urgency_level}</b></div>
                      <div>Discovered: {sig.discovered_at ? new Date(sig.discovered_at).toLocaleDateString() : "—"}</div>
                    </div>
                    {sig.source_url?.startsWith("http") && (
                      <a
                        href={sig.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100"
                      >
                        Original Source <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                    <button
                      onClick={() => setExpandedId(isOpen ? null : sig.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      {isOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                      Score Breakdown
                    </button>
                  </div>
                </div>

                {isOpen && (
                  <div className="mt-4 border-t border-slate-200 pt-4">
                    <p className="mb-3 text-xs font-medium text-purple-700">{sig.score_explanation}</p>
                    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                      {DIM_LABELS.map(([key, label]) => {
                        const val = sig.dimensions?.[key] ?? 0;
                        return (
                          <div key={key} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-slate-600">{label}</span>
                              <span className="font-bold text-slate-900">{val.toFixed(0)}</span>
                            </div>
                            <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                              <div className="gradient-brand h-full" style={{ width: `${Math.min(100, val)}%` }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
