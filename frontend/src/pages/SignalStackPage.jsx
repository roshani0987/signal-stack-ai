import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ExternalLink,
  FileSpreadsheet,
  Globe,
  Layers,
  Loader2,
  Radar,
  RefreshCw,
  Swords,
  TrendingUp,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { MetricCard } from "../components/MetricCard";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

const PILLARS = [
  { key: "CUSTOMERS", label: "Customer Intelligence", icon: Users, tone: "purple", desc: "Complaints, unmet needs, reviews & sentiment" },
  { key: "COMPETITORS", label: "Competitor Intelligence", icon: Swords, tone: "blue", desc: "Pricing, launches, partnerships & positioning" },
  { key: "MARKET", label: "Market Intelligence", icon: Globe, tone: "emerald", desc: "Industry news, regulation, policies & trends" },
  { key: "INTERNAL", label: "Internal Intelligence", icon: FileSpreadsheet, tone: "amber", desc: "Sales objections, product requests & lost deals" },
];

export function SignalStackPage() {
  const { activeCompany } = useActiveCompany();
  const [overview, setOverview] = useState(null);
  const [signals, setSignals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [crawling, setCrawling] = useState(false);
  const [crawlMsg, setCrawlMsg] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const [ov, sigs] = await Promise.all([
        api.getOverview(activeCompany.id),
        api.listSignals(activeCompany.id),
      ]);
      setOverview(ov);
      setSignals(sigs);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCrawl = async () => {
    if (!activeCompany) return;
    setCrawling(true);
    setCrawlMsg("");
    setError("");
    try {
      const res = await api.triggerCrawl(activeCompany.id, { max_sources: 20 });
      setCrawlMsg(
        `Crawl complete: checked ${res.sources_checked} approved sources, saved ${res.new_signals} new signals, skipped ${res.duplicates_skipped} duplicates.`
      );
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setCrawling(false);
    }
  };

  if (!activeCompany) {
    return (
      <EmptyState
        icon={Layers}
        title="No Company Selected"
        description="Onboard or select a company to view its 4-pillar Signal Stack dashboard."
      />
    );
  }

  const byCategory = overview?.analytics?.by_category || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Signal Stack Dashboard — ${activeCompany.name}`}
        subtitle="Four independent intelligence pillars continuously feeding executive prioritization."
        badge={<Badge tone="purple">{activeCompany.industry || "General"}</Badge>}
        actions={
          <>
            <button
              onClick={handleCrawl}
              disabled={crawling}
              className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-purple-500/20 disabled:opacity-60"
            >
              {crawling ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
              {crawling ? "Crawling Approved Sources..." : "Run Live Signal Crawl"}
            </button>
            <Link
              to="/briefs"
              className="rounded-xl border border-white/15 bg-panel px-4 py-2 text-xs font-semibold text-white hover:bg-white/10"
            >
              Open Monday Brief
            </Link>
          </>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {crawlMsg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          {crawlMsg}
        </div>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          {/* KPI Strip */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard
              title="Approved Sources"
              value={`${overview?.total_approved_sources ?? 0} / ${overview?.total_sources ?? 0}`}
              subtitle={`${overview?.active_sources ?? 0} active • ${overview?.failed_sources ?? 0} issues`}
              icon={Radar}
              accent="blue"
            />
            <MetricCard
              title="Total Intelligence Signals"
              value={overview?.signals_collected ?? 0}
              subtitle={`${overview?.high_priority_developments ?? 0} high-priority`}
              icon={Activity}
              accent="purple"
            />
            <MetricCard
              title="Opportunities Identified"
              value={overview?.opportunities ?? 0}
              subtitle="Evidence-backed growth signals"
              icon={TrendingUp}
              accent="emerald"
            />
            <MetricCard
              title="Risks & Threats"
              value={overview?.risks ?? 0}
              subtitle="Competitive, customer & policy risks"
              icon={AlertTriangle}
              accent="rose"
            />
          </div>

          {/* 4 Signal Stack Pillars */}
          <div className="grid gap-5 md:grid-cols-2">
            {PILLARS.map((pillar) => {
              const Icon = pillar.icon;
              const topForPillar = signals.filter((s) => s.category === pillar.key).slice(0, 3);
              return (
                <div key={pillar.key} className="glass-card flex flex-col justify-between rounded-2xl p-5">
                  <div>
                    <div className="mb-3 flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/5 text-purple-300">
                          <Icon className="h-5 w-5" />
                        </div>
                        <div>
                          <h3 className="text-sm font-bold text-white">{pillar.label}</h3>
                          <p className="text-xs text-slate-400">{pillar.desc}</p>
                        </div>
                      </div>
                      <Badge tone={pillar.tone}>{byCategory[pillar.key] ?? 0} Signals</Badge>
                    </div>

                    <div className="mt-4 space-y-2.5">
                      {topForPillar.length === 0 ? (
                        <p className="rounded-xl border border-dashed border-white/10 p-4 text-center text-xs text-slate-400">
                          No signals captured in {pillar.label} yet. Approve sources or upload internal files.
                        </p>
                      ) : (
                        topForPillar.map((sig) => (
                          <div key={sig.id} className="rounded-xl border border-white/10 bg-charcoal p-3">
                            <div className="flex items-start justify-between gap-2">
                              <p className="line-clamp-1 text-xs font-semibold text-white">{sig.title}</p>
                              <Badge tone={sig.priority_tier === "HIGH" ? "rose" : sig.priority_tier === "MEDIUM" ? "amber" : "slate"}>
                                {sig.total_score?.toFixed(0)}
                              </Badge>
                            </div>
                            <p className="mt-1 line-clamp-2 text-[11px] text-slate-400">{sig.evidence_snippet}</p>
                            <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                              <span>{sig.business_area}</span>
                              {sig.source_url?.startsWith("http") && (
                                <a
                                  href={sig.source_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 text-blue-400 hover:underline"
                                >
                                  Source <ExternalLink className="h-3 w-3" />
                                </a>
                              )}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="mt-4 flex justify-between border-t border-white/10 pt-3 text-xs">
                    <Link to="/sources" className="text-slate-400 hover:text-white">
                      Manage Sources →
                    </Link>
                    <Link to="/feed" className="font-semibold text-purple-400 hover:text-purple-300">
                      Inspect Feed →
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
