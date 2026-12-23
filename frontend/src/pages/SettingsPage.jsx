import React, { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, Save, Settings as SettingsIcon, Sliders, Zap } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { ErrorBanner } from "../components/ErrorBanner";
import { Badge } from "../components/Badge";

export function SettingsPage() {
  const { systemStatus, refreshCompanies } = useActiveCompany();
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState(systemStatus?.gemini_model || "gemini-2.0-flash");
  const [weights, setWeights] = useState(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.getWeights().then(setWeights).catch(() => {});
  }, []);

  const handleSaveGemini = async (e) => {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    try {
      const res = await api.updateGeminiSettings({
        gemini_api_key: geminiKey,
        gemini_model: geminiModel,
      });
      await refreshCompanies();
      setGeminiKey("");
      setStatusMsg(`AI provider updated: ${res.ai_mode}`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleTestGemini = async () => {
    setError("");
    setStatusMsg("");
    try {
      const res = await api.testGeminiSettings();
      setStatusMsg(`${res.mode} — ${res.message}`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSaveWeights = async (e) => {
    e.preventDefault();
    if (!weights) return;
    setError("");
    try {
      const updated = await api.updateWeights(weights);
      setWeights(updated);
      setStatusMsg("7-dimension signal ranking weights updated.");
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Settings"
        subtitle="Configure Gemini API key (optional free tier), transparent fallback mode, and 7-dimension ranking weights."
        badge={<Badge tone="purple">{systemStatus?.ai_mode || "Rule-Based Fallback"}</Badge>}
      />

      <ErrorBanner error={error} />

      {statusMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>{statusMsg}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Gemini Configuration */}
        <form onSubmit={handleSaveGemini} className="glass-card space-y-4 rounded-2xl p-6">
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-purple-400" />
            <h2 className="text-base font-bold text-white">AI Provider Configuration</h2>
          </div>
          <p className="text-xs text-slate-400">
            Leave API key blank to operate in zero-cost deterministic Rule-Based Fallback mode. Keys are never persisted to Git or returned by API responses.
          </p>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-300">Gemini API Key (Optional)</label>
            <input
              type="password"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder={systemStatus?.gemini_configured ? "Configured (enter new key to replace)" : "Enter GEMINI_API_KEY or leave blank"}
              className="w-full rounded-xl border border-white/15 bg-charcoal px-3.5 py-2.5 text-sm text-white"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-300">Gemini Model</label>
            <input
              type="text"
              value={geminiModel}
              onChange={(e) => setGeminiModel(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-charcoal px-3.5 py-2.5 text-sm text-white"
            />
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button type="submit" className="gradient-brand inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white">
              <Save className="h-3.5 w-3.5" /> Apply AI Config
            </button>
            <button
              type="button"
              onClick={handleTestGemini}
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-semibold text-white hover:bg-white/10"
            >
              <Zap className="h-3.5 w-3.5 text-blue-400" /> Test AI Connection
            </button>
          </div>
        </form>

        {/* Ranking Weights */}
        <form onSubmit={handleSaveWeights} className="glass-card space-y-4 rounded-2xl p-6">
          <div className="flex items-center gap-2">
            <Sliders className="h-5 w-5 text-blue-400" />
            <h2 className="text-base font-bold text-white">7-Dimension Ranking Weights</h2>
          </div>
          <p className="text-xs text-slate-400">
            Adjust how strongly each scoring dimension contributes to the overall 0–100 priority rank.
          </p>

          {weights && (
            <div className="grid grid-cols-2 gap-3 text-xs">
              {Object.entries(weights).map(([k, v]) => (
                <div key={k}>
                  <label className="mb-1 block capitalize text-slate-300">{k.replace("_", " ")}</label>
                  <input
                    type="number"
                    step="0.02"
                    min="0"
                    max="1"
                    value={v}
                    onChange={(e) => setWeights({ ...weights, [k]: parseFloat(e.target.value) || 0 })}
                    className="w-full rounded-xl border border-white/15 bg-charcoal px-3 py-2 text-white"
                  />
                </div>
              ))}
            </div>
          )}

          <button type="submit" className="inline-flex items-center gap-2 rounded-xl border border-blue-500/40 bg-blue-500/15 px-4 py-2 text-xs font-semibold text-blue-200 hover:bg-blue-500/25">
            <SettingsIcon className="h-3.5 w-3.5" /> Save Ranking Weights
          </button>
        </form>
      </div>
    </div>
  );
}
