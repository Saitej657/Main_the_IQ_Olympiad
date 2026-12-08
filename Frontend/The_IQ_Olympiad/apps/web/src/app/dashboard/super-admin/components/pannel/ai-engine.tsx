"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Bot,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  History,
  Layers,
  Loader2,
  Radio,
  RefreshCw,
  Send,
  Sparkles,
} from "lucide-react";

import {
  distributeQuestionPaper,
  generateQuestionPaper,
  getAiHealth,
  getCurrentGeneratedPaper,
  getQuestionPapersHistory,
  type AiHealthResponse,
  type StoredPaper,
} from "@/lib/api/services/ai.service";
import { loginWithPassword } from "@/lib/api/services/auth.service";
import { getAccessToken, setAccessToken } from "@/lib/auth/token-storage";
import { ApiError } from "@/lib/api/types";

const SUPER_ADMIN_SCOPE = "super-admin" as const;

const SECTION_LABELS: Record<string, string> = {
  THINK: "Think",
  ANALYSE: "Analyse",
  SOLVE: "Solve",
  DECIDE: "Decide",
  CREATE: "Create",
};

function sectionSummary(paper: StoredPaper): string {
  const entries = Object.entries(paper.sectionCounts ?? {});
  if (entries.length === 0) {
    return "5 sections";
  }
  return entries
    .map(([key, count]) => `${SECTION_LABELS[key] ?? key} ${count}`)
    .join(" · ");
}

function formatDateTime(isoString?: string | null): {
  date: string;
  time: string;
  relative: string;
  raw: string;
} | null {
  if (!isoString) return null;
  const d = new Date(isoString);
  if (isNaN(d.getTime())) return null;

  const date = d.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
  const time = d.toLocaleTimeString("en-US", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true,
  });

  const diffMs = Date.now() - d.getTime();
  const diffSec = Math.max(0, Math.floor(diffMs / 1000));
  const diffMin = Math.floor(diffSec / 60);
  const diffHour = Math.floor(diffMin / 60);
  const diffDays = Math.floor(diffHour / 24);

  let relative = "just now";
  if (diffDays > 0) relative = `${diffDays}d ago`;
  else if (diffHour > 0) relative = `${diffHour}h ago`;
  else if (diffMin > 0) relative = `${diffMin}m ago`;

  return { date, time, relative, raw: isoString };
}

