import React, { useCallback, useEffect, useState } from "react";
import { ExternalLink, Plus, Swords, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";
import { Modal } from "../components/Modal";

export function CompetitorIntelligencePage() {
  const { activeCompany } = useActiveCompany();
  const [competitors, setCompetitors] = useState([]);
  const [compSignals, setCompSignals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    name: "",
    website: "",
    competitor_type: "Direct",
    why_it_matters: "",
    monitoring_focus: "Pricing changes, product launches, partnerships, positioning, expansion, reviews",
  });

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const [comps, sigs] = await Promise.all([
        api.listCompetitors(activeCompany.id),
        api.listSignals(activeCompany.id, { category: "COMPETITORS" }),
      ]);
      setCompetitors(comps);
      setCompSignals(sigs);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!activeCompany) return;
    try {
      await api.createCompetitor(activeCompany.id, form);
      setModalOpen(false);
      setForm({
        name: "",
        website: "",
        competitor_type: "Direct",
        why_it_matters: "",
        monitoring_focus: "Pricing changes, product launches, partnerships, positioning, expansion, reviews",
      });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Remove this competitor?")) return;
    try {
      await api.deleteCompetitor(id);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!activeCompany) {
    return <EmptyState icon={Swords} title="No Company Selected" description="Select a company to view discovered competitors." />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Competitor Intelligence — ${activeCompany.name}`}
        subtitle="Dynamically discovered direct & substitute rivals tracked for pricing, launches, partnerships, expansion, and reviews."
        badge={<Badge tone="blue">{competitors.length} Competitors Tracked</Badge>}
        actions={
          <button
            onClick={() => setModalOpen(true)}
            className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" />
            Add Competitor
          </button>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {competitors.map((comp) => (
              <div key={comp.id} className="glass-card flex flex-col justify-between rounded-2xl p-5">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-bold text-slate-900">{comp.name}</h3>
                      {comp.website && (
                        <a
                          href={comp.website}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-0.5 inline-flex items-center gap-1 text-xs text-blue-600 hover:underline"
                        >
                          {comp.website} <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                    <Badge tone="purple">{comp.competitor_type}</Badge>
                  </div>
                  <p className="mt-3 text-xs leading-relaxed text-slate-700">
                    {comp.why_it_matters || "Active market competitor in the same customer segment."}
                  </p>
                  <p className="mt-2 text-[11px] text-slate-500">
                    <b className="text-slate-700">Monitoring focus:</b> {comp.monitoring_focus}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-200 pt-3 text-xs">
                  <span className="font-medium text-purple-700">{comp.signals_count} linked signals</span>
                  <button
                    onClick={() => handleDelete(comp.id)}
                    className="rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="glass-card rounded-2xl p-6">
            <h2 className="mb-4 text-base font-bold text-slate-900">
              Recent Competitive Developments ({compSignals.length})
            </h2>
            {compSignals.length === 0 ? (
              <p className="text-sm text-slate-500">
                No competitor signals crawled yet. Approve competitor sources in Source Manager and run a crawl.
              </p>
            ) : (
              <div className="space-y-3">
                {compSignals.slice(0, 10).map((s) => (
                  <div key={s.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-sm font-semibold text-slate-900">{s.title}</h4>
                      <Badge tone={s.signal_polarity === "THREAT" ? "rose" : "emerald"}>
                        {s.signal_polarity} • {s.total_score?.toFixed(0)}
                      </Badge>
                    </div>
                    <p className="mt-1 text-xs text-slate-700">{s.evidence_snippet}</p>
                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                      <span>{s.source_name}</span>
                      <a href={s.source_url} target="_blank" rel="noreferrer" className="text-blue-600 hover:underline">
                        Open Source →
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add Competitor to Monitor">
        <form onSubmit={handleAdd} className="space-y-3.5">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Competitor Name *</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Website URL</label>
            <input
              type="text"
              value={form.website}
              onChange={(e) => setForm({ ...form, website: e.target.value })}
              placeholder="https://..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Type</label>
            <select
              value={form.competitor_type}
              onChange={(e) => setForm({ ...form, competitor_type: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            >
              <option value="Direct">Direct</option>
              <option value="Indirect">Indirect</option>
              <option value="Substitute">Substitute</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Why It Matters</label>
            <textarea
              rows={2}
              value={form.why_it_matters}
              onChange={(e) => setForm({ ...form, why_it_matters: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <button type="submit" className="gradient-brand w-full rounded-xl py-2.5 text-sm font-semibold text-white">
            Save Competitor
          </button>
        </form>
      </Modal>
    </div>
  );
}
