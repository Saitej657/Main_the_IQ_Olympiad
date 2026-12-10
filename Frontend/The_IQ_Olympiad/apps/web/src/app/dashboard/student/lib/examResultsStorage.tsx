import React from "react";
import type { OlympiadExam } from "../components/pannel/Olympiad/types";
import type { OlympiadResultRecord } from "../components/pannel/Results/types";
import type { ExamResultItem } from "../types";

export interface QuestionReviewItem {
  questionId: string;
  questionNumber: number;
  section: string;
  question: string;
  options: { id: string; text: string }[];
  userAnswer?: string; // e.g. "A" | "B" | "C" | "D" | undefined
  correctAnswer: string; // e.g. "D"
  isCorrect: boolean;
  isAttempted: boolean;
  marks: number;
  earnedMarks: number;
  explanation?: string;
}

export interface SectionScoreSummary {
  section: string;
  totalQuestions: number;
  attempted: number;
  correct: number;
  wrong: number;
  score: number;
  totalMarks: number;
  accuracy: number;
}

export interface StoredExamResult {
  id: string;
  examId: string;
  title: string;
  subjectSlug: string;
  iconType: "science" | "math" | "english" | "cyber" | "reasoning" | "iq";
  date: string;
  time: string;
  submittedAt: string;
  score: number;
  totalScore: number;
  percentage: number;
  passingMarks: number;
  totalQuestions: number;
  attempted: number;
  unattempted: number;
  correctCount: number;
  wrongCount: number;
  accuracy: number;
  nationalRank: number;
  medal: "gold" | "silver" | "bronze" | "none";
  resultStatus: "Qualified" | "Participation" | "Not Qualified";
  sectionBreakdown: SectionScoreSummary[];
  questions: QuestionReviewItem[];
}

export const STORAGE_KEY_EXAM_RESULTS = "iqo_completed_exam_results";

export function saveCompletedExamResult(result: StoredExamResult): void {
  if (typeof window === "undefined") return;

  try {
    const existing = getCompletedExamResults();
    // Filter out previous submission for the same exam if any, or prepend new attempt
    const updated = [result, ...existing.filter((r) => r.id !== result.id)];
    window.localStorage.setItem(STORAGE_KEY_EXAM_RESULTS, JSON.stringify(updated));
  } catch (err) {
    console.error("Failed to save completed exam result to localStorage", err);
  }
}

export function replaceCompletedExamResults(results: StoredExamResult[]): void {
  if (typeof window === "undefined") return;

  try {
    if (results.length === 0) {
      window.localStorage.removeItem(STORAGE_KEY_EXAM_RESULTS);
    } else {
      window.localStorage.setItem(STORAGE_KEY_EXAM_RESULTS, JSON.stringify(results));
    }
  } catch (err) {
    console.error("Failed to sync completed exam results to localStorage", err);
  }
}

