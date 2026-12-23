import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  FileText,
  Layers,
  Radar,
  ShieldCheck,
  Sparkles,
  Swords,
  TrendingUp,
} from "lucide-react";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { Badge } from "../components/Badge";

const PILLARS = [
  {
    title: "Customer Intelligence",
    desc: "Complaints, unmet needs, expectations, reviews, community threads, sentiment & alternatives.",
    tone: "purple",
  },
  {
    title: "Competitor Intelligence",
    desc: "5–10 dynamically discovered rivals tracked for pricing, launches, partnerships & positioning.",
    tone: "blue",
  },
  {
    title: "Market Intelligence",
    desc: "Industry news, regulations, policies, macro shifts, technology trends & growth opportunities.",
    tone: "emerald",
  },
  {
    title: "Internal Intelligence",
    desc: "CSV, Excel, PDF & TXT ingestion extracting sales objections, product requests & lost-deal drivers.",
    tone: "amber",
  },
];

export function LandingPage() {
  const { companies, systemStatus, selectCompany } = useActiveCompany();

  return (
    <div className="space-y-10 pb-10">
      {/* Hero */}
      <section className="glass-card relative overflow-hidden rounded-3xl border border-purple-500/20 p-8 md:p-12">
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-purple-600/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-blue-600/20 blur-3xl" />

        <div className="relative z-10 max-w-3xl">
          <Badge tone="purple" className="mb-4">
            <Sparkles className="h-3.5 w-3.5" />
            AI-Powered Strategic Intelligence Engine
          </Badge>

          <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-5xl">
            Turn Public & Internal Signals into{" "}
            <span className="gradient-text">Monday Morning Decisions.</span>
          </h1>

          <p className="mt-4 text-base leading-relaxed text-slate-300 sm:text-lg">
            Signal Stack AI researches any company from its public web footprint, conducts an
            adaptive 10-question executive interview, discovers 20+ verifiable intelligence sources,
            scores every development across 7 transparent dimensions, and delivers evidence-backed
            Monday Morning Executive Briefs.
          </p>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link
              to="/setup"
              className="gradient-brand inline-flex items-center gap-2 rounded-xl px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-500/25 transition hover:opacity-95"
            >
              <Building2 className="h-4 w-4" />
              Onboard New Company
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/signal-stack"
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              <Layers className="h-4 w-4 text-blue-400" />
              Open Signal Stack
            </Link>
            <Link
              to="/briefs"
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              <FileText className="h-4 w-4 text-purple-400" />
              Monday Morning Brief
            </Link>
          </div>
        </div>
      </section>

      {/* Live System Snapshot */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-400">
            <span>Monitored Companies</span>
            <Building2 className="h-4 w-4 text-purple-400" />
          </div>
          <p className="mt-2 text-3xl font-bold text-white">{systemStatus?.companies_count ?? companies.length}</p>
          <p className="mt-1 text-xs text-slate-400">Multi-industry live workspaces</p>
        </div>
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-400">
            <span>Intelligence Sources</span>
            <Radar className="h-4 w-4 text-blue-400" />
          </div>
          <p className="mt-2 text-3xl font-bold text-white">{systemStatus?.total_sources_count ?? 0}</p>
          <p className="mt-1 text-xs text-slate-400">SSRF-safe & robots.txt checked</p>
        </div>
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-400">
            <span>Verified Signals</span>
            <TrendingUp className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-3xl font-bold text-white">{systemStatus?.total_signals_count ?? 0}</p>
          <p className="mt-1 text-xs text-slate-400">Ranked across 7 dimensions</p>
        </div>
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-400">
            <span>Automation Engine</span>
            <Clock className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 text-lg font-bold text-white">APScheduler Active</p>
          <p className="mt-1 text-xs text-slate-400">Weekly brief & monthly audit</p>
        </div>
      </section>

      {/* Active Workspaces Switcher */}
      {companies.length > 0 && (
        <section className="glass-card rounded-2xl p-6">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-white">Active Intelligence Workspaces</h2>
              <p className="text-xs text-slate-400">
                Select any company to dynamically switch its entire Signal Stack, interview, sources, and Monday Brief.
              </p>
            </div>
            <Link to="/setup" className="text-xs font-semibold text-purple-400 hover:text-purple-300">
              + Add Company
            </Link>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {companies.map((c) => (
              <div
                key={c.id}
                className="flex flex-col justify-between rounded-2xl border border-white/10 bg-panel p-4 transition hover:border-purple-500/40"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-semibold text-white">{c.name}</h3>
                    <Badge tone="blue">{c.industry || "General"}</Badge>
                  </div>
                  <p className="mt-1 truncate text-xs text-blue-400">{c.website}</p>
                  <p className="mt-2 line-clamp-2 text-xs text-slate-400">
                    {c.business_context || "Public research & continuous intelligence monitoring."}
                  </p>
                </div>
                <div className="mt-4 flex items-center gap-2">
                  <Link
                    to="/signal-stack"
                    onClick={() => selectCompany(c.id)}
                    className="gradient-brand flex-1 rounded-lg py-1.5 text-center text-xs font-semibold text-white"
                  >
                    Open Dashboard
                  </Link>
                  <Link
                    to="/briefs"
                    onClick={() => selectCompany(c.id)}
                    className="rounded-lg border border-white/15 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/5"
                  >
                    Brief
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 4 Signal Stack Pillars */}
      <section>
        <h2 className="mb-4 text-lg font-bold text-white">Four-Pillar Signal Stack Architecture</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {PILLARS.map((p) => (
            <div key={p.title} className="glass-card rounded-2xl p-5">
              <Badge tone={p.tone}>{p.title}</Badge>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">{p.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Epistemic Guardrails */}
      <section className="grid gap-4 md:grid-cols-3">
        <div className="glass-card rounded-2xl p-5">
          <ShieldCheck className="h-6 w-6 text-emerald-400" />
          <h3 className="mt-3 text-sm font-semibold text-white">Evidence-First Epistemics</h3>
          <p className="mt-1 text-xs text-slate-400">
            Strictly separates Verified Facts, AI Interpretations, and Unverified Assumptions—never inventing crawl records.
          </p>
        </div>
        <div className="glass-card rounded-2xl p-5">
          <Swords className="h-6 w-6 text-purple-400" />
          <h3 className="mt-3 text-sm font-semibold text-white">Explainable 7-Score Ranking</h3>
          <p className="mt-1 text-xs text-slate-400">
            Tracks Source Reliability, Evidence Strength, Strategic Relevance, Impact, Urgency, Recency & Novelty separately.
          </p>
        </div>
        <div className="glass-card rounded-2xl p-5">
          <CheckCircle2 className="h-6 w-6 text-blue-400" />
          <h3 className="mt-3 text-sm font-semibold text-white">Polite & Compliant Crawling</h3>
          <p className="mt-1 text-xs text-slate-400">
            Respects robots.txt, per-domain rate limits, SSRF IP blocking, and SHA-256 content deduplication.
          </p>
        </div>
      </section>
    </div>
  );
}
