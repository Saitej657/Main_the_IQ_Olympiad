import { CognitiveDomain } from '../common/enums/cognitive-domain.enum.js';
import { QuestionDifficulty } from '../common/enums/question-difficulty.enum.js';
import { QuestionSource } from '../common/enums/question-source.enum.js';
import { QuestionType } from '../common/enums/question-type.enum.js';
import type { AiExportQuestion, AiPaperExport } from './dto/ai-engine.dto.js';

const DOMAIN_SET = new Set<string>(Object.values(CognitiveDomain));

export type MappedAiQuestion = {
  externalId: string;
  questionText: string;
  questionType: QuestionType;
  options: Array<{ id: string; text: string }>;
  correctOptionIds: string[];
  cognitiveDomain: CognitiveDomain;
  difficulty: QuestionDifficulty;
  marks: number;
  explanation?: string;
  diagramUrl?: string | null;
  diagramAltText?: string | null;
  generation: {
    source: QuestionSource;
    model?: string;
    promptVersion?: string;
    generatedAt: string;
  };
  order: number;
};

function clip(value: string, max: number): string {
  const trimmed = value.trim();
  if (trimmed.length <= max) {
    return trimmed;
  }
  return `${trimmed.slice(0, max - 1)}…`;
}

function mapDifficulty(raw: string): QuestionDifficulty {
  switch ((raw || '').toLowerCase()) {
    case 'easy':
      return QuestionDifficulty.EASY;
    case 'hard':
      return QuestionDifficulty.HARD;
    default:
      return QuestionDifficulty.MEDIUM;
  }
}

function mapDomain(raw: string): CognitiveDomain {
  const key = (raw || '').toUpperCase();
  if (DOMAIN_SET.has(key)) {
    return key as CognitiveDomain;
  }
  return CognitiveDomain.THINK;
}

/**
 * Keep diagram paths Nest-relative so the product API serves files from
 * DIAGRAMS_DIR (/static/diagrams/...). Absolute AI-engine URLs break when
 * FastAPI is down or students are on another host.
 */
function productDiagramUrl(
  diagramUrl: string | null | undefined,
  _aiBaseUrl: string,
): string | null {
  if (!diagramUrl) {
    return null;
  }

  const trimmed = diagramUrl.trim();
  if (!trimmed) {
    return null;
  }

  try {
    if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
      const parsed = new URL(trimmed);
      const path = parsed.pathname || '';
      if (path.includes('/static/diagrams/')) {
        const fileName = path.split('/').pop();
        return fileName ? `/static/diagrams/${fileName}` : path;
      }
      return path || trimmed;
    }
  } catch {
    // fall through to relative handling
  }

  if (trimmed.includes('/static/diagrams/')) {
    const fileName = trimmed.split('/').pop();
    return fileName ? `/static/diagrams/${fileName}` : trimmed;
  }

  if (trimmed.startsWith('/')) {
    return trimmed;
  }

  return `/static/diagrams/${trimmed}`;
}

/**
 * Map one Python CanonicalQuestion export into Nest CreateQuestion-compatible fields.
 */
export function mapAiQuestionToNest(
  question: AiExportQuestion,
  aiBaseUrl: string,
): MappedAiQuestion {
  const options = Object.entries(question.options ?? {})
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([id, text]) => ({
      id: clip(String(id), 40),
      text: clip(String(text ?? ''), 1000) || '(empty)',
    }));

  const correct = String(question.correct_answer || '')
    .trim()
    .toUpperCase();
  const correctOptionIds = options.some((option) => option.id === correct)
    ? [correct]
    : options[0]
      ? [options[0].id]
      : [];

  const diagramUrl = productDiagramUrl(question.diagram_url, aiBaseUrl);
  const questionText = clip(question.question || '', 5000);

  return {
    externalId: clip(question.question_id, 80),
    questionText,
    questionType: QuestionType.MCQ,
    options,
    correctOptionIds,
    cognitiveDomain: mapDomain(question.section),
    difficulty: mapDifficulty(question.difficulty),
    marks: Math.min(100, Math.max(1, Number(question.marks) || 2)),
    explanation: question.verification
      ? clip(question.verification, 5000)
      : undefined,
    diagramUrl,
    diagramAltText: question.diagram_alt_text
      ? clip(question.diagram_alt_text, 500)
      : question.diagram_description
        ? clip(question.diagram_description, 500)
        : null,
    generation: {
      source: QuestionSource.AI,
      model: question.generator_model
        ? clip(question.generator_model, 120)
        : 'examiq-pipeline',
      promptVersion: 'ai-engine-v1',
      generatedAt: new Date().toISOString(),
    },
    order: question.q_number || 0,
  };
}

export function mapAiPaperQuestions(
  paper: AiPaperExport,
  aiBaseUrl: string,
): MappedAiQuestion[] {
  return (paper.questions ?? []).map((question) =>
    mapAiQuestionToNest(question, aiBaseUrl),
  );
}

export const DOMAIN_ORDER: CognitiveDomain[] = [
  CognitiveDomain.THINK,
  CognitiveDomain.ANALYSE,
  CognitiveDomain.SOLVE,
  CognitiveDomain.DECIDE,
  CognitiveDomain.CREATE,
];