export function getCompletedExamResults(): StoredExamResult[] {
  if (typeof window === "undefined") return [];

  try {
    const raw = window.localStorage.getItem(STORAGE_KEY_EXAM_RESULTS);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch (err) {
    console.error("Failed to read completed exam results from localStorage", err);
    return [];
  }
}

export function getCompletedExamResultById(id: string): StoredExamResult | null {
  const results = getCompletedExamResults();
  return results.find((r) => r.id === id || r.examId === id) ?? null;
}

export function mapStoredResultToOlympiadExam(stored: StoredExamResult): OlympiadExam {
  // Numeric id hash from id/examId string for React key
  let numId = 1000;
  for (let i = 0; i < stored.id.length; i++) {
    numId = (numId * 31 + stored.id.charCodeAt(i)) % 100000;
  }

  return {
    id: numId,
    title: stored.title,
    description: `Official Olympiad Examination • Scored ${stored.score}/${stored.totalScore} (${stored.percentage.toFixed(1)}%)`,
    date: stored.date,
    time: stored.time,
    duration: "50 Mins",
    questions: stored.totalQuestions,
    marks: stored.totalScore,
    scorePercentage: Math.round(stored.percentage),
    status: "completed",
    countdownText: `${stored.percentage.toFixed(0)}%`,
    countdownSubtext: "Final Score",
    countdownColor: "text-emerald-600",
    statusBg: "bg-emerald-50 text-emerald-700 border-emerald-200",
    statusColor: "text-emerald-700",
    iconBg: "bg-violet-100 text-violet-700",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.2">
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  };
}

export function mapStoredResultToOlympiadResultRecord(stored: StoredExamResult): OlympiadResultRecord {
  return {
    id: stored.id,
    name: stored.title,
    subjectSlug: stored.subjectSlug,
    date: stored.date,
    score: stored.score,
    totalScore: stored.totalScore,
    percentage: stored.percentage,
    nationalRank: stored.nationalRank,
    totalStudents: 15000,
    medal: stored.medal,
    resultStatus: stored.resultStatus,
    iconType: stored.iconType,
    questions: stored.questions,
    sectionBreakdown: stored.sectionBreakdown,
  };
}

/** Map stored exam result into the dashboard Recent Results card shape. */
export function mapStoredResultToExamResultItem(
  stored: StoredExamResult
): ExamResultItem {
  const badgeVariant: ExamResultItem["badgeVariant"] =
    stored.medal === "gold" || stored.medal === "silver" || stored.medal === "bronze"
      ? stored.medal
      : stored.percentage >= 70
        ? "silver"
        : "bronze";

  const badgeName =
    stored.medal === "gold"
      ? "Gold"
      : stored.medal === "silver"
        ? "Silver"
        : stored.medal === "bronze"
          ? "Bronze"
          : stored.resultStatus;

  const subjectIcon: ExamResultItem["subjectIcon"] =
    stored.iconType === "science"
      ? "science"
      : stored.iconType === "english"
        ? "english"
        : stored.iconType === "reasoning"
          ? "reasoning"
          : "math";

  return {
    id: stored.id,
    title: stored.title,
    completedDate: stored.date,
    rank: stored.nationalRank > 0 ? stored.nationalRank : 0,
    badgeName,
    badgeVariant,
    scorePercentage: Math.round(stored.percentage),
    subjectIcon,
  };
}

type DemoResultLike = {
  resultId?: string;
  id?: string;
  examTitle?: string;
  paperSet?: number;
  examSessionId?: string | null;
  totalScore: number;
  totalMarks: number;
  attempted: number;
  correctAnswers: number;
  incorrectAnswers: number;
  unattempted: number;
  sectionScores?: Array<{
    cognitiveDomain: string;
    score: number;
    maxScore: number;
    attempted: number;
    correct: number;
  }>;
  questionReviews?: Array<{
    questionId: string;
    questionNumber: number;
    questionText: string;
    cognitiveDomain: string;
    options: { id: string; text: string }[];
    selectedOptionIds: string[];
    correctOptionIds: string[];
    isCorrect: boolean;
    status: "correct" | "incorrect" | "unattempted";
    marks: number;
    marksAwarded: number;
    explanation?: string | null;
  }>;
  submittedAt?: string;
};

/** Map API/demo exam payload into Results panel storage shape. */
export function mapDemoExamResultToStored(
  result: DemoResultLike,
  examSessionId?: string
): StoredExamResult {
  const submittedAt = result.submittedAt
    ? new Date(result.submittedAt)
    : new Date();
  const percentage =
    result.totalMarks > 0
      ? (result.totalScore / result.totalMarks) * 100
      : 0;
  const accuracy =
    result.attempted > 0
      ? (result.correctAnswers / result.attempted) * 100
      : 0;

  const medal: StoredExamResult["medal"] =
    percentage >= 85 ? "gold" : percentage >= 70 ? "silver" : percentage >= 50 ? "bronze" : "none";
  const resultStatus: StoredExamResult["resultStatus"] =
    percentage >= 50 ? "Qualified" : "Participation";

  const questions: QuestionReviewItem[] = (result.questionReviews ?? []).map(
    (review) => ({
      questionId: review.questionId,
      questionNumber: review.questionNumber,
      section: review.cognitiveDomain,
      question: review.questionText,
      options: review.options,
      userAnswer: review.selectedOptionIds[0],
      correctAnswer: review.correctOptionIds[0] ?? "",
      isCorrect: review.isCorrect,
      isAttempted: review.status !== "unattempted",
      marks: review.marks,
      earnedMarks: review.marksAwarded,
      explanation: review.explanation ?? undefined,
    })
  );

  const sectionBreakdown: SectionScoreSummary[] = (result.sectionScores ?? [])
    .filter((section) => section.maxScore > 0)
    .map((section) => {
      const wrong = Math.max(0, section.attempted - section.correct);
      const totalQuestions = Math.round(section.maxScore / 2) || section.attempted;
      return {
        section: section.cognitiveDomain,
        totalQuestions,
        attempted: section.attempted,
        correct: section.correct,
        wrong,
        score: section.score,
        totalMarks: section.maxScore,
        accuracy:
          section.attempted > 0
            ? Math.round((section.correct / section.attempted) * 100)
            : 0,
      };
    });

  const id =
    result.resultId ||
    result.id ||
    `cognitive-${result.paperSet ?? 1}-${submittedAt.getTime()}`;

  return {
    id,
    examId: examSessionId || result.examSessionId || id,
    title: result.examTitle?.trim() || "Cognitive abilities",
    subjectSlug: "iq",
    iconType: "iq",
    date: submittedAt.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    }),
    time: submittedAt.toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
    }),
    submittedAt: submittedAt.toISOString(),
    score: result.totalScore,
    totalScore: result.totalMarks,
    percentage: Number(percentage.toFixed(1)),
    passingMarks: Math.floor(result.totalMarks / 2),
    totalQuestions: questions.length || result.attempted + result.unattempted,
    attempted: result.attempted,
    unattempted: result.unattempted,
    correctCount: result.correctAnswers,
    wrongCount: result.incorrectAnswers,
    accuracy: Number(accuracy.toFixed(1)),
    nationalRank: 0,
    medal,
    resultStatus,
    sectionBreakdown,
    questions,
  };
}
