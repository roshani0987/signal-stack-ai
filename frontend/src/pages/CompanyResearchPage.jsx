import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Compass, ExternalLink, HelpCircle, Lightbulb, Loader2, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

export function CompanyResearchPage() {
  const { activeCompany, refreshCompanies } = useActiveCompany();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [runResult, setRunResult] = useState(null);

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.getProfile(activeCompany.id);
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleRunResearch = async () => {
    if (!activeCompany) return;
    setRunning(true);
    setError("");
    try {
      const res = await api.triggerResearch(activeCompany.id);
      setRunResult(res);
      await load();
      await refreshCompanies(activeCompany.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  if (!activeCompany) {
    return (
      <EmptyState
        icon={Compass}
        title="No Company Selected"
        description="Register or select a company in Company Setup to run public website and search research."
        action={
          <Link to="/setup" className="gradient-brand rounded-xl px-4 py-2 text-sm font-semibold text-white">
            Go to Company Setup
          </Link>
        }
      />
    );
  }

  const profile = data?.profile;
  const meta = profile?.raw_research_meta || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Company Research: ${activeCompany.name}`}
        subtitle="Automated public website crawling, sitemap discovery, search extraction, and epistemic classification."
        badge={<Badge tone="blue">{profile?.industry || activeCompany.industry || "Researching"}</Badge>}
        actions={
          <button
            onClick={handleRunResearch}
            disabled={running}
            className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold text-white shadow-md shadow-purple-500/20 disabled:opacity-60"
          >
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            {running ? "Crawling Public Web..." : "Re-Run Live Research"}
          </button>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {runResult && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          Research completed in <b>{runResult.meta?.provider_mode}</b> — crawled{" "}
          <b>{runResult.meta?.crawled_pages_count}</b> page(s), found <b>{runResult.meta?.sitemap_urls_count}</b> sitemap URLs,
          and processed <b>{runResult.meta?.search_hits_count}</b> search hits ({runResult.competitors_count} competitors).
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading research findings..." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="glass-card rounded-2xl p-4">
              <p className="text-xs font-semibold uppercase text-slate-500">Website Crawl Status</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{meta.site_crawl_status || "COMPLETED"}</p>
              <a
                href={activeCompany.website}
                target="_blank"
                rel="noreferrer"
                className="mt-1 inline-flex items-center gap-1 text-xs text-blue-600 hover:underline"
              >
                {activeCompany.website} <ExternalLink className="h-3 w-3" />
              </a>
            </div>
            <div className="glass-card rounded-2xl p-4">
              <p className="text-xs font-semibold uppercase text-slate-500">Pages & Sitemaps</p>
              <p className="mt-1 text-lg font-bold text-slate-900">
                {meta.crawled_pages_count ?? 0} pages • {meta.sitemap_urls_count ?? 0} sitemap
              </p>
              <p className="mt-1 text-xs text-slate-500">Robots.txt compliant</p>
            </div>
            <div className="glass-card rounded-2xl p-4">
              <p className="text-xs font-semibold uppercase text-slate-500">Search Records Analyzed</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{meta.search_hits_count ?? 0}</p>
              <p className="mt-1 text-xs text-slate-500">DuckDuckGo + Google News RSS</p>
            </div>
            <div className="glass-card rounded-2xl p-4">
              <p className="text-xs font-semibold uppercase text-slate-500">Synthesis Engine</p>
              <p className="mt-1 truncate text-sm font-bold text-purple-700">{meta.provider_mode || "Rule-Based Fallback"}</p>
              <p className="mt-1 text-xs text-slate-500">Zero fabricated evidence</p>
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-3">
            <div className="glass-card rounded-2xl border border-emerald-200 p-5">
              <div className="mb-3 flex items-center gap-2 text-emerald-700">
                <ShieldCheck className="h-5 w-5" />
                <h3 className="text-sm font-bold uppercase tracking-wider">Verified Facts</h3>
              </div>
              <ul className="space-y-2.5 text-xs leading-relaxed text-slate-700">
                {(profile?.verified_facts || []).map((f, idx) => (
                  <li key={idx} className="rounded-xl border border-emerald-100 bg-emerald-50/70 p-2.5">
                    {f}
                  </li>
                ))}
              </ul>
            </div>

            <div className="glass-card rounded-2xl border border-purple-200 p-5">
              <div className="mb-3 flex items-center gap-2 text-purple-700">
                <Lightbulb className="h-5 w-5" />
                <h3 className="text-sm font-bold uppercase tracking-wider">AI Interpretations</h3>
              </div>
              <ul className="space-y-2.5 text-xs leading-relaxed text-slate-700">
                {(profile?.ai_interpretations || []).map((f, idx) => (
                  <li key={idx} className="rounded-xl border border-purple-100 bg-purple-50/70 p-2.5">
                    {f}
                  </li>
                ))}
              </ul>
            </div>

            <div className="glass-card rounded-2xl border border-amber-200 p-5">
              <div className="mb-3 flex items-center gap-2 text-amber-700">
                <HelpCircle className="h-5 w-5" />
                <h3 className="text-sm font-bold uppercase tracking-wider">Unverified Assumptions</h3>
              </div>
              <ul className="space-y-2.5 text-xs leading-relaxed text-slate-700">
                {(profile?.unverified_assumptions || []).map((f, idx) => (
                  <li key={idx} className="rounded-xl border border-amber-100 bg-amber-50/70 p-2.5">
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="flex justify-end gap-3">
            <Link
              to="/interview"
              className="gradient-brand rounded-xl px-4 py-2 text-sm font-semibold text-white"
            >
              Proceed to 10-Question Founder Interview →
            </Link>
          </div>
        </>
      )}
    </div>
  );
}
