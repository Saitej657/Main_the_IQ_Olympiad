"use client";

import React, { useState, useEffect, useRef, useCallback } from "react";
import {
  ApiError,
  saveLiveExamAnswers,
  submitDemoExamAnswers,
  type DemoExamQuestionReview,
  type DemoExamResult,
} from "@/lib/api";
import { getAccessToken } from "@/lib/auth/token-storage";
import {
  mapDemoExamResultToStored,
  saveCompletedExamResult,
} from "@/app/dashboard/student/lib/examResultsStorage";
import {
  advanceDemoPaperSet,
  getExamPartLabel,
  getExamPartLabelFromDomain,
  resolveExamDiagramUrl,
  type ExamDetails,
} from "../_data/examQuestions";
// CAMERA-OFF BRANCH: in-exam camera/audio proctoring disabled.
// Uncomment these imports when restoring InExamProctorWidget below.
// import { InExamProctorWidget } from "../cam-monitoring";
import type { TerminationEvent } from "../cam-monitoring/types";
import { ExamQuestionText } from "./ExamQuestionText";
import { ExamMathText } from "./ExamMathText";

interface ExamLiveWorkspaceProps {
  exam: ExamDetails;
  cameraStream: MediaStream | null;
  onFinishExam: () => void;
}

export function ExamLiveWorkspace({
  exam,
  cameraStream,
  onFinishExam,
}: ExamLiveWorkspaceProps) {
  const TOTAL_QUESTIONS = exam.questions.length; // 50
  const SECONDS_PER_QUESTION = 60; // 1 minute per question
  const OVERALL_TOTAL_SECONDS = TOTAL_QUESTIONS * SECONDS_PER_QUESTION; // 50 * 60 = 3000s
  const progressStorageKey = `iqo_exam_progress:${exam.id}:${exam.attemptSnapshotId ?? exam.paperSet}`;

  const restoredProgress = useRef<{
    selectedAnswers: Record<string, string>;
    currentQIndex: number;
    examStartedAt: number;
    questionStartedAt: number;
  } | null>(null);

  if (restoredProgress.current === null && typeof window !== "undefined") {
    const navEntry = window.performance?.getEntriesByType?.("navigation")?.[0] as
      | PerformanceNavigationTiming
      | undefined;
    const isPageReload = navEntry?.type === "reload";

    if (isPageReload) {
      try {
        const raw = window.localStorage.getItem(progressStorageKey);
        if (raw) {
          const parsed = JSON.parse(raw) as Partial<{
            selectedAnswers: Record<string, string>;
            currentQIndex: number;
            examStartedAt: number;
            questionStartedAt: number;
          }>;
          const now = Date.now();
          const examStartedAt =
            typeof parsed.examStartedAt === "number" && parsed.examStartedAt > 0
              ? parsed.examStartedAt
              : now;
          const currentQIndex =
            typeof parsed.currentQIndex === "number" &&
            parsed.currentQIndex >= 0 &&
            parsed.currentQIndex < TOTAL_QUESTIONS
              ? parsed.currentQIndex
              : 0;
          const questionStartedAt =
            typeof parsed.questionStartedAt === "number" &&
            parsed.questionStartedAt > 0
              ? parsed.questionStartedAt
              : now;
          restoredProgress.current = {
            selectedAnswers:
              parsed.selectedAnswers && typeof parsed.selectedAnswers === "object"
                ? parsed.selectedAnswers
                : {},
            currentQIndex,
            examStartedAt,
            questionStartedAt,
          };
        }
      } catch {
        // ignore corrupted storage
      }
    } else {
      // Fresh entry (e.g., returned via Back button and clicked Start Exam again):
      // always start cleanly from Part A, Question 1.
      try {
        window.localStorage.removeItem(progressStorageKey);
      } catch {
        // ignore
      }
    }

    if (restoredProgress.current === null) {
      const now = Date.now();
      restoredProgress.current = {
        selectedAnswers: {},
        currentQIndex: 0,
        examStartedAt: now,
        questionStartedAt: now,
      };
    }
  }

  const initialProgress = restoredProgress.current ?? {
    selectedAnswers: {},
    currentQIndex: 0,
    examStartedAt: Date.now(),
    questionStartedAt: Date.now(),
  };

  // Hydrate server-side saved answers (cross-device / cross-browser recovery).
  const serverSavedMap: Record<string, string> = {};
  if (exam.savedAnswers) {
    for (const [qId, opts] of Object.entries(exam.savedAnswers)) {
      if (Array.isArray(opts) && opts[0]) {
        serverSavedMap[qId] = opts[0];
      }
    }
  }
  const mergedInitialAnswers: Record<string, string> = {
    ...serverSavedMap,
    ...initialProgress.selectedAnswers,
  };

  // Compute clock-skew-safe overall remaining seconds from server expiresAt when available.
  const serverRemainingSeconds = (() => {
    if (!exam.expiresAt) return null;
    const expiresMs = Date.parse(exam.expiresAt);
    const serverNowMs = exam.serverNow ? Date.parse(exam.serverNow) : Date.now();
    if (!Number.isFinite(expiresMs) || !Number.isFinite(serverNowMs)) return null;
    return Math.max(0, Math.floor((expiresMs - serverNowMs) / 1000));
  })();

  const effectiveOverallTotalSeconds =
    serverRemainingSeconds !== null ? serverRemainingSeconds : OVERALL_TOTAL_SECONDS;

  const [currentQIndex, setCurrentQIndex] = useState(initialProgress.currentQIndex);
  const [questionTimeLeft, setQuestionTimeLeft] = useState(() =>
    Math.max(
      0,
      SECONDS_PER_QUESTION -
        Math.floor((Date.now() - initialProgress.questionStartedAt) / 1000),
    ),
  );
  const [overallSecondsRemaining, setOverallSecondsRemaining] = useState(() =>
    serverRemainingSeconds !== null
      ? serverRemainingSeconds
      : Math.max(
          0,
          OVERALL_TOTAL_SECONDS -
            Math.floor((Date.now() - initialProgress.examStartedAt) / 1000),
        ),
  );
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>(
    mergedInitialAnswers,
  );
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [isSubmittingResult, setIsSubmittingResult] = useState(false);
  const [result, setResult] = useState<DemoExamResult | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [fullscreenWarning, setFullscreenWarning] = useState(false);
  const [showSubmitConfirm, setShowSubmitConfirm] = useState(false);

  // Tab-switch enforcement: 2 warnings allowed, 3rd switch terminates the exam
  const MAX_TAB_SWITCH_WARNINGS = 2;
  const [tabSwitchCount, setTabSwitchCount] = useState(0);
  const [showTabSwitchWarning, setShowTabSwitchWarning] = useState(false);
  const tabSwitchCountRef = useRef(0);
  const lastTabSwitchAtRef = useRef(0);

  // Strict Proctoring Termination state
  const [isTerminated, setIsTerminated] = useState(false);
  const [terminationEvent, setTerminationEvent] = useState<TerminationEvent | null>(null);

  // Maintain strict full-screen mode during exam
  const ensureFullscreen = useCallback(async () => {
    try {
      if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
        await document.documentElement.requestFullscreen();
      }
      if (document.fullscreenElement) {
        setFullscreenWarning(false);
      } else {
        setFullscreenWarning(true);
      }
    } catch {
      // Browser blocked automatic fullscreen (requires user gesture) — block UI until user clicks
      if (!document.fullscreenElement) {
        setFullscreenWarning(true);
      }
    }
  }, []);

  useEffect(() => {
    if (isSubmitted || isTerminated) return;

    // Browsers require a user gesture to enter fullscreen; if not already in fullscreen,
    // show the blocking "Full Screen Required" overlay so the student enters via click.
    if (!document.fullscreenElement) {
      setFullscreenWarning(true);
    }

    const handleFullscreenChange = () => {
      if (!document.fullscreenElement && !isSubmitted && !isTerminated) {
        setFullscreenWarning(true);
      } else {
        setFullscreenWarning(false);
      }
    };

    document.addEventListener("fullscreenchange", handleFullscreenChange);

    return () => {
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
    };
  }, [isSubmitted, isTerminated]);

  // Detect tab switch / window focus loss: 2 warnings, 3rd time terminates the exam
  useEffect(() => {
    if (isSubmitted || isTerminated) return;

    const recordTabSwitchViolation = () => {
      if (isSubmitted || isTerminated) return;
      const now = Date.now();
      // Deduplicate simultaneous visibilitychange + blur events from a single switch
      if (now - lastTabSwitchAtRef.current < 1000) return;
      lastTabSwitchAtRef.current = now;

      const nextCount = tabSwitchCountRef.current + 1;
      tabSwitchCountRef.current = nextCount;
      setTabSwitchCount(nextCount);

      if (nextCount > MAX_TAB_SWITCH_WARNINGS) {
        setShowTabSwitchWarning(false);
        setFullscreenWarning(false);
        setIsTerminated(true);
        setTerminationEvent({
          reasonType: "TAB_SWITCHING",
          reasonMessage:
            "Exam terminated: You switched out of the exam tab 3 times.",
          timestamp: now,
          totalViolations: nextCount,
          totalSeriousViolations: nextCount,
          evidenceSnapshots: [],
          incidentHistory: [],
        });
      } else {
        setShowTabSwitchWarning(true);
      }
    };

    const handleVisibilityChange = () => {
      if (document.hidden) {
        recordTabSwitchViolation();
      }
    };

    const handleWindowBlur = () => {
      recordTabSwitchViolation();
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("blur", handleWindowBlur);

    return () => {
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.removeEventListener("blur", handleWindowBlur);
    };
  }, [isSubmitted, isTerminated]);

  // Handle termination from AI proctor
  // CAMERA-OFF BRANCH: kept for restore with InExamProctorWidget (currently unused).
  const handleExamTerminated = useCallback((event: TerminationEvent) => {
    console.warn("[Live Exam] Exam terminated due to proctoring violation limit:", event);
    setIsTerminated(true);
    setTerminationEvent(event);
  }, []);

  const questionStartTimeRef = useRef(initialProgress.questionStartedAt);
  const isTransitioningRef = useRef(false);
  const examStartTimeRef = useRef(initialProgress.examStartedAt);
  const lastTrackedQIndexRef = useRef(initialProgress.currentQIndex);

  // Autosave progress to localStorage so refresh/disconnect never wipes answers or resets timer.
  useEffect(() => {
    if (isSubmitted || typeof window === "undefined") return;
    try {
      window.localStorage.setItem(
        progressStorageKey,
        JSON.stringify({
          selectedAnswers,
          currentQIndex,
          examStartedAt: examStartTimeRef.current,
          questionStartedAt: questionStartTimeRef.current,
        }),
      );
    } catch {
      // ignore storage quota errors
    }
  }, [progressStorageKey, selectedAnswers, currentQIndex, isSubmitted]);

  // Single 1-second timer driving both per-question countdown and overall exam deadline
  // (avoids 4x/sec re-renders across 2,000 concurrent browsers).
  const serverTimerAnchorRef = useRef(Date.now());
  useEffect(() => {
    if (isSubmitted || isTerminated) return;

    // Only reset question start timestamp when moving to a new question (preserve on refresh).
    if (lastTrackedQIndexRef.current !== currentQIndex) {
      questionStartTimeRef.current = Date.now();
      lastTrackedQIndexRef.current = currentQIndex;
    }
    isTransitioningRef.current = false;

    const tick = () => {
      const now = Date.now();

      const qElapsed = Math.floor((now - questionStartTimeRef.current) / 1000);
      const qRemaining = Math.max(0, SECONDS_PER_QUESTION - qElapsed);
      setQuestionTimeLeft((prev) => (prev === qRemaining ? prev : qRemaining));

      const overallRemaining =
        serverRemainingSeconds !== null
          ? Math.max(
              0,
              effectiveOverallTotalSeconds -
                Math.floor((now - serverTimerAnchorRef.current) / 1000),
            )
          : Math.max(
              0,
              OVERALL_TOTAL_SECONDS -
                Math.floor((now - examStartTimeRef.current) / 1000),
            );
      setOverallSecondsRemaining((prev) =>
        prev === overallRemaining ? prev : overallRemaining,
      );

      if (overallRemaining <= 0) {
        setIsSubmitted(true);
        return;
      }

      if (qRemaining <= 0 && !isTransitioningRef.current) {
        isTransitioningRef.current = true;
        setCurrentQIndex((prevIndex) => {
          if (prevIndex < TOTAL_QUESTIONS - 1) {
            return prevIndex + 1;
          }
          setIsSubmitted(true);
          return prevIndex;
        });
      }
    };

    const interval = setInterval(tick, 1000);
    return () => clearInterval(interval);
  }, [
    currentQIndex,
    isSubmitted,
    isTerminated,
    TOTAL_QUESTIONS,
    SECONDS_PER_QUESTION,
    OVERALL_TOTAL_SECONDS,
    serverRemainingSeconds,
    effectiveOverallTotalSeconds,
  ]);

  const selectedAnswersRef = useRef(selectedAnswers);
  selectedAnswersRef.current = selectedAnswers;
  const hasRequestedSubmitRef = useRef(false);

  const currentQ = exam.questions[currentQIndex];

  // Debounced & batched server autosave (reduces API/DB write load for 2,000+ concurrent students).
  const pendingSyncRef = useRef<Map<string, string[]>>(new Map());
  const syncTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const flushPendingAnswersToServer = useCallback(() => {
    if (syncTimerRef.current) {
      clearTimeout(syncTimerRef.current);
      syncTimerRef.current = null;
    }
    if (
      exam.examSource !== "live" ||
      !exam.attemptSnapshotId ||
      pendingSyncRef.current.size === 0
    ) {
      return;
    }
    const token = getAccessToken();
    if (!token) return;

    const batch = Array.from(pendingSyncRef.current.entries()).map(
      ([questionId, selectedOptionIds]) => ({ questionId, selectedOptionIds }),
    );
    pendingSyncRef.current.clear();

    void saveLiveExamAnswers(exam.attemptSnapshotId, batch, token).catch(() => {
      // Non-blocking: localStorage + final submit still carry all answers.
    });
  }, [exam.attemptSnapshotId, exam.examSource]);

  const queueAnswerForServer = useCallback(
    (questionId: string, selectedOptionIds: string[]) => {
      if (exam.examSource !== "live" || !exam.attemptSnapshotId) return;
      pendingSyncRef.current.set(questionId, selectedOptionIds);
      if (syncTimerRef.current) {
        clearTimeout(syncTimerRef.current);
      }
      syncTimerRef.current = setTimeout(() => {
        flushPendingAnswersToServer();
      }, 2000);
    },
    [exam.attemptSnapshotId, exam.examSource, flushPendingAnswersToServer],
  );

  useEffect(() => {
    return () => {
      if (syncTimerRef.current) {
        clearTimeout(syncTimerRef.current);
      }
    };
  }, []);

  // Selecting an option: stays on the question so student can change or clear response during the 1 minute
  const handleSelectOption = (optionId: string) => {
    if (!currentQ || isSubmitted || isTerminated) return;
    setSelectedAnswers((prev) => ({
      ...prev,
      [currentQ.id]: optionId,
    }));
    queueAnswerForServer(currentQ.id, [optionId]);
  };

  // Clear Response for current question
  const handleClearResponse = () => {
    if (!currentQ || isSubmitted || isTerminated) return;
    setSelectedAnswers((prev) => {
      const copy = { ...prev };
      delete copy[currentQ.id];
      return copy;
    });
    queueAnswerForServer(currentQ.id, []);
  };

  // Advance manually to the next question
  const handleNextQuestion = () => {
    if (isSubmitted || isTerminated) return;
    flushPendingAnswersToServer();
    if (currentQIndex < TOTAL_QUESTIONS - 1) {
      setCurrentQIndex((prev) => Math.min(TOTAL_QUESTIONS - 1, prev + 1));
      setQuestionTimeLeft(SECONDS_PER_QUESTION);
    }
  };

  // Confirm and trigger final submission
  const handleConfirmSubmit = () => {
    flushPendingAnswersToServer();
    setShowSubmitConfirm(false);
    setIsSubmitted(true);
  };

  const formatTimer = (totalSecs: number) => {
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  };

  const submitAnswersToBackend = useCallback(async () => {
    setIsSubmittingResult(true);
    setSubmitError(null);

    const answers = Object.entries(selectedAnswersRef.current).map(
      ([questionId, optionId]) => ({
        questionId,
        selectedOptionIds: [optionId],
      }),
    );

    try {
      const token = getAccessToken();
      if (!token) {
        throw new Error("Please log in as a student to submit and save exam results.");
      }

      // Retry transient/429/5xx errors with jittered backoff to smooth 2000-user submit spikes.
      let payload: DemoExamResult | null = null;
      let lastError: unknown = null;
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          payload = await submitDemoExamAnswers(answers, {
            paperSet: exam.paperSet,
            examSessionId: exam.id,
            examSource: exam.examSource === "live" ? "live" : "demo",
            attemptSnapshotId: exam.attemptSnapshotId,
            token,
          });
          break;
        } catch (err) {
          lastError = err;
          const retryable =
            !(err instanceof ApiError) ||
            err.statusCode === 429 ||
            err.statusCode >= 500;
          if (!retryable || attempt === 2) {
            throw err;
          }
          const delayMs = (attempt + 1) * 800 + Math.floor(Math.random() * 700);
          await new Promise((resolve) => setTimeout(resolve, delayMs));
        }
      }
      if (!payload) {
        throw lastError ?? new Error("Failed to submit exam answers.");
      }

      try {
        window.localStorage.removeItem(progressStorageKey);
      } catch {
        // ignore
      }
      setResult(payload);
      saveCompletedExamResult(mapDemoExamResultToStored(payload, exam.id));
      if (exam.examSource !== "live") {
        advanceDemoPaperSet(exam.paperSet);
      }
    } catch (error) {
      if (error instanceof ApiError) {
        setSubmitError(error.message);
      } else if (error instanceof Error) {
        setSubmitError(error.message);
      } else {
        setSubmitError("Failed to submit exam answers. Please try again.");
      }
      hasRequestedSubmitRef.current = false;
    } finally {
      setIsSubmittingResult(false);
    }
  }, [exam.attemptSnapshotId, exam.examSource, exam.id, exam.paperSet]);

  useEffect(() => {
    if (!isSubmitted || hasRequestedSubmitRef.current) {
      return;
    }
    hasRequestedSubmitRef.current = true;
    void submitAnswersToBackend();
  }, [isSubmitted, submitAnswersToBackend]);

  // Clean up camera stream and exit fullscreen only when exam is submitted and student returns to dashboard
  const handleExitToDashboard = () => {
    try {
      if (cameraStream) {
        cameraStream.getTracks().forEach((track) => track.stop());
      }
      if (document.fullscreenElement) {
        document.exitFullscreen();
      }
    } catch {
      // ignore
    }
    onFinishExam();
  };

  if (isSubmitted) {
    if (isSubmittingResult && !result) {
      return (
        <div className="min-h-screen bg-[#F8FAFC] text-slate-900 flex items-center justify-center p-4 sm:p-6 font-sans antialiased">
          <div className="bg-white border border-slate-200/90 rounded-3xl p-8 sm:p-12 max-w-md w-full text-center space-y-4 shadow-xl">
            <div className="mx-auto size-10 rounded-full border-2 border-violet-200 border-t-violet-600 animate-spin" />
            <h2 className="text-xl font-black text-slate-900">Submitting your answers</h2>
            <p className="text-sm text-slate-500">
              Calculating your score securely on the server…
            </p>
          </div>
        </div>
      );
    }

    if (submitError && !result) {
      return (
        <div className="min-h-screen bg-[#F8FAFC] text-slate-900 flex items-center justify-center p-4 sm:p-6 font-sans antialiased">
          <div className="bg-white border border-slate-200/90 rounded-3xl p-8 sm:p-12 max-w-md w-full text-center space-y-5 shadow-xl">
            <h2 className="text-xl font-black text-slate-900">Unable to submit exam</h2>
            <p className="text-sm text-slate-500">{submitError}</p>
            <div className="flex flex-col gap-3">
              <button
                type="button"
                onClick={() => {
                  hasRequestedSubmitRef.current = true;
                  void submitAnswersToBackend();
                }}
                disabled={isSubmittingResult}
                className="w-full py-3.5 rounded-2xl bg-violet-600 text-white font-extrabold cursor-pointer disabled:opacity-60"
              >
                {isSubmittingResult ? "Retrying…" : "Retry submission"}
              </button>
              <button
                type="button"
                onClick={handleExitToDashboard}
                className="w-full py-3.5 rounded-2xl border border-slate-200 text-slate-700 font-bold cursor-pointer"
              >
                Return to Dashboard
              </button>
            </div>
          </div>
        </div>
      );
    }

    if (result) {
      const domainSections = result.sectionScores.filter((section) => section.maxScore > 0);
      const reviews = result.questionReviews ?? [];

      return (
        <div className="min-h-screen bg-[#F8FAFC] text-slate-900 font-sans antialiased">
          <div className="sticky top-0 z-30 bg-[#F8FAFC]/90 backdrop-blur-md border-b border-slate-200/80 px-4 sm:px-6 py-3">
            <div className="mx-auto max-w-3xl flex justify-end">
              <button
                type="button"
                onClick={handleExitToDashboard}
                className="py-2.5 px-5 rounded-xl bg-gradient-to-r from-violet-600 via-indigo-600 to-purple-600 text-white font-extrabold text-sm shadow-lg shadow-violet-600/25 hover:scale-[1.01] active:scale-[0.99] transition cursor-pointer"
              >
                ← Return to Dashboard
              </button>
            </div>
          </div>

          <div className="mx-auto max-w-3xl space-y-5 p-4 sm:p-6">
            <div className="bg-white border border-slate-200/90 rounded-3xl p-6 sm:p-8 text-center space-y-5 shadow-xl">
              <div className="size-16 rounded-full bg-emerald-100 text-emerald-600 border border-emerald-200 flex items-center justify-center mx-auto text-2xl font-black shadow-sm">
                ✓
              </div>

              <div className="space-y-1.5">
                <span className="text-xs font-bold text-violet-600 uppercase tracking-wider">
                  {result.examTitle || "Cognitive abilities"} •{" "}
                  {exam.examSource === "live"
                    ? "Distributed paper"
                    : `Paper Set ${exam.paperSet}`}{" "}
                  • {result.totalMarks} Marks
                </span>
                <h2 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
                  Exam Completed!
                </h2>
                <p className="text-xs sm:text-sm text-slate-500">
                  Score summary plus your answers compared with the original correct options.
                </p>
              </div>

              <div className="p-5 rounded-2xl bg-violet-50 border border-violet-100">
                <span className="text-[10px] font-bold text-violet-600 uppercase block">Score</span>
                <span className="text-4xl font-black text-violet-700 mt-1 block">
                  {result.totalScore}
                  <span className="text-lg text-violet-400 font-bold"> / {result.totalMarks}</span>
                </span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-2xl bg-slate-50 border border-slate-200">
                <div className="p-2">
                  <span className="text-[10px] font-bold text-slate-500 uppercase block">Correct</span>
                  <span className="text-xl font-black text-emerald-600 mt-1 block">
                    {result.correctAnswers}
                  </span>
                </div>
                <div className="p-2">
                  <span className="text-[10px] font-bold text-slate-500 uppercase block">Incorrect</span>
                  <span className="text-xl font-black text-rose-600 mt-1 block">
                    {result.incorrectAnswers}
                  </span>
                </div>
                <div className="p-2">
                  <span className="text-[10px] font-bold text-slate-500 uppercase block">Attempted</span>
                  <span className="text-xl font-black text-indigo-600 mt-1 block">
                    {result.attempted}
                  </span>
                </div>
                <div className="p-2">
                  <span className="text-[10px] font-bold text-slate-500 uppercase block">Unattempted</span>
                  <span className="text-xl font-black text-slate-700 mt-1 block">
                    {result.unattempted}
                  </span>
                </div>
              </div>

              {domainSections.length > 0 && (
                <div className="text-left space-y-2">
                  <h3 className="text-xs font-black text-slate-500 uppercase tracking-wider px-1">
                    Section scores
                  </h3>
                  <div className="space-y-2">
                    {domainSections.map((section) => (
                      <div
                        key={section.cognitiveDomain}
                        className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3"
                      >
                        <div>
                          <p className="text-sm font-bold text-slate-900">
                            {section.cognitiveDomain}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {section.correct} correct · {section.attempted} attempted
                          </p>
                        </div>
                        <p className="text-sm font-black text-violet-700 tabular-nums">
                          {section.score}/{section.maxScore}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {reviews.length > 0 && (
              <div className="bg-white border border-slate-200/90 rounded-3xl p-5 sm:p-6 shadow-xl space-y-4">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="text-sm font-black text-slate-900 uppercase tracking-wider">
                    Answer review
                  </h3>
                  <span className="text-[11px] font-bold text-slate-500">
                    {reviews.length} questions
                  </span>
                </div>

                <div className="space-y-3">
                  {reviews.map((review) => (
                    <QuestionReviewCard key={review.questionId} review={review} />
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      );
    }
  }

  const currentAnswer = currentQ ? selectedAnswers[currentQ.id] : undefined;

  return (
    <div className="h-dvh w-full max-w-full bg-[#F8FAFC] text-slate-900 flex flex-col font-sans antialiased select-none overflow-x-clip overflow-y-auto box-border">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 w-full max-w-full min-w-0 shrink-0 overflow-x-clip">
        <div className="w-full max-w-full min-w-0 box-border px-3 sm:px-4 py-2 flex items-center gap-2 sm:gap-3">
          {/* Left: logo + title + total time */}
          <div className="flex items-center gap-2 min-w-0 flex-1">
            <div className="size-8 rounded-lg bg-gradient-to-br from-violet-600 to-indigo-600 text-white flex items-center justify-center font-black text-[11px] shrink-0">
              IMO
            </div>
            <div className="min-w-0 sm:block">
              <h1 className="text-xs sm:text-sm font-black text-slate-900 leading-tight truncate max-w-[8rem] sm:max-w-[14rem] md:max-w-[18rem]">
                {exam.title || "IMO Olympiad"}
              </h1>
              <p className="text-[10px] font-semibold text-slate-500 truncate">
                Q{currentQIndex + 1}/{TOTAL_QUESTIONS} • {exam.totalMarks || 100} Marks
              </p>
            </div>

            <div className="flex items-center gap-1 px-2 py-1 rounded-lg bg-violet-50 border border-violet-100 text-violet-800 shrink-0">
              <svg className="w-3 h-3 text-violet-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.2">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
              <span className="text-[10px] font-bold text-violet-500 hidden sm:inline">Total</span>
              <span className="font-mono text-[11px] sm:text-xs font-black tabular-nums">
                {formatTimer(overallSecondsRemaining)}
              </span>
            </div>
          </div>

          {/* Right: compact question timer + camera */}
          <div className="flex items-center gap-2 shrink-0 min-w-0">
            <div
              className={`flex items-center gap-1.5 px-2 py-1 rounded-lg border min-w-0 ${
                questionTimeLeft <= 10
                  ? "bg-rose-50 border-rose-200 text-rose-700"
                  : "bg-slate-50 border-slate-200 text-slate-800"
              }`}
            >
              <span className="text-[10px] font-bold uppercase tracking-wide text-slate-500 hidden md:inline">
                Q{currentQIndex + 1}
              </span>
              <div className="w-12 sm:w-16 h-1 rounded-full bg-slate-200 overflow-hidden hidden sm:block">
                <div
                  className={`h-full ${questionTimeLeft <= 10 ? "bg-rose-500" : "bg-violet-600"}`}
                  style={{ width: `${(questionTimeLeft / SECONDS_PER_QUESTION) * 100}%` }}
                />
              </div>
              <span
                className={`font-mono text-[11px] sm:text-xs font-black tabular-nums ${
                  questionTimeLeft <= 10 ? "text-rose-600 animate-pulse" : "text-violet-800"
                }`}
              >
                {formatTimer(questionTimeLeft)}
              </span>
            </div>

            {tabSwitchCount > 0 && !isTerminated && (
              <div className="hidden sm:flex items-center gap-1 px-2 py-1 rounded-lg bg-amber-50 border border-amber-300 text-amber-800 text-[10px] font-black">
                <span>Warnings:</span>
                <span className="tabular-nums">
                  {Math.min(tabSwitchCount, MAX_TAB_SWITCH_WARNINGS)}/{MAX_TAB_SWITCH_WARNINGS}
                </span>
              </div>
            )}

            {/* CAMERA-OFF BRANCH: in-exam camera/audio proctoring disabled so PCs
                without webcam/mic are not terminated mid-exam. Uncomment to restore.
            <InExamProctorWidget
              stream={cameraStream}
              onExamTerminated={handleExamTerminated}
              onReturnToDashboard={handleExitToDashboard}
              className="shadow-sm"
            />
            */}
          </div>
        </div>

        <div className="w-full h-0.5 bg-slate-100 overflow-hidden">
          <div
            className={`h-full transition-all duration-1000 ${
              questionTimeLeft <= 10 ? "bg-rose-500" : "bg-violet-600"
            }`}
            style={{ width: `${(questionTimeLeft / SECONDS_PER_QUESTION) * 100}%` }}
          />
        </div>
      </header>

      {showTabSwitchWarning && !isTerminated && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-white border-2 border-amber-500 rounded-2xl p-5 sm:p-6 max-w-sm w-full text-center space-y-3 shadow-2xl">
            <div className="size-12 rounded-full bg-amber-100 text-amber-600 flex items-center justify-center text-2xl mx-auto">
              ⚠️
            </div>
            <p className="text-[11px] font-black uppercase tracking-wider text-amber-700">
              {tabSwitchCount === 1
                ? "Warning 1 of 2"
                : "Final Warning (2 of 2)"}
            </p>
            <h3 className="text-base font-black text-slate-900">
              Tab Switching Detected
            </h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              {tabSwitchCount === 1
                ? "Switching tabs or leaving the exam window is strictly prohibited. You have 1 warning remaining before your exam is automatically terminated."
                : "This is your final warning. Switching out of the exam tab one more time will immediately terminate your exam."}
            </p>
            <button
              type="button"
              onClick={() => {
                setShowTabSwitchWarning(false);
                void ensureFullscreen();
              }}
              className="w-full py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-bold text-sm cursor-pointer transition"
            >
              I Understand, Return to Exam
            </button>
          </div>
        </div>
      )}

      {fullscreenWarning && !isTerminated && !showTabSwitchWarning && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-white border-2 border-rose-500 rounded-2xl p-5 sm:p-6 max-w-sm w-full text-center space-y-3 shadow-2xl">
            <div className="size-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center text-2xl mx-auto">
              ⚠️
            </div>
            <h3 className="text-base font-black text-slate-900">Full Screen Required</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              This exam can only be taken in full screen mode. Click below to enter full screen and continue.
            </p>
            <button
              type="button"
              onClick={ensureFullscreen}
              className="w-full py-2.5 rounded-xl bg-violet-600 hover:bg-violet-700 text-white font-bold text-sm cursor-pointer transition"
            >
              Enter Full Screen Exam
            </button>
          </div>
        </div>
      )}

      {isTerminated && (
        <div className="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-white border-2 border-rose-600 rounded-2xl p-6 sm:p-7 max-w-md w-full text-center space-y-4 shadow-2xl">
            <div className="size-14 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center text-3xl mx-auto">
              ⛔
            </div>
            <h3 className="text-lg font-black text-slate-900">Exam Terminated</h3>
            <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
              {terminationEvent?.reasonMessage ??
                "Your exam has been terminated due to repeated tab switching violations."}
            </p>
            <button
              type="button"
              onClick={handleExitToDashboard}
              className="w-full py-3 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-extrabold text-sm cursor-pointer transition"
            >
              Return to Dashboard
            </button>
          </div>
        </div>
      )}

      {/* Focused question surface — no nested card */}
      <main
        className={`flex-1 w-full max-w-full min-w-0 box-border overflow-x-clip px-4 sm:px-6 md:px-8 py-4 sm:py-5 ${
          isTerminated ? "pointer-events-none opacity-40 select-none" : ""
        }`}
      >
        {currentQ ? (
          <div className="w-full max-w-3xl mx-auto min-w-0 space-y-4">
            <div className="flex flex-wrap items-center gap-1.5 min-w-0">
              <span className="px-2 py-0.5 rounded-md bg-violet-50 text-violet-700 text-[10px] font-black">
                Q{currentQIndex + 1}/{TOTAL_QUESTIONS}
              </span>
              <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 text-[10px] font-bold truncate max-w-[12rem]">
                {currentQ.subject || getExamPartLabel(currentQIndex + 1)}
              </span>
              <span className="text-[10px] font-bold text-slate-400">
                +{currentQ.marks || 2} marks
              </span>
            </div>

            <ExamQuestionText text={currentQ.question} />

            {currentQ.diagramUrl ? (
              <figure className="rounded-xl border border-slate-200 bg-white p-3 sm:p-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={resolveExamDiagramUrl(currentQ.diagramUrl)}
                  alt={currentQ.diagramAltText || `Diagram for question ${currentQIndex + 1}`}
                  className="mx-auto block h-auto max-h-[360px] w-full max-w-xl object-contain bg-white"
                  loading="eager"
                  referrerPolicy="no-referrer"
                  onError={(event) => {
                    const target = event.currentTarget;
                    target.style.display = "none";
                    const fallback = target.nextElementSibling;
                    if (fallback instanceof HTMLElement) {
                      fallback.hidden = false;
                    }
                  }}
                />
                <p
                  hidden
                  className="mt-2 text-center text-[11px] font-semibold text-rose-600"
                >
                  Diagram failed to load. Check API static path:
                  {" "}
                  {resolveExamDiagramUrl(currentQ.diagramUrl)}
                </p>
                {currentQ.diagramAltText ? (
                  <figcaption className="mt-2 text-center text-[10px] font-medium text-slate-500">
                    {currentQ.diagramAltText}
                  </figcaption>
                ) : null}
              </figure>
            ) : null}

            <div className="space-y-2 min-w-0">
              {currentQ.options.map((opt) => {
                const isSelected = currentAnswer === opt.id;

                return (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => handleSelectOption(opt.id)}
                    className={`w-full max-w-full min-w-0 text-left px-3 py-2.5 rounded-xl border transition-all flex items-center gap-2.5 cursor-pointer box-border ${
                      isSelected
                        ? "bg-violet-50 border-violet-500 text-violet-950 ring-1 ring-violet-400/30"
                        : "bg-white border-slate-200 text-slate-700 hover:border-violet-300"
                    }`}
                  >
                    <span
                      className={`size-7 rounded-md text-[11px] font-black flex items-center justify-center shrink-0 border ${
                        isSelected
                          ? "bg-violet-600 text-white border-violet-600"
                          : "bg-slate-100 text-slate-600 border-slate-200"
                      }`}
                    >
                      {opt.id}
                    </span>
                    <ExamMathText
                      text={opt.text}
                      className="text-xs sm:text-[13px] font-medium flex-1 min-w-0 leading-snug break-words [overflow-wrap:anywhere]"
                    />
                  </button>
                );
              })}
            </div>

            <div className="pt-3 flex flex-wrap items-center justify-between gap-2">
              <button
                type="button"
                disabled={!currentAnswer}
                onClick={handleClearResponse}
                className={`px-3 py-1.5 rounded-lg border text-[11px] font-bold transition cursor-pointer ${
                  currentAnswer
                    ? "border-rose-200 bg-rose-50 text-rose-600 hover:bg-rose-100"
                    : "border-slate-200 bg-slate-50 text-slate-400 cursor-not-allowed opacity-50"
                }`}
              >
                Clear Response
              </button>

              <div className="flex items-center gap-2">
                {currentQIndex < TOTAL_QUESTIONS - 1 && (
                  <button
                    type="button"
                    onClick={handleNextQuestion}
                    className="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-700 text-white text-xs font-extrabold transition cursor-pointer shadow-sm"
                  >
                    Next →
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setShowSubmitConfirm(true)}
                  className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-extrabold transition cursor-pointer shadow-sm"
                >
                  Submit Exam
                </button>
              </div>
            </div>

            <p className="text-[10px] text-slate-400 font-medium text-right">
              Auto-saved • Advances every 1 min
            </p>
          </div>
        ) : (
          <div className="text-center py-12 text-slate-400 text-sm">Loading question...</div>
        )}
      </main>

      {showSubmitConfirm && !isSubmitted && !isTerminated && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 max-w-sm w-full text-center space-y-4 shadow-2xl">
            <h3 className="text-base font-black text-slate-900">Submit Exam?</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              You have answered{" "}
              <span className="font-bold text-slate-900">
                {Object.keys(selectedAnswers).length}
              </span>{" "}
              out of{" "}
              <span className="font-bold text-slate-900">{TOTAL_QUESTIONS}</span>{" "}
              questions. Once submitted, you cannot change your answers.
            </p>
            <div className="flex gap-2.5">
              <button
                type="button"
                onClick={() => setShowSubmitConfirm(false)}
                className="flex-1 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-bold text-xs cursor-pointer hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmSubmit}
                className="flex-1 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs cursor-pointer"
              >
                Confirm Submit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function reviewStatusStyles(status: DemoExamQuestionReview["status"]) {
  switch (status) {
    case "correct":
      return {
        badge: "bg-emerald-50 text-emerald-700 border-emerald-200",
        label: "Correct",
        border: "border-emerald-200",
      };
    case "incorrect":
      return {
        badge: "bg-rose-50 text-rose-700 border-rose-200",
        label: "Incorrect",
        border: "border-rose-200",
      };
    default:
      return {
        badge: "bg-slate-100 text-slate-600 border-slate-200",
        label: "Unattempted",
        border: "border-slate-200",
      };
  }
}

function optionLabel(
  options: DemoExamQuestionReview["options"],
  optionIds: string[]
): string {
  if (optionIds.length === 0) return "—";
  return optionIds
    .map((id) => {
      const option = options.find((item) => item.id === id);
      return option ? `${option.id}. ${option.text}` : id;
    })
    .join(", ");
}

function QuestionReviewCard({ review }: { review: DemoExamQuestionReview }) {
  const styles = reviewStatusStyles(review.status);
  const diagramSrc = resolveExamDiagramUrl(review.diagramUrl);

  return (
    <article
      className={`rounded-2xl border ${styles.border} bg-slate-50/60 p-4 space-y-3 text-left`}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="px-2 py-0.5 rounded-md bg-violet-50 text-violet-700 text-[10px] font-black">
          Q{review.questionNumber}
        </span>
        <span className="px-2 py-0.5 rounded-md bg-white text-slate-600 text-[10px] font-bold border border-slate-200">
          {getExamPartLabelFromDomain(review.cognitiveDomain)}
        </span>
        <span
          className={`px-2 py-0.5 rounded-md text-[10px] font-black uppercase border ${styles.badge}`}
        >
          {styles.label}
        </span>
        <span className="ml-auto text-[10px] font-bold text-slate-500">
          {review.marksAwarded}/{review.marks} marks
        </span>
      </div>

      <ExamQuestionText text={review.questionText} className="text-sm" />

      {diagramSrc ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={diagramSrc}
          alt={review.diagramAltText || `Diagram for question ${review.questionNumber}`}
          className="mx-auto max-h-48 w-auto max-w-full object-contain rounded-lg border border-slate-200 bg-white p-2"
        />
      ) : null}

      <div className="grid gap-2 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-2.5">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Your answer
          </p>
          <ExamMathText
            as="p"
            text={optionLabel(review.options, review.selectedOptionIds)}
            className="mt-1 text-xs font-semibold text-slate-800 break-words"
          />
        </div>
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 px-3 py-2.5">
          <p className="text-[10px] font-bold uppercase tracking-wider text-emerald-700">
            Correct answer
          </p>
          <ExamMathText
            as="p"
            text={optionLabel(review.options, review.correctOptionIds)}
            className="mt-1 text-xs font-semibold text-emerald-900 break-words"
          />
        </div>
      </div>

      <div className="space-y-1.5">
        {review.options.map((option) => {
          const selected = review.selectedOptionIds.includes(option.id);
          const correct = review.correctOptionIds.includes(option.id);
          let tone =
            "border-slate-200 bg-white text-slate-700";
          if (correct) {
            tone = "border-emerald-300 bg-emerald-50 text-emerald-900";
          } else if (selected) {
            tone = "border-rose-300 bg-rose-50 text-rose-900";
          }

          return (
            <div
              key={option.id}
              className={`flex items-start gap-2 rounded-lg border px-3 py-2 text-xs ${tone}`}
            >
              <span className="font-black shrink-0">{option.id}</span>
              <ExamMathText
                text={option.text}
                className="font-medium break-words"
              />
              <span className="ml-auto shrink-0 text-[10px] font-bold uppercase">
                {correct ? "Correct" : selected ? "Yours" : ""}
              </span>
            </div>
          );
        })}
      </div>

      {review.explanation ? (
        <div className="text-[11px] text-slate-600 leading-relaxed border-t border-slate-200 pt-2">
          <span className="font-bold text-slate-700">Explanation: </span>
          <ExamMathText text={review.explanation} />
        </div>
      ) : null}
    </article>
  );
}
