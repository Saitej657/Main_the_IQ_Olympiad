import demoData from "./sample_que_demo.json";

export type ExamOption = {
  id: string;
  text: string;
};

export type ExamQuestion = {
  id: string;
  subject: string;
  question: string;
  options: ExamOption[];
  marks: number;
  cognitiveDomain: string;
  difficulty: string;
  questionType: string;
  diagramUrl?: string | null;
  diagramAltText?: string | null;
  answer?: string;
  explanation?: string;
};

/** Resolve diagram paths via Nest API host (same LAN URL students already use). */
export function resolveExamDiagramUrl(
  path: string | null | undefined
): string {
  if (!path) return "";
  if (path.startsWith("data:")) {
    return path;
  }

  const apiBase = (
    process.env.NEXT_PUBLIC_API_URL?.trim() || "http://127.0.0.1:4000"
  ).replace(/\/$/, "");

  // Older AI imports stored absolute FastAPI URLs; rewrite to Nest static assets.
  if (path.startsWith("http://") || path.startsWith("https://")) {
    try {
      const parsed = new URL(path);
      if (parsed.pathname.includes("/static/diagrams/")) {
        const fileName = parsed.pathname.split("/").pop();
        return fileName
          ? `${apiBase}/static/diagrams/${fileName}`
          : `${apiBase}${parsed.pathname}`;
      }
    } catch {
      return path;
    }
    return path;
  }

  if (path.includes("/static/diagrams/")) {
    const fileName = path.split("/").pop();
    return fileName
      ? `${apiBase}/static/diagrams/${fileName}`
      : `${apiBase}${path.startsWith("/") ? path : `/${path}`}`;
  }

  return `${apiBase}${path.startsWith("/") ? path : `/${path}`}`;
}

export type ExamDetails = {
  id: string;
  title: string;
  category: string;
  grade: string;
  durationMinutes: number;
  totalMarks: number;
  passingMarks: number;
  paperSet: number;
  totalPaperSets: number;
  examSource?: "demo" | "live";
  poolId?: string;
  attemptSnapshotId?: string;
  startedAt?: string;
  expiresAt?: string;
  serverNow?: string;
  savedAnswers?: Record<string, string[]>;
  questions: ExamQuestion[];
};

/** Which paper set to serve next (cycles 1 → 2 → 1 … after each completed exam). */
export const DEMO_NEXT_PAPER_SET_KEY = "iq_demo_next_paper_set";

export function getNextDemoPaperSet(): number {
  if (typeof window === "undefined") {
    return 1;
  }
  const raw = window.localStorage.getItem(DEMO_NEXT_PAPER_SET_KEY);
  return raw === "2" ? 2 : 1;
}

export function advanceDemoPaperSet(completedSet: number): number {
  const next = completedSet === 1 ? 2 : 1;
  if (typeof window !== "undefined") {
    window.localStorage.setItem(DEMO_NEXT_PAPER_SET_KEY, String(next));
  }
  return next;
}

const DOMAIN_PART_LABELS: Record<string, string> = {
  THINK: "PART A — THINK",
  ANALYSE: "PART B — ANALYSE",
  SOLVE: "PART C — SOLVE",
  DECIDE: "PART D — DECIDE",
  CREATE: "PART E — CREATE",
};

export function getExamPartLabelFromDomain(domain: string): string {
  return DOMAIN_PART_LABELS[domain] ?? domain;
}

/** Fallback by 1-based position when domain is unavailable. */
export function getExamPartLabel(questionIndex1Based: number): string {
  if (questionIndex1Based <= 10) return "PART A — THINK";
  if (questionIndex1Based <= 20) return "PART B — ANALYSE";
  if (questionIndex1Based <= 30) return "PART C — SOLVE";
  if (questionIndex1Based <= 40) return "PART D — DECIDE";
  return "PART E — CREATE";
}

const EXCLUDED_QUESTION_IDS = new Set([
  "THINK_003",
  "THINK_008",
  "THINK_008_REPLACEMENT",
  "THINK_008_FINAL",
  "THINK_009",
  "ANALYSE_004",
  "DECIDE_009",
  "DECIDE_010",
  "CREATE_001",
  "CREATE_001_VALID",
  "CREATE_007",
  "CREATE_009",
]);

