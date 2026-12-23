import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Edit3, Loader2, MessageSquare, Send, SkipForward, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { useActiveCompany } from "../hooks/useActiveCompany";
import { PageHeader } from "../components/PageHeader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { EmptyState } from "../components/EmptyState";
import { Badge } from "../components/Badge";

export function FounderInterviewPage() {
  const { activeCompany } = useActiveCompany();
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [draftAnswer, setDraftAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const load = useCallback(async (keepIndex = false) => {
    if (!activeCompany) return;
    setLoading(true);
    setError("");
    try {
      const qs = await api.getInterview(activeCompany.id);
      setQuestions(qs);
      if (!keepIndex && qs.length > 0) {
        const firstUnanswered = qs.findIndex((q) => !q.answered);
        const target = firstUnanswered === -1 ? 0 : firstUnanswered;
        setCurrentIndex(target);
        setDraftAnswer(qs[target]?.answer_text || "");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [activeCompany]);

  useEffect(() => {
    load(false);
  }, [load]);

  const selectQuestion = (idx) => {
    setCurrentIndex(idx);
    setDraftAnswer(questions[idx]?.answer_text || "");
    setFeedback("");
  };

  const handleSubmit = async (skip = false) => {
    const q = questions[currentIndex];
    if (!q || !activeCompany) return;
    if (!skip && !draftAnswer.trim()) {
      setError("Please enter an answer or click 'Skip Confidential Question'.");
      return;
    }
    setSaving(true);
    setError("");
    setFeedback("");
    try {
      const res = await api.submitInterviewAnswer(activeCompany.id, {
        question_id: q.id,
        answer_text: skip ? "" : draftAnswer,
        is_skipped: skip,
      });
      const updated = await api.getInterview(activeCompany.id);
      setQuestions(updated);
      const nextIdx = Math.min(currentIndex + 1, updated.length - 1);
      setCurrentIndex(nextIdx);
      setDraftAnswer(updated[nextIdx]?.answer_text || "");
      setFeedback(
        res.followup_created
          ? `Answer saved & profile updated! Adaptive follow-up added: "${res.followup_created}"`
          : skip
          ? "Question skipped safely. Company profile remains intact."
          : "Answer saved and Company Intelligence Profile updated."
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (!activeCompany) {
    return (
      <EmptyState
        icon={MessageSquare}
        title="No Company Selected"
        description="Select or create a company to begin its customized 10-question AI Founder Interview."
      />
    );
  }

  const answeredCount = questions.filter((q) => q.answered).length;
  const currentQ = questions[currentIndex];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`AI Founder Interview — ${activeCompany.name}`}
        subtitle="10 adaptive, company-specific strategic questions asked one at a time. Answers update your profile and Signal Stack."
        badge={
          <Badge tone="purple">
            {answeredCount}/{questions.length} Completed
          </Badge>
        }
        actions={
          <Link
            to="/profile"
            className="rounded-xl border border-white/15 bg-panel px-4 py-2 text-xs font-semibold text-slate-200 hover:bg-white/10"
          >
            View Updated Profile
          </Link>
        }
      />

      <ErrorBanner error={error} onRetry={() => load(true)} />

      {feedback && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          <Sparkles className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>{feedback}</span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading customized interview..." />
      ) : questions.length === 0 ? (
        <EmptyState icon={MessageSquare} title="No Questions Generated" description="Run Company Research first." />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Active Question Card */}
          <div className="glass-card rounded-2xl p-6 lg:col-span-2">
            {/* Progress Bar */}
            <div className="mb-5">
              <div className="mb-1.5 flex items-center justify-between text-xs text-slate-400">
                <span>
                  Question {currentIndex + 1} of {questions.length}
                </span>
                <span>{Math.round((answeredCount / questions.length) * 100)}% Complete</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
                <div
                  className="gradient-brand h-full transition-all duration-300"
                  style={{ width: `${(answeredCount / questions.length) * 100}%` }}
                />
              </div>
            </div>

            {currentQ && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={currentQ.is_followup ? "amber" : "blue"}>{currentQ.topic}</Badge>
                  {currentQ.is_followup && <Badge tone="purple">Adaptive Follow-Up</Badge>}
                  {currentQ.answered && (
                    <Badge tone={currentQ.is_skipped ? "slate" : "emerald"}>
                      {currentQ.is_skipped ? "Skipped" : "Answered (Editable)"}
                    </Badge>
                  )}
                </div>

                <h2 className="text-xl font-bold leading-snug text-white">{currentQ.question_text}</h2>
                <p className="text-xs text-slate-400">
                  <span className="font-semibold text-purple-300">Why we ask this:</span> {currentQ.rationale}
                </p>

                <textarea
                  rows={5}
                  value={draftAnswer}
                  onChange={(e) => setDraftAnswer(e.target.value)}
                  placeholder="Enter your strategic answer here (or edit your previous answer)..."
                  className="w-full rounded-xl border border-white/15 bg-charcoal p-4 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none"
                />

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    onClick={() => handleSubmit(true)}
                    disabled={saving}
                    className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2.5 text-xs font-semibold text-slate-300 hover:bg-white/10"
                  >
                    <SkipForward className="h-4 w-4" />
                    Skip Confidential Question
                  </button>

                  <button
                    type="button"
                    onClick={() => handleSubmit(false)}
                    disabled={saving}
                    className="gradient-brand inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-purple-500/20 disabled:opacity-60"
                  >
                    {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                    {currentQ.answered ? "Update Answer & Profile" : "Save Answer & Continue"}
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Question Navigator & Edit List */}
          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-white">Interview Roadmap (Click to Edit)</h3>
            <div className="max-h-[480px] space-y-2 overflow-y-auto pr-1">
              {questions.map((q, idx) => (
                <button
                  key={q.id}
                  onClick={() => selectQuestion(idx)}
                  className={`flex w-full items-start justify-between gap-2 rounded-xl border p-3 text-left transition ${
                    idx === currentIndex
                      ? "border-purple-500/60 bg-purple-500/15"
                      : "border-white/10 bg-panel hover:border-white/25"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-white">
                      <span>#{q.question_order}</span>
                      <span className="truncate">{q.topic}</span>
                    </div>
                    <p className="mt-1 line-clamp-1 text-[11px] text-slate-400">
                      {q.is_skipped ? "Skipped (confidential)" : q.answer_text || "Not answered yet"}
                    </p>
                  </div>
                  {q.answered ? (
                    q.is_skipped ? (
                      <SkipForward className="h-4 w-4 shrink-0 text-slate-400" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                    )
                  ) : (
                    <Edit3 className="h-4 w-4 shrink-0 text-slate-500" />
                  )}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
