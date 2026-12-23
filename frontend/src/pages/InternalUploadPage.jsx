import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, FileSpreadsheet, FileUp, Loader2, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

export function InternalUploadPage() {
  const { activeCompany } = useActiveCompany();
  const [docs, setDocs] = useState([]);
  const [internalSignals, setInternalSignals] = useState([]);
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [uploadRes, setUploadRes] = useState(null);

  const load = useCallback(async () => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const [dList, sList] = await Promise.all([
        api.listInternalDocs(activeCompany.id),
        api.listSignals(activeCompany.id, { category: "INTERNAL" }),
      ]);
      setDocs(dList);
      setInternalSignals(sList);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!activeCompany || !file) return;
    setUploading(true);
    setError("");
    setUploadRes(null);
    try {
      const res = await api.uploadInternalDoc(activeCompany.id, file);
      setUploadRes(res);
      setFile(null);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  if (!activeCompany) {
    return <EmptyState icon={FileSpreadsheet} title="No Company Selected" description="Select a company to upload internal business files." />;
  }

  // Aggregate theme counts across all internal signals
  const themeCounts = internalSignals.reduce((acc, s) => {
    const key = s.internal_theme || "Customer Feedback";
    acc[key] = (acc[key] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Internal Intelligence Upload — ${activeCompany.name}`}
        subtitle="Upload CSV, Excel (.xlsx/.xls), PDF, or TXT files to surface customer feedback, sales objections, product requests, and lost-deal reasons."
        badge={<Badge tone="amber">{internalSignals.length} Internal Signals</Badge>}
      />

      <ErrorBanner error={error} onRetry={load} />

      {uploadRes && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>
            Ingested <b>{uploadRes.filename}</b> — extracted <b>{uploadRes.signals_saved}</b> internal intelligence signals.
          </span>
        </div>
      )}

      {/* Upload Dropzone & Theme Summary */}
      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleUpload} className="glass-card flex flex-col justify-between rounded-2xl p-6">
          <div>
            <h2 className="text-base font-bold text-white">Upload Internal Dataset</h2>
            <p className="mt-1 text-xs text-slate-400">
              Supports CRM lost-deal logs, support tickets, interview transcripts, or NPS exports (max 10 MB).
            </p>

            <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-white/15 bg-charcoal px-6 py-10 text-center transition hover:border-purple-500/50">
              <FileUp className="h-8 w-8 text-purple-400" />
              <span className="mt-2 text-sm font-medium text-white">
                {file ? file.name : "Click to select CSV, Excel, PDF, or TXT file"}
              </span>
              <span className="mt-1 text-xs text-slate-400">
                {file ? `${(file.size / 1024).toFixed(1)} KB ready` : ".csv, .xlsx, .xls, .pdf, .txt"}
              </span>
              <input
                type="file"
                accept=".csv,.xlsx,.xls,.pdf,.txt"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="hidden"
              />
            </label>
          </div>

          <button
            type="submit"
            disabled={!file || uploading}
            className="gradient-brand mt-4 flex w-full items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-semibold text-white disabled:opacity-50"
          >
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            {uploading ? "Parsing & Extracting Themes..." : "Upload & Analyze Document"}
          </button>
        </form>

        <div className="glass-card rounded-2xl p-6">
          <h2 className="text-base font-bold text-white">Extracted Internal Themes</h2>
          <p className="mt-1 text-xs text-slate-400">
            Automated classification across the 4 internal intelligence dimensions.
          </p>
          <div className="mt-5 grid grid-cols-2 gap-3">
            {[
              ["Customer Feedback", "blue"],
              ["Sales Objection", "amber"],
              ["Product Request", "purple"],
              ["Lost-Deal Reason", "rose"],
            ].map(([theme, tone]) => (
              <div key={theme} className="rounded-xl border border-white/10 bg-charcoal p-4">
                <Badge tone={tone}>{theme}</Badge>
                <p className="mt-3 text-2xl font-bold text-white">{themeCounts[theme] || 0}</p>
                <p className="mt-0.5 text-[11px] text-slate-400">detected records</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-white">Uploaded Documents ({docs.length})</h3>
            {docs.length === 0 ? (
              <p className="text-xs text-slate-400">No internal documents uploaded yet.</p>
            ) : (
              <div className="space-y-2.5">
                {docs.map((d) => (
                  <div key={d.id} className="rounded-xl border border-white/10 bg-charcoal p-3.5 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{d.filename}</span>
                      <Badge tone="purple">{d.file_type.toUpperCase()} • {d.extracted_signals_count} signals</Badge>
                    </div>
                    <p className="mt-1.5 line-clamp-2 text-slate-400">{d.extracted_summary}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-white">Internal Intelligence Signals ({internalSignals.length})</h3>
            {internalSignals.length === 0 ? (
              <p className="text-xs text-slate-400">Upload a file above to generate internal signals.</p>
            ) : (
              <div className="max-h-96 space-y-2.5 overflow-y-auto pr-1">
                {internalSignals.map((s) => (
                  <div key={s.id} className="rounded-xl border border-white/10 bg-charcoal p-3.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="amber">{s.internal_theme || "Internal"}</Badge>
                      <span className="font-semibold text-purple-300">{s.total_score?.toFixed(0)}/100</span>
                    </div>
                    <p className="mt-1.5 font-semibold text-white">{s.title}</p>
                    <p className="mt-1 text-slate-300">{s.evidence_snippet}</p>
                    <p className="mt-1 text-emerald-300"><b>Action:</b> {s.recommended_action}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
