import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Edit3, RefreshCw, Save, ShieldCheck, UserCheck } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

export function CompanyProfilePage() {
  const { activeCompany } = useActiveCompany();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.getProfile(activeCompany.id);
      setData(res);
      setForm({
        overview: res.profile.overview || "",
        industry: res.profile.industry || "",
        business_model: res.profile.business_model || "",
        positioning: res.profile.positioning || "",
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSave = async () => {
    if (!activeCompany) return;
    setError("");
    try {
      await api.updateProfile(activeCompany.id, form);
      setEditing(false);
      setMsg("Company intelligence profile updated.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSyncInterview = async () => {
    if (!activeCompany) return;
    setError("");
    try {
      await api.syncProfileFromInterview(activeCompany.id);
      setMsg("Profile synchronized with latest founder interview answers.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!activeCompany) {
    return <EmptyState icon={UserCheck} title="No Company Selected" description="Select a company to view its profile." />;
  }

  const p = data?.profile;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Company Intelligence Profile — ${activeCompany.name}`}
        subtitle="Structured business profile combining verified public evidence, AI interpretations, and founder interview insights."
        badge={<Badge tone="purple">{p?.industry || activeCompany.industry}</Badge>}
        actions={
          <>
            <button
              onClick={handleSyncInterview}
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-panel px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-white/10"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Sync Interview Answers
            </button>
            <button
              onClick={() => (editing ? handleSave() : setEditing(true))}
              className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
            >
              {editing ? <Save className="h-3.5 w-3.5" /> : <Edit3 className="h-3.5 w-3.5" />}
              {editing ? "Save Changes" : "Edit Profile"}
            </button>
          </>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {msg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>{msg}</span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-6">
          <div className="glass-card rounded-2xl p-6 space-y-4">
            <h2 className="text-sm font-bold uppercase tracking-wider text-purple-300">Strategic Overview</h2>
            {editing ? (
              <div className="grid gap-4 md:grid-cols-2">
                <div className="md:col-span-2">
                  <label className="mb-1 block text-xs text-slate-400">Overview</label>
                  <textarea
                    rows={3}
                    value={form.overview}
                    onChange={(e) => setForm({ ...form, overview: e.target.value })}
                    className="w-full rounded-xl border border-white/15 bg-charcoal p-3 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Business Model</label>
                  <textarea
                    rows={3}
                    value={form.business_model}
                    onChange={(e) => setForm({ ...form, business_model: e.target.value })}
                    className="w-full rounded-xl border border-white/15 bg-charcoal p-3 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-400">Positioning</label>
                  <textarea
                    rows={3}
                    value={form.positioning}
                    onChange={(e) => setForm({ ...form, positioning: e.target.value })}
                    className="w-full rounded-xl border border-white/15 bg-charcoal p-3 text-sm text-white"
                  />
                </div>
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2">
                <div className="md:col-span-2">
                  <p className="text-sm leading-relaxed text-slate-200">{p?.overview}</p>
                </div>
                <div className="rounded-xl bg-white/[0.03] p-4">
                  <p className="text-xs font-semibold uppercase text-slate-400">Business Model</p>
                  <p className="mt-1.5 text-sm text-slate-200">{p?.business_model}</p>
                </div>
                <div className="rounded-xl bg-white/[0.03] p-4">
                  <p className="text-xs font-semibold uppercase text-slate-400">Industry Positioning</p>
                  <p className="mt-1.5 text-sm text-slate-200">{p?.positioning}</p>
                </div>
              </div>
            )}
          </div>

          {/* Offerings, Customers, Priorities */}
          <div className="grid gap-5 md:grid-cols-3">
            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-white">Products & Services</h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.products_services || []).map((item, i) => (
                  <li key={i} className="rounded-lg bg-white/5 px-3 py-2">{item}</li>
                ))}
              </ul>
            </div>
            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-white">Target Customers</h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.target_customers || []).map((item, i) => (
                  <li key={i} className="rounded-lg bg-white/5 px-3 py-2">{item}</li>
                ))}
              </ul>
            </div>
            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-white">Strategic Priorities</h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.strategic_priorities || []).map((item, i) => (
                  <li key={i} className="rounded-lg bg-purple-500/10 px-3 py-2 text-purple-200">{item}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Verified vs AI Interpretations vs Unverified Assumptions */}
          <div className="grid gap-5 lg:grid-cols-3">
            <div className="glass-card rounded-2xl p-5">
              <div className="mb-3 flex items-center gap-2 text-emerald-400">
                <ShieldCheck className="h-4 w-4" />
                <h3 className="text-sm font-bold">Verified Facts & Leadership Inputs</h3>
              </div>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.verified_facts || []).map((f, i) => (
                  <li key={i} className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-2.5">{f}</li>
                ))}
              </ul>
            </div>
            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-purple-300">AI-Generated Interpretations</h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.ai_interpretations || []).map((f, i) => (
                  <li key={i} className="rounded-lg border border-purple-500/20 bg-purple-500/5 p-2.5">{f}</li>
                ))}
              </ul>
            </div>
            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-amber-300">Unverified Assumptions</h3>
              <ul className="space-y-2 text-xs text-slate-300">
                {(p?.unverified_assumptions || []).map((f, i) => (
                  <li key={i} className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-2.5">{f}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