export default function AiEnginePanel() {
  const [health, setHealth] = useState<AiHealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [loadingHealth, setLoadingHealth] = useState(false);

  const [email, setEmail] = useState("admin@iqolympiad.local");
  const [password, setPassword] = useState("Admin123!");
  const [hasToken, setHasToken] = useState(false);
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [deterministic, setDeterministic] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [distributing, setDistributing] = useState(false);
  const [distributingPaperId, setDistributingPaperId] = useState<string | null>(null);
  const [storedPaper, setStoredPaper] = useState<StoredPaper | null>(null);
  const [livePaper, setLivePaper] = useState<StoredPaper | null>(null);
  const [recentPapers, setRecentPapers] = useState<StoredPaper[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setHasToken(Boolean(getAccessToken(SUPER_ADMIN_SCOPE)));
  }, []);

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 5000);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const refreshHealth = useCallback(async () => {
    setLoadingHealth(true);
    setHealthError(null);
    try {
      const data = await getAiHealth();
      setHealth(data);
    } catch (error) {
      setHealth(null);
      setHealthError(
        error instanceof ApiError
          ? error.message
          : "Could not reach Nest / AI health endpoint"
      );
    } finally {
      setLoadingHealth(false);
    }
  }, []);

  const refreshPapers = useCallback(async () => {
    const token = getAccessToken(SUPER_ADMIN_SCOPE);
    if (!token) return;
    setLoadingHistory(true);
    try {
      const data = await getCurrentGeneratedPaper(token);
      setStoredPaper(data.latest);
      setLivePaper(data.distributed);
      if (data.recent && data.recent.length > 0) {
        setRecentPapers(data.recent);
      } else {
        const history = await getQuestionPapersHistory(token, 5);
        setRecentPapers(history);
      }
    } catch {
      // Best-effort
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

  useEffect(() => {
    if (hasToken) {
      void refreshPapers();
    }
  }, [hasToken, refreshPapers]);

  const onLogin = async () => {
    setLoggingIn(true);
    setLoginError(null);
    try {
      const data = await loginWithPassword({ email, password });
      setAccessToken(data.accessToken, SUPER_ADMIN_SCOPE);
      setHasToken(true);
      await refreshPapers();
    } catch (error) {
      setLoginError(
        error instanceof ApiError
          ? error.message
          : "Login failed — seed SUPER_ADMIN first"
      );
    } finally {
      setLoggingIn(false);
    }
  };

  const onGenerate = async () => {
    const token = getAccessToken(SUPER_ADMIN_SCOPE);
    if (!token) {
      setActionError("Log in as SUPER_ADMIN first.");
      return;
    }

    setGenerating(true);
    setActionError(null);
    setNotice("Starting paper generation…");
    try {
      const data = await generateQuestionPaper(
        token,
        { deterministic },
        undefined,
        (job) => {
          if (job.status === "queued" || job.status === "running") {
            setNotice(
              job.message ||
              "Generating question paper… keep this page open. Short status checks run automatically."
            );
          }
        }
      );
      setStoredPaper(data);
      setNotice("Paper generated successfully");
      await refreshHealth();
      await refreshPapers();
    } catch (error) {
      setNotice(null);
      setActionError(
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "Question paper generation failed"
      );
    } finally {
      setGenerating(false);
    }
  };

  const onDistribute = async (targetPaperId?: string) => {
    const token = getAccessToken(SUPER_ADMIN_SCOPE);
    if (!token) {
      setActionError("Log in as SUPER_ADMIN first.");
      return;
    }
    const paperIdToDistribute = targetPaperId || storedPaper?.aiPaperId;
    if (!paperIdToDistribute) {
      setActionError("Generate or select a question paper before distributing it.");
      return;
    }

    setDistributing(true);
    setDistributingPaperId(paperIdToDistribute);
    setActionError(null);
    setNotice(null);
    try {
      const data = await distributeQuestionPaper(token, paperIdToDistribute);
      setStoredPaper(data);
      setLivePaper(data);
      setNotice(`Question paper ${data.aiPaperId.slice(0, 8)}… distributed to the student exam`);
      await refreshPapers();
    } catch (error) {
      setActionError(
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "Could not distribute the question paper"
      );
    } finally {
      setDistributing(false);
      setDistributingPaperId(null);
    }
  };

  const copyId = (id: string) => {
    if (navigator?.clipboard?.writeText) {
      void navigator.clipboard.writeText(id);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    }
  };

  const busy = generating || distributing;

  return (
    <div className="space-y-6 max-w-4xl">
      {notice && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-slate-900 px-4 py-3 text-sm font-bold text-white shadow-2xl animate-in fade-in slide-in-from-bottom-3 duration-200">
          <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-slate-900 flex items-center gap-2.5">
            <Bot className="w-7 h-7 text-[#3B1EAE]" />
            AI Engine
          </h2>
          <p className="text-slate-600 mt-1 text-sm font-medium">
            Generate 50-question cognitive papers across 5 domains, audit recent paper generation and distribution history, and release papers to the student exam.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            void refreshHealth();
            void refreshPapers();
          }}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50 transition shadow-sm"
        >
          {loadingHealth || loadingHistory ? (
            <Loader2 className="w-4 h-4 animate-spin text-[#3B1EAE]" />
          ) : (
            <RefreshCw className="w-4 h-4 text-slate-500" />
          )}
          Refresh
        </button>
      </div>

      {/* Generation Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 shadow-sm">
        <div>
          <h3 className="font-extrabold text-slate-900 flex items-center gap-2 text-base">
            <Sparkles className="w-4 h-4 text-[#3B1EAE]" />
            Generate Question Paper
          </h3>
          <p className="text-sm text-slate-600 mt-1">
            Think, Analyse, Solve, Decide, and Create — 50 questions in total.
            Generation stores the paper in the database. Distribute then releases those questions to the live student exam.
          </p>
        </div>

        <label className="flex items-center gap-2 text-sm font-bold text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={deterministic}
            onChange={(e) => setDeterministic(e.target.checked)}
            className="rounded text-[#3B1EAE] focus:ring-[#3B1EAE] cursor-pointer"
          />
          Use offline question bank
        </label>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            disabled={busy}
            onClick={() => void onGenerate()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#3B1EAE] px-4 py-2.5 text-sm font-black text-white hover:bg-[#2f1790] disabled:opacity-60 transition shadow-sm"
          >
            {generating ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Bot className="w-4 h-4" />
            )}
            {generating ? "Generating paper…" : "Generate question paper"}
          </button>
          <button
            type="button"
            disabled={busy || !storedPaper}
            onClick={() => void onDistribute()}
            className="inline-flex items-center gap-2 rounded-xl border border-[#3B1EAE] bg-white px-4 py-2.5 text-sm font-black text-[#3B1EAE] hover:bg-violet-50 disabled:opacity-60 transition"
          >
            {distributing && !distributingPaperId ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            {distributing && !distributingPaperId ? "Distributing…" : "Distribute latest"}
          </button>
        </div>

        {actionError && (
          <div className="flex items-center gap-2 rounded-xl bg-red-50 border border-red-200 p-3 text-sm font-semibold text-red-700">
            <AlertCircle className="w-4 h-4 shrink-0 text-red-500" />
            <span>{actionError}</span>
          </div>
        )}

        {storedPaper && (
          <div className="rounded-xl bg-slate-50/80 border border-slate-200/80 p-4 text-sm space-y-2">
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <p className="font-black text-slate-900 text-base">{storedPaper.title}</p>
                <p className="text-slate-600 text-xs mt-0.5 font-medium">
                  {storedPaper.totalQuestions} questions · {storedPaper.sectionCount || 5} sections · {storedPaper.totalMarks} marks
                </p>
              </div>
              <span
                className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-black uppercase tracking-wider ${storedPaper.status === "distributed"
                  ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
                  : "bg-amber-100 text-amber-800 border border-amber-300"
                  }`}
              >
                {storedPaper.status === "distributed" ? "Distributed" : "Staged (Generated)"}
              </span>
            </div>
            <p className="text-slate-600 text-xs">{sectionSummary(storedPaper)}</p>
            <div className="flex items-center gap-2 pt-1 font-mono text-xs text-slate-500">
              <span className="font-semibold text-slate-400">ID:</span>
              <span className="bg-white px-2 py-0.5 rounded border border-slate-200 select-all">{storedPaper.aiPaperId}</span>
            </div>
          </div>
        )}

        {livePaper && (
          <div className="flex items-center gap-2 rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm font-bold text-emerald-900">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-600"></span>
            </span>
            <span>Student exam is currently active with paper:</span>
            <code className="text-xs bg-white px-2 py-0.5 rounded border border-emerald-300 font-mono text-emerald-950">
              {livePaper.aiPaperId}
            </code>
            <span className="text-xs font-normal text-emerald-700">({livePaper.totalQuestions} questions)</span>
          </div>
        )}
      </section>

      {/* DEDICATED HISTORY CONTAINER / CARD */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 space-y-5 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2 border-b border-slate-100">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-violet-100 text-[#3B1EAE]">
                <History className="w-5 h-5" />
              </div>
              <h3 className="font-extrabold text-slate-900 text-lg">
                Recent Question Papers History
              </h3>
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-black bg-violet-100 text-[#3B1EAE]">
                Last 5 Papers
              </span>
            </div>
            <p className="text-sm text-slate-500 mt-1">
              Accurate audit trail comparing the exact timestamp when each paper was generated against when it was distributed/released to the student exam UI.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void refreshPapers()}
            disabled={loadingHistory}
            className="self-start sm:self-center inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold text-slate-600 hover:text-slate-900 bg-slate-50 hover:bg-slate-100 rounded-lg border border-slate-200 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loadingHistory ? "animate-spin text-[#3B1EAE]" : ""}`} />
            Update History
          </button>
        </div>

        {/* Papers List */}
        {recentPapers.length === 0 ? (
          <div className="text-center py-8 px-4 rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
            <History className="w-8 h-8 text-slate-400 mx-auto mb-2" />
            <p className="text-sm font-bold text-slate-700">No question papers found</p>
            <p className="text-xs text-slate-500 mt-1">
              {hasToken ? "Generate a question paper above to see its generation and release history." : "Please sign in below as SUPER_ADMIN to load history."}
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {recentPapers.map((paper, idx) => {
              const genTime = formatDateTime(paper.generatedAt || paper.createdAt);
              const distTime = formatDateTime(paper.distributedAt);
              const isCurrentlyLive =
                livePaper?.aiPaperId === paper.aiPaperId ||
                (paper.status === "distributed" && (!livePaper || livePaper.aiPaperId === paper.aiPaperId));
              const isThisDistributing = distributing && distributingPaperId === paper.aiPaperId;

              return (
                <div
                  key={paper.aiPaperId}
                  className={`group relative rounded-xl border transition duration-150 p-4 sm:p-5 ${isCurrentlyLive
                    ? "border-emerald-300 bg-emerald-50/20 shadow-sm ring-1 ring-emerald-200/80"
                    : "border-slate-200 bg-white hover:border-slate-300 hover:shadow-sm"
                    }`}
                >
                  {/* Top Bar: Paper Info & Status Badge */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-100">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="flex items-center justify-center w-6 h-6 rounded-md bg-slate-100 text-slate-700 text-xs font-black">
                        #{idx + 1}
                      </span>
                      <h4 className="font-extrabold text-slate-900 text-sm sm:text-base">
                        {paper.title}
                      </h4>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => copyId(paper.aiPaperId)}
                          className="inline-flex items-center gap-1 font-mono text-xs bg-slate-100 hover:bg-slate-200 text-slate-700 px-2 py-0.5 rounded border border-slate-200 transition"
                          title="Click to copy full Paper ID"
                        >
                          <span>{paper.aiPaperId.slice(0, 10)}…</span>
                          {copiedId === paper.aiPaperId ? (
                            <Check className="w-3 h-3 text-emerald-600" />
                          ) : (
                            <Copy className="w-3 h-3 text-slate-400" />
                          )}
                        </button>
                        {copiedId === paper.aiPaperId && (
                          <span className="text-[11px] font-bold text-emerald-600">Copied!</span>
                        )}
                      </div>
                    </div>

                    {/* Status Badge */}
                    <div className="flex items-center gap-2">
                      {isCurrentlyLive ? (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-black bg-emerald-100 text-emerald-800 border border-emerald-300">
                          <span className="relative flex h-2 w-2">
                            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-600"></span>
                          </span>
                          Live on Student Exam
                        </span>
                      ) : paper.distributedAt ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-blue-50 text-blue-800 border border-blue-200">
                          <CheckCircle2 className="w-3.5 h-3.5 text-blue-600" />
                          Previously Distributed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-200">
                          <Clock className="w-3.5 h-3.5 text-amber-600" />
                          Staged (Not Distributed)
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Dual Accurate Timestamps Grid */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5 my-3.5">
                    {/* Timestamp 1: Generated At */}
                    <div className="rounded-xl border border-violet-100 bg-violet-50/50 p-3.5 flex items-start gap-3">
                      <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-violet-100 text-[#3B1EAE] shrink-0 mt-0.5">
                        <Calendar className="w-4 h-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold uppercase tracking-wider text-violet-800">
                            AI Generated Timestamp
                          </span>
                          {genTime && (
                            <span className="text-[11px] font-semibold text-violet-600">
                              {genTime.relative}
                            </span>
                          )}
                        </div>
                        {genTime ? (
                          <div className="mt-1">
                            <p className="text-sm font-extrabold text-slate-900">
                              {genTime.date}
                            </p>
                            <p className="text-xs font-mono font-medium text-slate-600">
                              {genTime.time} <span className="text-slate-400">(Local)</span>
                            </p>
                          </div>
                        ) : (
                          <p className="text-xs text-slate-500 italic mt-1">Timestamp not recorded</p>
                        )}
                      </div>
                    </div>

                    {/* Timestamp 2: Distributed At */}
                    <div
                      className={`rounded-xl border p-3.5 flex items-start gap-3 ${distTime
                        ? "border-emerald-100 bg-emerald-50/50"
                        : "border-dashed border-slate-200 bg-slate-50/60"
                        }`}
                    >
                      <div
                        className={`flex items-center justify-center w-8 h-8 rounded-lg shrink-0 mt-0.5 ${distTime
                          ? "bg-emerald-100 text-emerald-700"
                          : "bg-slate-200 text-slate-500"
                          }`}
                      >
                        <Send className="w-4 h-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`text-xs font-bold uppercase tracking-wider ${distTime ? "text-emerald-800" : "text-slate-600"
                              }`}
                          >
                            Distributed to Student UI
                          </span>
                          {distTime && (
                            <span className="text-[11px] font-semibold text-emerald-700">
                              {distTime.relative}
                            </span>
                          )}
                        </div>
                        {distTime ? (
                          <div className="mt-1">
                            <p className="text-sm font-extrabold text-slate-900">
                              {distTime.date}
                            </p>
                            <p className="text-xs font-mono font-medium text-slate-600">
                              {distTime.time} <span className="text-slate-400">(Local)</span>
                            </p>
                          </div>
                        ) : (
                          <div className="mt-1">
                            <p className="text-xs font-bold text-slate-600">
                              Not yet released
                            </p>
                            <p className="text-[11px] text-slate-500">
                              Paper is stored in DB, waiting for admin distribution.
                            </p>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Bottom Row: Metadata & Actions */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2 text-xs text-slate-600">
                    <div className="flex items-center gap-2 flex-wrap font-medium">
                      <span className="bg-slate-100 text-slate-800 px-2.5 py-1 rounded-md font-bold">
                        {paper.totalQuestions} Questions
                      </span>
                      <span className="bg-slate-100 text-slate-800 px-2.5 py-1 rounded-md font-bold">
                        {paper.totalMarks} Marks
                      </span>
                      <span className="bg-slate-100 text-slate-800 px-2.5 py-1 rounded-md font-bold">
                        {paper.durationMinutes || 90} Min
                      </span>
                      <span className="bg-emerald-50 text-emerald-800 border border-emerald-200 px-2 py-0.5 rounded font-bold">
                        {paper.validationStatus || "PASSED"}
                      </span>
                      <span className="text-slate-500 hidden md:inline">
                        • {sectionSummary(paper)}
                      </span>
                    </div>

                    {/* Quick Distribute Button */}
                    <div>
                      {isCurrentlyLive ? (
                        <span className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold text-emerald-800 bg-emerald-100/80 rounded-xl border border-emerald-300">
                          <Check className="w-3.5 h-3.5" />
                          Currently Active
                        </span>
                      ) : (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void onDistribute(paper.aiPaperId)}
                          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-extrabold text-[#3B1EAE] bg-violet-50 hover:bg-violet-100 border border-violet-200 rounded-xl transition disabled:opacity-50"
                        >
                          {isThisDistributing ? (
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          ) : (
                            <Send className="w-3.5 h-3.5" />
                          )}
                          {isThisDistributing ? "Distributing…" : "Distribute to Exam"}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Connection Status Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 shadow-sm">
        <h3 className="font-extrabold text-slate-900 text-base">Connection status</h3>
        {healthError && (
          <p className="text-sm font-semibold text-red-600">{healthError}</p>
        )}
        {health && (
          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-slate-500 font-bold">Nest</dt>
              <dd className="font-black text-emerald-700">{health.nest.status}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-slate-500 font-bold">AI engine</dt>
              <dd className="font-black text-emerald-700">{health.ai.status}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 sm:col-span-2">
              <dt className="text-slate-500 font-bold">AI URL</dt>
              <dd className="font-mono text-xs break-all">
                {health.wiring.aiEngineUrl}
              </dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-slate-500 font-bold">AI Mongo</dt>
              <dd className="text-xs font-semibold">{health.ai.mongodb}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <dt className="text-slate-500 font-bold">Papers / questions</dt>
              <dd className="font-bold">
                {health.ai.papers_on_disk} papers · {health.ai.questions_in_db}{" "}
                Qs
              </dd>
            </div>
          </dl>
        )}
      </section>

      {/* Super Admin Login Section */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 shadow-sm">
        <h3 className="font-extrabold text-slate-900 text-base">SUPER_ADMIN login</h3>
        <p className="text-sm text-slate-600">
          Use this if the session token is missing. Default: admin@iqolympiad.local / Admin123!
        </p>
        <div className="flex flex-wrap gap-3 items-end">
          <label className="flex flex-col gap-1 text-sm font-bold text-slate-700">
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 w-64 font-semibold"
            />
          </label>
          <label className="flex flex-col gap-1 text-sm font-bold text-slate-700">
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="rounded-xl border border-slate-200 px-3 py-2 w-48 font-semibold"
            />
          </label>
          <button
            type="button"
            disabled={loggingIn}
            onClick={() => void onLogin()}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-black text-slate-800 hover:bg-slate-50 disabled:opacity-60 transition shadow-sm"
          >
            {loggingIn ? "Signing in…" : hasToken ? "Re-login" : "Sign in"}
          </button>
        </div>
        {hasToken && (
          <p className="text-sm font-bold text-emerald-700 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            Access token ready
          </p>
        )}
        {loginError && (
          <p className="text-sm font-semibold text-red-600">{loginError}</p>
        )}
      </section>
    </div>
  );
}
