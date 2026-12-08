import { apiRequest } from "../client";

export type AiHealthResponse = {
  nest: { status: string };
  ai: {
    status: string;
    service: string;
    papers_on_disk: number;
    vector_store: string;
    mongodb: string;
    questions_in_db: number;
  };
  wiring: {
    aiEngineUrl: string;
    productMongoHint: string;
    aiMongoHint: string;
  };
};

export type GenerateAndImportPayload = {
  title?: string;
  totalQuestions?: number;
  grade?: number;
  subject?: string;
  deterministic?: boolean;
  createMockTest?: boolean;
  publishMockTest?: boolean;
};

export type GenerateAndImportResult = {
  aiPaperId: string;
  title: string;
  validationStatus: string;
  importedCount: number;
  skippedCount: number;
  questionIds: string[];
  mockTestId?: string;
  mockTestStatus?: string;
};

export type StoredPaper = {
  aiPaperId: string;
  title: string;
  totalQuestions: number;
  totalMarks: number;
  durationMinutes: number;
  sectionCounts: Record<string, number>;
  sectionCount: number;
  validationStatus?: string;
  status: "generated" | "distributed";
  questionCount: number;
  generatedAt?: string | null;
  distributedAt?: string | null;
  createdAt?: string | null;
  updatedAt?: string | null;
};

export type GeneratePaperResult = StoredPaper & {
  message: string;
};

export type GeneratePaperJobStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed";

export type GeneratePaperJobResult = {
  jobId: string;
  status: GeneratePaperJobStatus;
  message: string;
  paper?: GeneratePaperResult | null;
  error?: string | null;
};

export type DistributePaperResult = StoredPaper & {
  message: string;
  importedCount: number;
  skippedCount: number;
};

export type CurrentPapersResult = {
  latest: StoredPaper | null;
  distributed: StoredPaper | null;
  recent?: StoredPaper[];
};

export async function getAiHealth(
  signal?: AbortSignal
): Promise<AiHealthResponse> {
  return apiRequest<AiHealthResponse>("/api/ai/health", {
    method: "GET",
    signal,
  });
}

export async function getCurrentGeneratedPaper(
  token: string,
  signal?: AbortSignal
): Promise<CurrentPapersResult> {
  return apiRequest<CurrentPapersResult>("/api/ai/generated-paper", {
    method: "GET",
    token,
    signal,
  });
}

export async function getQuestionPapersHistory(
  token: string,
  limit = 5,
  signal?: AbortSignal
): Promise<StoredPaper[]> {
  return apiRequest<StoredPaper[]>(`/api/ai/history?limit=${limit}`, {
    method: "GET",
    token,
    signal,
  });
}

export async function startGenerateQuestionPaper(
  token: string,
  options: { deterministic?: boolean; title?: string } = {},
  signal?: AbortSignal
): Promise<GeneratePaperJobResult> {
  return apiRequest<GeneratePaperJobResult>("/api/ai/generate-paper", {
    method: "POST",
    body: {
      title: options.title ?? "The IQ Olympiad — Cognitive Assessment",
      deterministic: options.deterministic ?? false,
    },
    token,
    signal,
  });
}

export async function getGenerateQuestionPaperJob(
  token: string,
  jobId: string,
  signal?: AbortSignal
): Promise<GeneratePaperJobResult> {
  return apiRequest<GeneratePaperJobResult>(
    `/api/ai/generate-paper/jobs/${encodeURIComponent(jobId)}`,
    {
      method: "GET",
      token,
      signal,
    }
  );
}

/** Start generation and poll until completed/failed (avoids browser long-fetch drops). */
export async function generateQuestionPaper(
  token: string,
  options: { deterministic?: boolean; title?: string } = {},
  signal?: AbortSignal,
  onProgress?: (job: GeneratePaperJobResult) => void
): Promise<GeneratePaperResult> {
  const started = await startGenerateQuestionPaper(token, options, signal);
  onProgress?.(started);

  if (started.status === "completed" && started.paper) {
    return started.paper;
  }
  if (started.status === "failed") {
    throw new Error(started.error || started.message || "Paper generation failed");
  }

  const pollMs = 4000;
  let transientFailures = 0;
  for (;;) {
    if (signal?.aborted) {
      throw new DOMException("Aborted", "AbortError");
    }
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(resolve, pollMs);
      const onAbort = () => {
        clearTimeout(timer);
        reject(new DOMException("Aborted", "AbortError"));
      };
      if (signal) {
        signal.addEventListener("abort", onAbort, { once: true });
      }
    });

    try {
      const job = await getGenerateQuestionPaperJob(
        token,
        started.jobId,
        signal
      );
      transientFailures = 0;
      onProgress?.(job);

      if (job.status === "completed") {
        if (!job.paper) {
          throw new Error(
            "Paper generation completed but no paper was returned."
          );
        }
        return job.paper;
      }
      if (job.status === "failed") {
        throw new Error(job.error || job.message || "Paper generation failed");
      }
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        throw error;
      }
      // Generation may still be running on the AI engine; keep polling through
      // brief Nest/AI socket drops (ECONNRESET / Failed to fetch).
      const message =
        error instanceof Error ? error.message : String(error ?? "");
      const transient =
        /econnreset|failed to fetch|networkerror|socket hang up|unreachable|etimedout|econnrefused/i.test(
          message
        );
      if (!transient) {
        throw error;
      }
      transientFailures += 1;
      onProgress?.({
        jobId: started.jobId,
        status: "running",
        message: `Generation still running (temporary connection blip ${transientFailures}). Retrying status check…`,
        paper: null,
        error: null,
      });
      if (transientFailures > 90) {
        throw new Error(
          `Lost contact with the AI engine while generation was running (${message}). The paper may still finish — refresh history before generating again.`
        );
      }
    }
  }
}

export async function distributeQuestionPaper(
  token: string,
  paperId?: string,
  signal?: AbortSignal
): Promise<DistributePaperResult> {
  return apiRequest<DistributePaperResult>("/api/ai/distribute", {
    method: "POST",
    body: paperId ? { paperId } : {},
    token,
    signal,
  });
}

export async function generateAndImportPaper(
  payload: GenerateAndImportPayload,
  token: string,
  signal?: AbortSignal
): Promise<GenerateAndImportResult> {
  return apiRequest<GenerateAndImportResult>("/api/ai/generate-and-import", {
    method: "POST",
    body: payload,
    token,
    signal,
  });
}

export async function importAiPaper(
  paperId: string,
  token: string,
  options: { createMockTest?: boolean; publishMockTest?: boolean } = {},
  signal?: AbortSignal
): Promise<GenerateAndImportResult> {
  return apiRequest<GenerateAndImportResult>(
    `/api/ai/import/${encodeURIComponent(paperId)}`,
    {
      method: "POST",
      body: options,
      token,
      signal,
    }
  );
}
