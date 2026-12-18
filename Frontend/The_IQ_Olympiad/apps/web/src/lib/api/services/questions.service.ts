import { apiRequest } from "../client";

export type StudentQuestionOption = {
  id: string;
  text: string;
};

export type StudentQuestion = {
  id: string;
  questionText: string;
  questionType: string;
  cognitiveDomain: string;
  difficulty: string;
  options: StudentQuestionOption[];
  marks: number;
  diagramUrl?: string | null;
  diagramAltText?: string | null;
};

export type DemoExamQuestionsResponse = {
  title: string;
  paperSet: number;
  totalPaperSets: number;
  totalQuestions: number;
  totalMarks: number;
  marksPerQuestion: number;
  durationMinutes?: number;
  examSource?: "demo" | "live";
  poolId?: string;
  attemptSnapshotId?: string;
  startedAt?: string;
  expiresAt?: string;
  serverNow?: string;
  savedAnswers?: Record<string, string[]>;
  questions: StudentQuestion[];
};

export type ApprovedQuestionsQuery = {
  cognitiveDomain?: string;
  difficulty?: string;
};

export type DemoExamAnswerPayload = {
  questionId: string;
  selectedOptionIds: string[];
};

export type DemoExamSubmitPayload = {
  paperSet?: number;
  examSessionId?: string;
  examSource?: "demo" | "live";
  attemptSnapshotId?: string;
  answers: DemoExamAnswerPayload[];
};

export type DemoExamSectionScore = {
  cognitiveDomain: string;
  score: number;
  maxScore: number;
  attempted: number;
  correct: number;
};

export type DemoExamQuestionReview = {
  questionId: string;
  questionNumber: number;
  questionText: string;
  cognitiveDomain: string;
  options: StudentQuestionOption[];
  selectedOptionIds: string[];
  correctOptionIds: string[];
  isCorrect: boolean;
  status: "correct" | "incorrect" | "unattempted";
  marks: number;
  marksAwarded: number;
  diagramUrl?: string | null;
  diagramAltText?: string | null;
  explanation?: string | null;
};

export type DemoExamResult = {
  resultId?: string;
  examTitle: string;
  examKey: string;
  paperSet: number;
  totalScore: number;
  totalMarks: number;
  attempted: number;
  correctAnswers: number;
  incorrectAnswers: number;
  unattempted: number;
  sectionScores: DemoExamSectionScore[];
  questionReviews: DemoExamQuestionReview[];
  submittedAt?: string;
};

export type StoredDemoExamResultSummary = DemoExamResult & {
  id: string;
  examSessionId?: string | null;
};

export async function getLiveExamQuestions(
  token: string,
  signal?: AbortSignal,
  examSessionId?: string
): Promise<DemoExamQuestionsResponse> {
  const query = examSessionId
    ? `?examSessionId=${encodeURIComponent(examSessionId)}`
    : "";
  return apiRequest<DemoExamQuestionsResponse>(`/api/questions/live${query}`, {
    method: "GET",
    token,
    signal,
  });
}

export async function recordLiveExamAcknowledgement(
  examSessionId: string,
  token: string
): Promise<{ examSessionId: string; accepted: true; acknowledgedAt: string }> {
  return apiRequest<{
    examSessionId: string;
    accepted: true;
    acknowledgedAt: string;
  }>("/api/questions/live/acknowledgement", {
    method: "POST",
    token,
    body: {
      examSessionId,
      accepted: true,
    },
  });
}

export async function saveLiveExamAnswers(
  attemptSnapshotId: string,
  answers: DemoExamAnswerPayload[],
  token: string
): Promise<{ savedCount: number; expiresAt?: string; serverNow: string }> {
  return apiRequest<{ savedCount: number; expiresAt?: string; serverNow: string }>(
    "/api/questions/live/answers",
    {
      method: "PATCH",
      token,
      body: {
        attemptSnapshotId,
        answers,
      },
    }
  );
}

export async function getDemoExamQuestions(
  token: string,
  paperSet: number = 1,
  signal?: AbortSignal
): Promise<DemoExamQuestionsResponse> {
  const setNumber = paperSet === 2 ? 2 : 1;
  return apiRequest<DemoExamQuestionsResponse>(
    `/api/questions/demo?paperSet=${setNumber}`,
    {
      method: "GET",
      token,
      signal,
    }
  );
}

export async function submitDemoExamAnswers(
  answers: DemoExamAnswerPayload[],
  options: {
    signal?: AbortSignal;
    paperSet?: number;
    examSessionId?: string;
    examSource?: "demo" | "live";
    attemptSnapshotId?: string;
    token?: string | null;
  } = {}
): Promise<DemoExamResult> {
  const setNumber =
    typeof options.paperSet === "number" && options.paperSet >= 1
      ? options.paperSet
      : 1;
  return apiRequest<DemoExamResult>("/api/questions/demo/submit", {
    method: "POST",
    token: options.token,
    body: {
      paperSet: setNumber,
      examSessionId: options.examSessionId,
      examSource: options.examSource === "live" ? "live" : "demo",
      attemptSnapshotId: options.attemptSnapshotId,
      answers,
    } satisfies DemoExamSubmitPayload,
    signal: options.signal,
  });
}

export async function getMyDemoExamResults(
  token: string,
  signal?: AbortSignal
): Promise<StoredDemoExamResultSummary[]> {
  return apiRequest<StoredDemoExamResultSummary[]>("/api/questions/demo/results", {
    method: "GET",
    token,
    signal,
  });
}

export async function getApprovedQuestions(
  token: string,
  query: ApprovedQuestionsQuery = {},
  signal?: AbortSignal
): Promise<StudentQuestion[]> {
  const params = new URLSearchParams();
  if (query.cognitiveDomain) {
    params.set("cognitiveDomain", query.cognitiveDomain);
  }
  if (query.difficulty) {
    params.set("difficulty", query.difficulty);
  }
  const qs = params.toString();
  return apiRequest<StudentQuestion[]>(
    `/api/questions/approved${qs ? `?${qs}` : ""}`,
    {
      method: "GET",
      token,
      signal,
    }
  );
}