export function getDefaultDemoExam(examId = "68d123abc"): ExamDetails {
  const questions: ExamQuestion[] = [];

  for (const section of (demoData as any).sections || []) {
    for (const q of (section.questions as any[]) || []) {
      if (EXCLUDED_QUESTION_IDS.has(q.question_id)) {
        continue;
      }
      const rawOptions = q.options || {};
      const options: ExamOption[] = Object.entries(rawOptions).map(([key, val]) => ({
        id: key,
        text: String(val),
      }));

      const rawAnswer = q.correct_answer;
      const answer = Array.isArray(rawAnswer) ? String(rawAnswer[0]) : String(rawAnswer ?? "A");

      questions.push({
        id: q.question_id,
        subject: getExamPartLabelFromDomain(q.section || section.section_id),
        question: q.question_corrected ?? q.question,
        options,
        marks: 2,
        cognitiveDomain: q.section || section.section_id,
        difficulty: q.difficulty || "MEDIUM",
        questionType: "MCQ",
        answer,
        explanation: typeof q.verification === "string" ? q.verification : undefined,
      });
    }
  }

  return {
    id: examId,
    title: demoData.title || "The IQ Olympiad",
    category: "Cognitive Abilities Assessment",
    grade: (demoData as any).exam?.target_classes
      ? `Classes ${(demoData as any).exam.target_classes}`
      : "Classes 7–12",
    durationMinutes: (demoData as any).exam?.duration_minutes ?? 50,
    totalMarks: (demoData as any).exam?.total_marks ?? questions.length * 2,
    passingMarks: Math.floor(((demoData as any).exam?.total_marks ?? 100) / 2),
    paperSet: 1,
    totalPaperSets: 2,
    questions,
  };
}

export function buildDemoExamDetails(
  examId: string,
  payload: {
    title: string;
    totalMarks: number;
    paperSet?: number;
    totalPaperSets?: number;
    durationMinutes?: number;
    examSource?: "demo" | "live";
    poolId?: string;
    attemptSnapshotId?: string;
    startedAt?: string;
    expiresAt?: string;
    serverNow?: string;
    savedAnswers?: Record<string, string[]>;
    questions: Array<{
      id: string;
      questionText: string;
      questionType: string;
      cognitiveDomain: string;
      difficulty: string;
      options: ExamOption[];
      marks: number;
      diagramUrl?: string | null;
      diagramAltText?: string | null;
    }>;
  }
): ExamDetails {
  const paperSet =
    typeof payload.paperSet === "number" && payload.paperSet >= 1
      ? payload.paperSet
      : 1;

  return {
    id: examId,
    title: payload.title || "The IQ Olympiad",
    category: "Cognitive Abilities Assessment",
    grade: "Classes 7–12",
    // Always 1 minute per question (50 Q → 50 min); ignore stale API duration.
    durationMinutes: Math.max(payload.questions.length, 1),
    totalMarks: payload.totalMarks,
    passingMarks: Math.floor(payload.totalMarks / 2),
    paperSet,
    totalPaperSets: payload.totalPaperSets ?? 2,
    examSource: payload.examSource === "live" ? "live" : "demo",
    poolId: payload.poolId,
    attemptSnapshotId: payload.attemptSnapshotId,
    startedAt: payload.startedAt,
    expiresAt: payload.expiresAt,
    serverNow: payload.serverNow,
    savedAnswers: payload.savedAnswers,
    questions: payload.questions.map((question) => ({
      id: question.id,
      subject: getExamPartLabelFromDomain(question.cognitiveDomain),
      question: question.questionText,
      options: question.options,
      marks: question.marks,
      cognitiveDomain: question.cognitiveDomain,
      difficulty: question.difficulty,
      questionType: question.questionType,
      diagramUrl: question.diagramUrl ?? null,
      diagramAltText: question.diagramAltText ?? null,
    })),
  };
}
