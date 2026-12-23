import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, CheckCircle2, Globe, Loader2, RefreshCw, Sparkles, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { ErrorBanner } from "../components/ErrorBanner";
import { Badge } from "../components/Badge";

export function CompanySetupPage() {
  const { companies, activeCompany, selectCompany, refreshCompanies } = useActiveCompany();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [website, setWebsite] = useState("");
  const [context, setContext] = useState("");
  const [autoResearch, setAutoResearch] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  // Context Reassessment state
  const [editIndustry, setEditIndustry] = useState(activeCompany?.industry || "");
  const [editContext, setEditContext] = useState(activeCompany?.business_context || "");
  const [reassessing, setReassessing] = useState(false);

  React.useEffect(() => {
    if (activeCompany) {
      setEditIndustry(activeCompany.industry || "");
      setEditContext(activeCompany.business_context || "");
    }
  }, [activeCompany]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    setSubmitting(true);
    try {
      const created = await api.createCompany({
        name,
        website,
        business_context: context,
        auto_research: autoResearch,
      });
      await refreshCompanies(created.id);
      setName("");
      setWebsite("");
      setContext("");
      setStatusMsg(`Successfully onboarded ${created.name} (${created.industry || "researched"}).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleReassess = async (e) => {
    e.preventDefault();
    if (!activeCompany) return;
    setError("");
    setStatusMsg("");
    setReassessing(true);
    try {
      const res = await api.updateContext(activeCompany.id, {
        industry: editIndustry,
        business_context: editContext,
        reassess_sources: true,
      });
      await refreshCompanies(activeCompany.id);
      setStatusMsg(
        `Context updated for ${activeCompany.name}. Reassessed ${res.reassessed_sources} intelligence sources & signals.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setReassessing(false);
    }
  };

  const handleDelete = async (id, compName) => {
    if (!window.confirm(`Delete ${compName} and all its intelligence records?`)) return;
    try {
      await api.deleteCompany(id);
      await refreshCompanies();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Company Setup & Context"
        subtitle="Onboard a new company with automatic website research, or update business context to reassess its Signal Stack."
      />

      <ErrorBanner error={error} />

      {statusMsg && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>{statusMsg}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* New Company Form */}
        <form onSubmit={handleCreate} className="glass-card space-y-4 rounded-2xl p-6">
          <div className="flex items-center gap-2.5">
            <div className="gradient-brand flex h-9 w-9 items-center justify-center rounded-xl">
              <Building2 className="h-5 w-5 text-white" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Register New Company</h2>
              <p className="text-xs text-slate-400">Validates public URL, researches website & discovers Signal Stack.</p>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Company Name *</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. MeetUniversity, Stripe, Zomato"
              className="w-full rounded-xl border border-white/10 bg-charcoal px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Public Website URL *</label>
            <input
              type="text"
              required
              value={website}
              onChange={(e) => setWebsite(e.target.value)}
              placeholder="https://www.meetuniversity.com"
              className="w-full rounded-xl border border-white/10 bg-charcoal px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">
              Business Context / Strategic Focus
            </label>
            <textarea
              rows={3}
              value={context}
              onChange={(e) => setContext(e.target.value)}
              placeholder="Describe target market, key offerings, or strategic priorities..."
              className="w-full rounded-xl border border-white/10 bg-charcoal px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none"
            />
          </div>

          <label className="flex cursor-pointer items-center gap-2.5 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={autoResearch}
              onChange={(e) => setAutoResearch(e.target.checked)}
              className="h-4 w-4 rounded border-white/20 bg-charcoal text-purple-600"
            />
            Run automated website research, 10-question interview & source discovery immediately
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="gradient-brand flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-semibold text-white shadow-lg shadow-purple-500/25 disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Researching & Building Signal Stack...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                Create & Research Company
              </>
            )}
          </button>
        </form>

        {/* Update Existing Context & Reassess Signal Stack */}
        <form onSubmit={handleReassess} className="glass-card space-y-4 rounded-2xl p-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-blue-500/30 bg-blue-500/15 text-blue-400">
              <RefreshCw className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Reassess Existing Business Context</h2>
              <p className="text-xs text-slate-400">
                Modify industry or strategic focus for{" "}
                <span className="font-semibold text-purple-300">{activeCompany?.name || "selected company"}</span>{" "}
                and re-score its Signal Stack.
              </p>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Industry Classification</label>
            <input
              type="text"
              value={editIndustry}
              onChange={(e) => setEditIndustry(e.target.value)}
              disabled={!activeCompany}
              className="w-full rounded-xl border border-white/10 bg-charcoal px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none disabled:opacity-50"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Updated Business Context</label>
            <textarea
              rows={4}
              value={editContext}
              onChange={(e) => setEditContext(e.target.value)}
              disabled={!activeCompany}
              placeholder="e.g. Pivoting focus toward UK postgraduate STEM admissions & scholarship matching..."
              className="w-full rounded-xl border border-white/10 bg-charcoal px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none disabled:opacity-50"
            />
          </div>

          <button
            type="submit"
            disabled={!activeCompany || reassessing}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-blue-500/40 bg-blue-500/15 py-2.5 text-sm font-semibold text-blue-200 transition hover:bg-blue-500/25 disabled:opacity-50"
          >
            {reassessing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Update Context & Reassess Signal Stack
          </button>
        </form>
      </div>

      {/* Registered Companies List */}
      <div className="glass-card rounded-2xl p-6">
        <h2 className="mb-4 text-base font-bold text-white">Registered Companies ({companies.length})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-white/10 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-3 pr-4">Company</th>
                <th className="py-3 pr-4">Website</th>
                <th className="py-3 pr-4">Industry</th>
                <th className="py-3 pr-4">Context</th>
                <th className="py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {companies.map((c) => (
                <tr key={c.id} className="hover:bg-white/[0.02]">
                  <td className="py-3 pr-4 font-semibold text-white">
                    {c.name}{" "}
                    {activeCompany?.id === c.id && <Badge tone="purple">Active</Badge>}
                  </td>
                  <td className="py-3 pr-4 text-xs text-blue-400">
                    <a href={c.website} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:underline">
                      <Globe className="h-3.5 w-3.5" /> {c.website}
                    </a>
                  </td>
                  <td className="py-3 pr-4 text-xs text-slate-300">{c.industry || "Unknown"}</td>
                  <td className="max-w-xs truncate py-3 pr-4 text-xs text-slate-400">{c.business_context || "—"}</td>
                  <td className="py-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        onClick={() => {
                          selectCompany(c.id);
                          navigate("/research");
                        }}
                        className="rounded-lg border border-white/15 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-white/10"
                      >
                        Inspect
                      </button>
                      <button
                        onClick={() => handleDelete(c.id, c.name)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-500/15 hover:text-rose-400"
                        title="Delete company"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
