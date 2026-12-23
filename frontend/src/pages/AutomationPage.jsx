import React, { useCallback, useEffect, useState } from "react";
import { Clock, HeartPulse, Loader2, Play, Save } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { Badge } from "../components/Badge";

export function AutomationPage() {
  const { activeCompany } = useActiveCompany();
  const [jobs, setJobs] = useState([]);
  const [reports, setReports] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [runningJob, setRunningJob] = useState("");
  const [error, setError] = useState("");
  const [resultMsg, setResultMsg] = useState("");

  const [sched, setSched] = useState({
    timezone: "Asia/Kolkata",
    weekly_brief_day: "mon",
    weekly_brief_hour: 7,
    weekly_brief_minute: 30,
    monthly_audit_day: 1,
    monthly_audit_hour: 6,
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [sys, logRows, repRows] = await Promise.all([
        api.getSystemStatus(),
        api.getAuditLogs(activeCompany?.id || null),
        activeCompany ? api.listHealthReports(activeCompany.id) : Promise.resolve([]),
      ]);
      setJobs(sys.scheduler_jobs || []);
      setLogs(logRows);
      setReports(repRows);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load();
  }, [load]);

  const handleRunWeekly = async () => {
    setRunningJob("weekly");
    setResultMsg("");
    setError("");
    try {
      const res = await api.runWeeklyAutomation(activeCompany?.id || null);
      setResultMsg(`Weekly monitoring executed (${res.status}) across ${res.companies_processed} company(ies).`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningJob("");
    }
  };

  const handleRunMonthly = async () => {
    setRunningJob("monthly");
    setResultMsg("");
    setError("");
    try {
      const res = await api.runMonthlyAutomation(activeCompany?.id || null);
      setResultMsg(`Monthly source health audit executed (${res.status}) across ${res.companies_audited} company(ies).`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningJob("");
    }
  };

  const handleSaveSchedule = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.configureScheduler(sched);
      setResultMsg("APScheduler cron schedules updated.");
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Automation & Scheduler"
        subtitle="Independent APScheduler weekly monitoring & Monday Brief job and monthly source health audit."
        actions={
          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleRunWeekly}
              disabled={runningJob !== ""}
              className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white disabled:opacity-60"
            >
              {runningJob === "weekly" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run Weekly Job Now
            </button>
            <button
              onClick={handleRunMonthly}
              disabled={runningJob !== ""}
              className="inline-flex items-center gap-2 rounded-xl border border-blue-500/40 bg-blue-500/15 px-4 py-2 text-xs font-semibold text-blue-200 hover:bg-blue-500/25 disabled:opacity-60"
            >
              {runningJob === "monthly" ? <Loader2 className="h-4 w-4 animate-spin" /> : <HeartPulse className="h-4 w-4" />}
              Run Monthly Audit Now
            </button>
          </div>
        }
      />

      <ErrorBanner error={error} onRetry={load} />

      {resultMsg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          {resultMsg}
        </div>
      )}

      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          {/* Scheduled Jobs Cards */}
          <div className="grid gap-5 md:grid-cols-2">
            {jobs.map((j) => (
              <div key={j.job_key} className="glass-card rounded-2xl p-5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Clock className="h-5 w-5 text-purple-400" />
                    <h3 className="text-sm font-bold text-white">{j.job_name}</h3>
                  </div>
                  <Badge tone={j.last_status === "ERROR" ? "rose" : "emerald"}>{j.last_status}</Badge>
                </div>
                <div className="mt-4 space-y-1.5 text-xs text-slate-300">
                  <p>Schedule: <b className="text-white">{j.schedule_expr}</b> ({j.timezone})</p>
                  <p>Last Execution: <b className="text-white">{j.last_run_at ? new Date(j.last_run_at).toLocaleString() : "Not executed yet"}</b></p>
                  <p>Next Scheduled: <b className="text-blue-300">{j.next_run_at ? new Date(j.next_run_at).toLocaleString() : "—"}</b></p>
                  {j.last_error && <p className="text-rose-300">Error: {j.last_error}</p>}
                </div>
              </div>
            ))}
          </div>

          {/* Schedule Config & Health Reports */}
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={handleSaveSchedule} className="glass-card space-y-3 rounded-2xl p-5">
              <h3 className="text-sm font-bold text-white">Configure Cron Schedules</h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="mb-1 block text-slate-400">Timezone</label>
                  <input value={sched.timezone} onChange={(e) => setSched({ ...sched, timezone: e.target.value })} className="w-full rounded-xl border border-white/10 bg-charcoal px-3 py-2 text-white" />
                </div>
                <div>
                  <label className="mb-1 block text-slate-400">Weekly Day (mon-sun)</label>
                  <input value={sched.weekly_brief_day} onChange={(e) => setSched({ ...sched, weekly_brief_day: e.target.value })} className="w-full rounded-xl border border-white/10 bg-charcoal px-3 py-2 text-white" />
                </div>
                <div>
                  <label className="mb-1 block text-slate-400">Weekly Hour (0-23)</label>
                  <input type="number" value={sched.weekly_brief_hour} onChange={(e) => setSched({ ...sched, weekly_brief_hour: Number(e.target.value) })} className="w-full rounded-xl border border-white/10 bg-charcoal px-3 py-2 text-white" />
                </div>
                <div>
                  <label className="mb-1 block text-slate-400">Monthly Audit Day (1-28)</label>
                  <input type="number" value={sched.monthly_audit_day} onChange={(e) => setSched({ ...sched, monthly_audit_day: Number(e.target.value) })} className="w-full rounded-xl border border-white/10 bg-charcoal px-3 py-2 text-white" />
                </div>
              </div>
              <button type="submit" className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-semibold text-white hover:bg-white/10">
                <Save className="h-3.5 w-3.5" /> Update Schedule
              </button>
            </form>

            <div className="glass-card rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-bold text-white">
                Monthly Source Health Reports {activeCompany ? `(${activeCompany.name})` : ""}
              </h3>
              {reports.length === 0 ? (
                <p className="text-xs text-slate-400">No source health reports generated yet. Click "Run Monthly Audit Now".</p>
              ) : (
                <div className="space-y-3">
                  {reports.slice(0, 3).map((rep) => (
                    <div key={rep.id} className="rounded-xl border border-white/10 bg-charcoal p-3.5 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-white">Audit Report #{rep.id}</span>
                        <span className="text-slate-400">{new Date(rep.created_at).toLocaleString()}</span>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        <Badge tone="emerald">{rep.healthy_count} Healthy</Badge>
                        <Badge tone="amber">{rep.degraded_count} Degraded</Badge>
                        <Badge tone="rose">{rep.dead_count} Dead • {rep.blocked_count} Blocked</Badge>
                        <Badge tone="slate">{rep.duplicate_urls_count} Duplicates</Badge>
                      </div>
                      <ul className="mt-2 space-y-1 text-[11px] text-slate-300">
                        {(rep.recommendations || []).slice(0, 3).map((rec, i) => (
                          <li key={i}>• {rec}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Audit Logs */}
          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-white">System Execution & Audit Log</h3>
            <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
              {logs.map((l) => (
                <div key={l.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-charcoal px-3.5 py-2.5">
                  <div className="flex items-center gap-2">
                    <Badge tone={l.status === "SUCCESS" ? "emerald" : "rose"}>{l.event_type}</Badge>
                    <span className="text-slate-200">{l.details}</span>
                  </div>
                  <span className="text-[11px] text-slate-500">{new Date(l.created_at).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
