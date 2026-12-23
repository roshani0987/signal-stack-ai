import React, { useCallback, useEffect, useState } from "react";
import { Download, ExternalLink, FileText, Loader2, Printer, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

export function MondayBriefPage() {
  const { activeCompany } = useActiveCompany();
  const [briefs, setBriefs] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const list = await api.listBriefs(activeCompany.id);
      setBriefs(list);
      if (list.length > 0) setSelectedId((prev) => (prev && list.some((b) => b.id === prev) ? prev : list[0].id));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleGenerate = async () => {
    if (!activeCompany) return;
    setGenerating(true);
    setError("");
    try {
      const created = await api.generateBrief(activeCompany.id);
      await load();
      setSelectedId(created.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  };

  const handleActionStatus = async (actionId, status) => {
    try {
      await api.updateActionStatus(actionId, status);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!activeCompany) {
    return <EmptyState icon={FileText} title="No Company Selected" description="Select a company to generate or view its Monday Morning Intelligence Brief." />;
  }

  const activeBrief = briefs.find((b) => b.id === selectedId) || briefs[0] || null;
  const sec = activeBrief?.structured_payload?.sections || {};

  const renderSignalGroup = (title, items, emptyText) => (
    <section className="glass-card print-container rounded-2xl p-5">
      <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-purple-300">{title}</h3>
      {!items || items.length === 0 ? (
        <p className="text-xs italic text-slate-400">{emptyText}</p>
      ) : (
        <div className="space-y-3">
          {items.map((item, idx) => (
            <div key={idx} className="rounded-xl border border-white/10 bg-charcoal p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-sm font-bold text-white">{item.title}</h4>
                <Badge tone={item.priority_tier === "HIGH" ? "rose" : "blue"}>
                  {item.priority_tier} • {item.total_score}/100
                </Badge>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-3 text-[11px] text-slate-400">
                <span>Source: <b className="text-slate-200">{item.original_source}</b></span>
                <span>Published: {item.publication_date}</span>
                <span>Discovered: {item.discovery_date}</span>
                <span>Verification: <b className="text-emerald-300">{item.verification_status}</b></span>
              </div>
              <p className="mt-2 text-xs italic text-slate-300">"{item.evidence_snippet}"</p>
              <p className="mt-1.5 text-xs text-slate-300"><b>Impact:</b> {item.business_impact}</p>
              <p className="mt-1 text-xs text-emerald-300"><b>Action:</b> {item.recommended_action}</p>
              {item.direct_url?.startsWith("http") && (
                <a
                  href={item.direct_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-flex items-center gap-1 text-xs text-blue-400 hover:underline"
                >
                  {item.direct_url} <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Monday Morning Brief — ${activeCompany.name}`}
        subtitle="10-section evidence-backed executive intelligence report with PDF export and printable layout."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
            {briefs.length > 0 && (
              <select
                value={activeBrief?.id || ""}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="rounded-xl border border-white/15 bg-panel px-3 py-2 text-xs text-white"
              >
                {briefs.map((b) => (
                  <option key={b.id} value={b.id}>
                    #{b.id} — {b.period_label} ({new Date(b.created_at).toLocaleDateString()})
                  </option>
                ))}
              </select>
            )}
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
            >
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Generate Brief
            </button>
            {activeBrief && (
              <>
                <a
                  href={api.getBriefPdfUrl(activeBrief.id)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-panel px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/10"
                >
                  <Download className="h-3.5 w-3.5 text-blue-400" />
                  Export PDF
                </a>
                <button
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-panel px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/10"
                >
                  <Printer className="h-3.5 w-3.5 text-purple-400" />
                  Print Report
                </button>
              </>
            )}
          </div>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {loading ? (
        <LoadingSpinner />
      ) : !activeBrief ? (
        <EmptyState
          icon={FileText}
          title="No Monday Briefs Generated Yet"
          description="Click 'Generate Brief' above to compile your 10-section executive briefing from stored signals."
        />
      ) : (
        <div className="space-y-5">
          {/* 1. Executive Summary */}
          <section className="glass-card print-container rounded-2xl border border-purple-500/25 p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-white">{activeBrief.title}</h2>
              <Badge tone="emerald">Saved Brief #{activeBrief.id}</Badge>
            </div>
            <h3 className="mt-4 text-xs font-bold uppercase tracking-wider text-purple-300">1. Executive Summary</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-200">{sec["1_executive_summary"]}</p>
          </section>

          {renderSignalGroup("2. Customer Signals", sec["2_customer_signals"], "No meaningful customer signals collected in this period.")}
          {renderSignalGroup("3. Competitor Intelligence", sec["3_competitor_intelligence"], "No meaningful competitor developments collected in this period.")}
          {renderSignalGroup("4. Market Intelligence", sec["4_market_intelligence"], "No meaningful market or regulatory developments collected in this period.")}
          {renderSignalGroup("5. Internal Business Intelligence", sec["5_internal_intelligence"], "No internal documents uploaded or analyzed in this period.")}

          {/* 6. Opportunities */}
          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-2 text-sm font-bold uppercase tracking-wider text-emerald-300">6. Opportunities Identified</h3>
            <p className="mb-3 text-xs text-slate-400">{sec["6_opportunities"]?.note}</p>
            <div className="space-y-2.5">
              {(sec["6_opportunities"]?.items || []).map((o, idx) => (
                <div key={idx} className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3.5 text-xs">
                  <p className="font-bold text-white">{o.title}</p>
                  <p className="mt-1 text-emerald-200">{o.recommended_action}</p>
                  {o.direct_url?.startsWith("http") && (
                    <a href={o.direct_url} target="_blank" rel="noreferrer" className="mt-1 inline-block text-blue-400 hover:underline">
                      {o.direct_url}
                    </a>
                  )}
                </div>
              ))}
            </div>
          </section>

          {renderSignalGroup("7. Risks & Threats", sec["7_risks_and_threats"], "No active risks or threats detected in this period.")}

          {/* 8. Recommended Actions */}
          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-purple-300">8. Recommended Actions for This Week</h3>
            {(!activeBrief.actions || activeBrief.actions.length === 0) ? (
              <p className="text-xs italic text-slate-400">No actions generated yet.</p>
            ) : (
              <div className="space-y-2.5">
                {activeBrief.actions.map((act) => (
                  <div key={act.id} className="flex flex-col gap-2 rounded-xl border border-white/10 bg-charcoal p-3.5 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone={act.priority === "HIGH" ? "rose" : "amber"}>{act.priority}</Badge>
                        <span className="text-xs font-semibold text-white">{act.action_title}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-400">{act.rationale}</p>
                    </div>
                    <select
                      value={act.status}
                      onChange={(e) => handleActionStatus(act.id, e.target.value)}
                      className="no-print rounded-lg border border-white/15 bg-panel px-2.5 py-1 text-xs text-white"
                    >
                      <option value="OPEN">OPEN</option>
                      <option value="IN_PROGRESS">IN_PROGRESS</option>
                      <option value="DONE">DONE</option>
                    </select>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* 9. Watchlist */}
          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-blue-300">9. What We Should Watch</h3>
            <ul className="space-y-2 text-xs text-slate-300">
              {(sec["9_watchlist"] || []).map((w, i) => (
                <li key={i} className="rounded-lg bg-white/5 px-3 py-2">{w}</li>
              ))}
            </ul>
          </section>

          {/* 10. Source Appendix */}
          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">10. Source Appendix</h3>
            <div className="space-y-1.5 text-xs">
              {(sec["10_source_appendix"] || []).map((s, i) => (
                <div key={i} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-charcoal px-3 py-2">
                  <span className="text-slate-200">
                    <b>[{s.category}]</b> {s.source_name}
                  </span>
                  <span className="text-slate-400">{s.verification_status}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
