import {
  ArrayMaxSize,
  ArrayMinSize,
  IsArray,
  IsBoolean,
  IsInt,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
  MinLength,
} from 'class-validator';

/** Full olympiad paper: 50 questions across the 5 cognitive sections. */
export const FULL_PAPER_QUESTION_COUNT = 50;

export class GenerateAndImportDto {
  @IsOptional()
  @IsString()
  @MinLength(1)
  @MaxLength(200)
  title?: string;

  @IsOptional()
  @IsInt()
  @Min(5)
  @Max(50)
  totalQuestions?: number;

  @IsOptional()
  @IsInt()
  @Min(7)
  @Max(12)
  grade?: number;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  subject?: string;

  /** Use offline deterministic bank (no Gemini). Good for local smoke tests. */
  @IsOptional()
  @IsBoolean()
  deterministic?: boolean;

  /** After import, compose a Nest mock test from the paper. Default true. */
  @IsOptional()
  @IsBoolean()
  createMockTest?: boolean;

  /** Publish the mock test (creates MockTestVersion). Default true. */
  @IsOptional()
  @IsBoolean()
  publishMockTest?: boolean;
}

export class ImportPaperDto {
  @IsOptional()
  @IsBoolean()
  createMockTest?: boolean;

  @IsOptional()
  @IsBoolean()
  publishMockTest?: boolean;
}

/** Generate a 50-question paper and store it. Does not publish to students. */
export class GeneratePaperDto {
  @IsOptional()
  @IsString()
  @MinLength(1)
  @MaxLength(200)
  title?: string;

  @IsOptional()
  @IsInt()
  @Min(7)
  @Max(12)
  grade?: number;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  subject?: string;

  /** Use the offline question bank (no Gemini). */
  @IsOptional()
  @IsBoolean()
  deterministic?: boolean;
}

export class DistributePaperDto {
  @IsOptional()
  @IsString()
  @MinLength(1)
  @MaxLength(80)
  paperId?: string;
}

/** Activate N master papers as one live pool (production multi-set distribution). */
export class DistributePaperPoolDto {
  @IsArray()
  @ArrayMinSize(1)
  @ArrayMaxSize(20)
  @IsString({ each: true })
  @MinLength(1, { each: true })
  @MaxLength(80, { each: true })
  paperIds: string[];

  /** Optional stable pool id. Generated when omitted. */
  @IsOptional()
  @IsString()
  @MinLength(1)
  @MaxLength(80)
  poolId?: string;
}

export type AiPaperSummary = {
  paper_id: string;
  title: string;
  target_audience: string;
  total_questions: number;
  total_marks: number;
  duration_minutes: number;
  marks_per_question: number;
  section_counts: Record<string, number>;
  validation_status: string;
  created_at?: string | null;
  has_pdf: boolean;
};

export type AiExportQuestion = {
  question_id: string;
  q_number: number;
  section: string;
  cognitive_skill?: string;
  difficulty: string;
  question: string;
  options: Record<string, string>;
  correct_answer: string;
  verification?: string;
  topic?: string;
  marks: number;
  diagram_required?: boolean;
  diagram_url?: string | null;
  diagram_description?: string;
  diagram_alt_text?: string;
  generator_model?: string;
};

export type AiPaperExport = {
  paper_id: string;
  title: string;
  target_audience: string;
  total_questions: number;
  total_marks: number;
  duration_minutes: number;
  marks_per_question: number;
  section_counts: Record<string, number>;
  validation_status: string;
  created_at?: string | null;
  questions: AiExportQuestion[];
};

export type AiGenerateResponse = {
  paper_id: string;
  title: string;
  total_questions: number;
  validation_status: string;
  student_exam_url: string;
  message?: string;
};

export type AiGenerationJobStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'failed';

export type AiGenerationJobResponse = {
  job_id: string;
  status: AiGenerationJobStatus;
  message?: string;
  paper_id?: string | null;
  title?: string | null;
  total_questions?: number | null;
  validation_status?: string | null;
  student_exam_url?: string | null;
  error?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type AiHealthResponse = {
  status: string;
  service: string;
  papers_on_disk: number;
  vector_store: string;
  mongodb: string;
  questions_in_db: number;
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

export type StoredPaperView = {
  aiPaperId: string;
  title: string;
  totalQuestions: number;
  totalMarks: number;
  durationMinutes: number;
  sectionCounts: Record<string, number>;
  sectionCount: number;
  validationStatus?: string;
  status: 'generated' | 'distributed';
  questionCount: number;
  poolId?: string | null;
  setIndex?: number | null;
  generatedAt?: string | null;
  distributedAt?: string | null;
  createdAt?: string | null;
  updatedAt?: string | null;
};

export type GeneratePaperResult = StoredPaperView & {
  message: string;
};

export type GeneratePaperJobResult = {
  jobId: string;
  status: AiGenerationJobStatus;
  message: string;
  paper?: GeneratePaperResult | null;
  error?: string | null;
};

export type DistributePaperResult = StoredPaperView & {
  message: string;
  importedCount: number;
  skippedCount: number;
};

export type DistributePaperPoolResult = {
  poolId: string;
  setCount: number;
  papers: StoredPaperView[];
  importedCount: number;
  skippedCount: number;
  message: string;
};

export type CurrentPapersResult = {
  latest: StoredPaperView | null;
  /** First / primary distributed paper (backward compatible). */
  distributed: StoredPaperView | null;
  /** Full active multi-set pool currently released to students. */
  distributedPool: StoredPaperView[];
  recent: StoredPaperView[];
};

