import React, { useCallback, useEffect, useState } from "react";
import {
  Check,
  ExternalLink,
  Globe,
  HeartPulse,
  History,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";
import { Modal } from "../components/Modal";

export function SourceManagerPage() {
  const { activeCompany } = useActiveCompany();
  const [sources, setSources] = useState([]);
  const [catFilter, setCatFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [addOpen, setAddOpen] = useState(false);
  const [newSource, setNewSource] = useState({
    name: "",
    url: "",
    category: "MARKET",
    source_type: "webpage",
    reason_for_inclusion: "",
    credibility_score: 80,
  });

  const [historyModal, setHistoryModal] = useState({ open: false, source: null, rows: [] });

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const list = await api.listSources(activeCompany.id, catFilter);
      setSources(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany, catFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const handleApproval = async (id, approval_status) => {
    try {
      await api.setSourceApproval(id, { approval_status });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleHealthCheck = async (id) => {
    try {
      await api.checkSourceHealth(id);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Remove this source?")) return;
    try {
      await api.deleteSource(id);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleOpenHistory = async (src) => {
    try {
      const rows = await api.getSourceHistory(src.id);
      setHistoryModal({ open: true, source: src, rows });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddSubmit = async (e) => {
    e.preventDefault();
    if (!activeCompany) return;
    try {
      await api.createSource(activeCompany.id, { ...newSource, approval_status: "APPROVED" });
      setAddOpen(false);
      setNewSource({
        name: "",
        url: "",
        category: "MARKET",
        source_type: "webpage",
        reason_for_inclusion: "",
        credibility_score: 80,
      });
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (!activeCompany) {
    return <EmptyState icon={Globe} title="No Company Selected" description="Select a company to manage its Signal Stack sources." />;
  }

  const visibleSources = sources.filter(
    (s) => statusFilter === "ALL" || s.approval_status === statusFilter
  );
  const approvedCount = sources.filter((s) => s.approval_status === "APPROVED").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Source Manager — ${activeCompany.name}`}
        subtitle="Dynamically discovered & curated intelligence sources with credibility, relevance justification, and health monitoring."
        badge={<Badge tone="emerald">{approvedCount} Approved / {sources.length} Total</Badge>}
        actions={
          <button
            onClick={() => setAddOpen(true)}
            className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" />
            Add Source Manually
          </button>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {["ALL", "CUSTOMERS", "COMPETITORS", "MARKET", "INTERNAL"].map((cat) => (
            <button
              key={cat}
              onClick={() => setCatFilter(cat)}
              className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                catFilter === cat
                  ? "gradient-brand text-white"
                  : "border border-white/10 bg-panel text-slate-300 hover:bg-white/10"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-white/10 bg-panel px-3 py-1.5 text-xs text-slate-200"
        >
          <option value="ALL">All Statuses</option>
          <option value="APPROVED">Approved Only</option>
          <option value="PENDING">Pending Review</option>
          <option value="REJECTED">Rejected</option>
        </select>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : visibleSources.length === 0 ? (
        <EmptyState icon={Globe} title="No Matching Sources" description="Try another category filter or add a source manually." />
      ) : (
        <div className="space-y-3">
          {visibleSources.map((src) => (
            <div key={src.id} className="glass-card rounded-2xl p-4 transition hover:border-purple-500/30">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-bold text-white">{src.name}</h3>
                    <Badge tone="blue">{src.category}</Badge>
                    <Badge tone="slate">{src.source_type}</Badge>
                    <Badge
                      tone={
                        src.approval_status === "APPROVED"
                          ? "emerald"
                          : src.approval_status === "PENDING"
                          ? "amber"
                          : "rose"
                      }
                    >
                      {src.approval_status}
                    </Badge>
                    <Badge
                      tone={
                        src.health_status === "HEALTHY"
                          ? "emerald"
                          : src.health_status === "UNKNOWN"
                          ? "slate"
                          : "rose"
                      }
                    >
                      {src.health_status}
                    </Badge>
                  </div>

                  {src.url.startsWith("http") ? (
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex max-w-full items-center gap-1 truncate text-xs text-blue-400 hover:underline"
                    >
                      {src.url} <ExternalLink className="h-3 w-3 shrink-0" />
                    </a>
                  ) : (
                    <span className="text-xs text-slate-400">{src.url}</span>
                  )}

                  <p className="text-xs text-slate-300">
                    <span className="font-semibold text-purple-300">Why relevant:</span> {src.reason_for_inclusion}
                  </p>

                  <div className="flex flex-wrap gap-4 text-[11px] text-slate-400">
                    <span>Credibility: <b className="text-white">{src.credibility_score?.toFixed(0)}</b></span>
                    <span>Relevance: <b className="text-white">{src.relevance_score?.toFixed(0)}</b></span>
                    <span>Monitoring: <b className="text-white">{src.monitoring_status}</b></span>
                    <span>Last checked: {src.last_checked ? new Date(src.last_checked).toLocaleString() : "Never"}</span>
                    <span>Last crawl OK: {src.last_successful_crawl ? new Date(src.last_successful_crawl).toLocaleString() : "Pending"}</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {src.approval_status !== "APPROVED" && (
                    <button
                      onClick={() => handleApproval(src.id, "APPROVED")}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25"
                    >
                      <Check className="h-3.5 w-3.5" /> Approve
                    </button>
                  )}
                  {src.approval_status !== "REJECTED" && (
                    <button
                      onClick={() => handleApproval(src.id, "REJECTED")}
                      className="inline-flex items-center gap-1 rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20"
                    >
                      <X className="h-3.5 w-3.5" /> Pause
                    </button>
                  )}
                  <button
                    onClick={() => handleHealthCheck(src.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-white/15 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-white/10"
                    title="Check live URL health"
                  >
                    <HeartPulse className="h-3.5 w-3.5 text-blue-400" /> Health
                  </button>
                  <button
                    onClick={() => handleOpenHistory(src)}
                    className="inline-flex items-center gap-1 rounded-lg border border-white/15 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-white/10"
                  >
                    <History className="h-3.5 w-3.5 text-purple-400" /> History
                  </button>
                  <button
                    onClick={() => handleDelete(src.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-500/15 hover:text-rose-400"
                    title="Delete source"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Source Modal */}
      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Public Intelligence Source">
        <form onSubmit={handleAddSubmit} className="space-y-3.5">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-300">Source Name *</label>
            <input
              type="text"
              required
              value={newSource.name}
              onChange={(e) => setNewSource({ ...newSource, name: e.target.value })}
              placeholder="e.g. UGC Official Circulars RSS"
              className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-300">Public URL *</label>
            <input
              type="text"
              required
              value={newSource.url}
              onChange={(e) => setNewSource({ ...newSource, url: e.target.value })}
              placeholder="https://..."
              className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-300">Category</label>
              <select
                value={newSource.category}
                onChange={(e) => setNewSource({ ...newSource, category: e.target.value })}
                className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-sm text-white"
              >
                <option value="CUSTOMERS">CUSTOMERS</option>
                <option value="COMPETITORS">COMPETITORS</option>
                <option value="MARKET">MARKET</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-300">Source Type</label>
              <select
                value={newSource.source_type}
                onChange={(e) => setNewSource({ ...newSource, source_type: e.target.value })}
                className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-sm text-white"
              >
                <option value="webpage">Webpage</option>
                <option value="rss">RSS / Atom Feed</option>
                <option value="google_news_rss">Google News RSS</option>
                <option value="community">Community / Reviews</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-300">Why is this source relevant? *</label>
            <textarea
              rows={2}
              required
              value={newSource.reason_for_inclusion}
              onChange={(e) => setNewSource({ ...newSource, reason_for_inclusion: e.target.value })}
              placeholder="Explain why monitoring this source improves strategic decisions..."
              className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-sm text-white"
            />
          </div>
          <button type="submit" className="gradient-brand w-full rounded-xl py-2.5 text-sm font-semibold text-white">
            Save & Approve Source
          </button>
        </form>
      </Modal>

      {/* Crawl History Modal */}
      <Modal
        open={historyModal.open}
        onClose={() => setHistoryModal({ open: false, source: null, rows: [] })}
        title={`Crawl History — ${historyModal.source?.name || ""}`}
      >
        {historyModal.rows.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">No crawl attempts recorded for this source yet.</p>
        ) : (
          <div className="max-h-80 space-y-2 overflow-y-auto">
            {historyModal.rows.map((h) => (
              <div key={h.id} className="rounded-xl border border-white/10 bg-charcoal p-3 text-xs">
                <div className="flex items-center justify-between">
                  <Badge tone={h.status === "SUCCESS" || h.status === "NO_CHANGE" ? "emerald" : "rose"}>
                    {h.status} {h.http_status ? `(${h.http_status})` : ""}
                  </Badge>
                  <span className="text-slate-400">{new Date(h.crawled_at).toLocaleString()}</span>
                </div>
                <p className="mt-1.5 text-slate-300">
                  Items found: {h.items_found} • Saved: {h.items_saved}
                </p>
                {h.error_message && <p className="mt-1 text-rose-300">{h.error_message}</p>}
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
}
