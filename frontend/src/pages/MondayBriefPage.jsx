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
      <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-purple-700">{title}</h3>
      {!items || items.length === 0 ? (
        <p className="text-xs italic text-slate-500">{emptyText}</p>
      ) : (
        <div className="space-y-3">
          {items.map((item, idx) => (
            <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-sm font-bold text-slate-900">{item.title}</h4>
                <Badge tone={item.priority_tier === "HIGH" ? "rose" : "blue"}>
                  {item.priority_tier} • {item.total_score}/100
                </Badge>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-3 text-[11px] text-slate-500">
                <span>Source: <b className="text-slate-800">{item.original_source}</b></span>
                <span>Published: {item.publication_date}</span>
                <span>Discovered: {item.discovery_date}</span>
                <span>Verification: <b className="text-emerald-700">{item.verification_status}</b></span>
              </div>
              <p className="mt-2 text-xs italic text-slate-700">"{item.evidence_snippet}"</p>
              <p className="mt-1.5 text-xs text-slate-700"><b>Impact:</b> {item.business_impact}</p>
              <p className="mt-1 text-xs text-emerald-700"><b>Action:</b> {item.recommended_action}</p>
              {item.direct_url?.startsWith("http") && (
                <a
                  href={item.direct_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-flex items-center gap-1 text-xs text-blue-600 hover:underline"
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
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-800"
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
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                >
                  <Download className="h-3.5 w-3.5 text-blue-600" />
                  Export PDF
                </a>
                <button
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                >
                  <Printer className="h-3.5 w-3.5 text-purple-600" />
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
          <section className="glass-card print-container rounded-2xl border border-purple-200 p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-slate-900">{activeBrief.title}</h2>
              <Badge tone="emerald">Saved Brief #{activeBrief.id}</Badge>
            </div>
            <h3 className="mt-4 text-xs font-bold uppercase tracking-wider text-purple-700">1. Executive Summary</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-700">{sec["1_executive_summary"]}</p>
          </section>

          {renderSignalGroup("2. Customer Signals", sec["2_customer_signals"], "No meaningful customer signals collected in this period.")}
          {renderSignalGroup("3. Competitor Intelligence", sec["3_competitor_intelligence"], "No meaningful competitor developments collected in this period.")}
          {renderSignalGroup("4. Market Intelligence", sec["4_market_intelligence"], "No meaningful market or regulatory developments collected in this period.")}
          {renderSignalGroup("5. Internal Business Intelligence", sec["5_internal_intelligence"], "No internal documents uploaded or analyzed in this period.")}

          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-2 text-sm font-bold uppercase tracking-wider text-emerald-700">6. Opportunities Identified</h3>
            <p className="mb-3 text-xs text-slate-500">{sec["6_opportunities"]?.note}</p>
            <div className="space-y-2.5">
              {(sec["6_opportunities"]?.items || []).map((o, idx) => (
                <div key={idx} className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 text-xs">
                  <p className="font-bold text-slate-900">{o.title}</p>
                  <p className="mt-1 text-emerald-800">{o.recommended_action}</p>
                  {o.direct_url?.startsWith("http") && (
                    <a href={o.direct_url} target="_blank" rel="noreferrer" className="mt-1 inline-block text-blue-600 hover:underline">
                      {o.direct_url}
                    </a>
                  )}
                </div>
              ))}
            </div>
          </section>

          {renderSignalGroup("7. Risks & Threats", sec["7_risks_and_threats"], "No active risks or threats detected in this period.")}

          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-purple-700">8. Recommended Actions for This Week</h3>
            {(!activeBrief.actions || activeBrief.actions.length === 0) ? (
              <p className="text-xs italic text-slate-500">No actions generated yet.</p>
            ) : (
              <div className="space-y-2.5">
                {activeBrief.actions.map((act) => (
                  <div key={act.id} className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone={act.priority === "HIGH" ? "rose" : "amber"}>{act.priority}</Badge>
                        <span className="text-xs font-semibold text-slate-900">{act.action_title}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-500">{act.rationale}</p>
                    </div>
                    <select
                      value={act.status}
                      onChange={(e) => handleActionStatus(act.id, e.target.value)}
                      className="no-print rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-800"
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

          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-blue-700">9. What We Should Watch</h3>
            <ul className="space-y-2 text-xs text-slate-700">
              {(sec["9_watchlist"] || []).map((w, i) => (
                <li key={i} className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">{w}</li>
              ))}
            </ul>
          </section>

          <section className="glass-card print-container rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-700">10. Source Appendix</h3>
            <div className="space-y-1.5 text-xs">
              {(sec["10_source_appendix"] || []).map((s, i) => (
                <div key={i} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                  <span className="text-slate-800">
                    <b>[{s.category}]</b> {s.source_name}
                  </span>
                  <span className="text-slate-500">{s.verification_status}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
