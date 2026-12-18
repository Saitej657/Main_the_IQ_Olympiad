import {
  BadRequestException,
  ConflictException,
  ForbiddenException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import { InjectModel } from '@nestjs/mongoose';
import { Model, Types } from 'mongoose';

import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import {
  buildPaginatedResult,
  type PaginatedResult,
} from '../common/dto/pagination-query.dto.js';
import { QuestionStatus } from '../common/enums/question-status.enum.js';
import { QuestionType } from '../common/enums/question-type.enum.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { CognitiveDomain } from '../common/enums/cognitive-domain.enum.js';
import {
  GeneratedExamPaper,
  GeneratedPaperStatus,
  type GeneratedExamPaperDocument,
} from '../ai-engine/schemas/generated-exam-paper.schema.js';
import { StudentsService } from '../students/students.service.js';
import type {
  CreateQuestionDto,
  DemoExamQuestionReview,
  DemoExamQuestionsResponse,
  DemoExamResultResponse,
  ListApprovedQuestionsQueryDto,
  ListQuestionsQueryDto,
  QuestionGenerationDto,
  QuestionOptionDto,
  RecordLiveExamAcknowledgementDto,
  SaveLiveExamAnswersDto,
  StoredDemoExamResultSummary,
  StudentQuestionResponse,
  SubmitDemoExamAnswersDto,
  UpdateQuestionDto,
  UpdateQuestionStatusDto,
} from './dto/questions.dto.js';
import {
  DemoExamResult,
  type DemoExamResultDocument,
} from './schemas/demo-exam-result.schema.js';
import {
  LiveExamAcknowledgement,
  type LiveExamAcknowledgementDocument,
  EXAM_ACKNOWLEDGEMENT_STATEMENTS,
} from './schemas/live-exam-acknowledgement.schema.js';
import {
  LiveExamAttemptSnapshot,
  type LiveExamAttemptSnapshotDocument,
} from './schemas/live-exam-attempt-snapshot.schema.js';
import {
  PaperPoolState,
  type PaperPoolStateDocument,
} from './schemas/paper-pool-state.schema.js';
import {
  PaperSetAssignment,
  type PaperSetAssignmentDocument,
} from './schemas/paper-set-assignment.schema.js';
import {
  QuestionVersion,
  type QuestionVersionDocument,
} from './schemas/question-version.schema.js';
import {
  Question,
  type QuestionDocument,
  type QuestionGeneration,
  type QuestionOption,
} from './schemas/question.schema.js';
import {
  buildJumbleSeed,
  jumbleOptionIds,
  jumbleQuestionIds,
} from './utils/paper-distribution.js';
import { selectedOptionsMatchCorrect } from './utils/selected-options-match.js';
import { validateQuestionAnswers } from './validators/question-content.validator.js';

const COGNITIVE_EXAM_KEY = 'cognitive-abilities';
const COGNITIVE_EXAM_TITLE = 'Cognitive abilities';

type QuestionFilter = Record<string, unknown>;

const DEMO_DOMAIN_ORDER: CognitiveDomain[] = [
  CognitiveDomain.THINK,
  CognitiveDomain.ANALYSE,
  CognitiveDomain.SOLVE,
  CognitiveDomain.DECIDE,
  CognitiveDomain.CREATE,
];

const ALLOWED_STATUS_TRANSITIONS: Record<QuestionStatus, QuestionStatus[]> = {
  [QuestionStatus.DRAFT]: [QuestionStatus.APPROVED, QuestionStatus.REJECTED],
  [QuestionStatus.APPROVED]: [QuestionStatus.ARCHIVED],
  [QuestionStatus.REJECTED]: [QuestionStatus.DRAFT],
  [QuestionStatus.ARCHIVED]: [],
};

const EDITABLE_STATUSES: QuestionStatus[] = [
  QuestionStatus.DRAFT,
  QuestionStatus.REJECTED,
];

@Injectable()
export class QuestionsService {
  private static readonly POOL_CACHE_TTL_MS = 30_000;
  private static readonly QUESTION_CACHE_TTL_MS = 30_000;

  private activePoolCache:
    | {
        expiresAt: number;
        value: { poolId: string; papers: GeneratedExamPaperDocument[] };
      }
    | undefined;

  private readonly questionDocCache = new Map<
    string,
    { expiresAt: number; doc: Record<string, unknown> }
  >();

  constructor(
    @InjectModel(Question.name)
    private readonly questionModel: Model<QuestionDocument>,
    @InjectModel(QuestionVersion.name)
    private readonly questionVersionModel: Model<QuestionVersionDocument>,
    @InjectModel(DemoExamResult.name)
    private readonly demoExamResultModel: Model<DemoExamResultDocument>,
    @InjectModel(GeneratedExamPaper.name)
    private readonly generatedExamPaperModel: Model<GeneratedExamPaperDocument>,
    @InjectModel(LiveExamAttemptSnapshot.name)
    private readonly liveExamAttemptSnapshotModel: Model<LiveExamAttemptSnapshotDocument>,
    @InjectModel(PaperPoolState.name)
    private readonly paperPoolStateModel: Model<PaperPoolStateDocument>,
    @InjectModel(PaperSetAssignment.name)
    private readonly paperSetAssignmentModel: Model<PaperSetAssignmentDocument>,
    private readonly studentsService: StudentsService,
    @InjectModel(LiveExamAcknowledgement.name)
    private readonly liveExamAcknowledgementModel: Model<LiveExamAcknowledgementDocument>,
  ) {}

  /**
   * Called when a super admin activates an N-set live pool.
   * Resets the round-robin cursor so the next student gets set 1.
   */
  async activatePaperPoolRoundRobin(
    poolId: string,
    setCount: number,
  ): Promise<PaperPoolStateDocument> {
    if (!poolId.trim()) {
      throw new BadRequestException('poolId is required');
    }
    if (setCount < 1 || setCount > 50) {
      throw new BadRequestException('setCount must be between 1 and 50');
    }

    this.activePoolCache = undefined;
    return this.paperPoolStateModel
      .findOneAndUpdate(
        { poolId },
        {
          $set: {
            poolId,
            setCount,
            nextSetIndex: 1,
            lastAssignedSetIndex: undefined,
          },
        },
        { upsert: true, new: true, setDefaultsOnInsert: true },
      )
      .exec() as Promise<PaperPoolStateDocument>;
  }

  async create(
    user: AuthUser,
    dto: CreateQuestionDto,
  ): Promise<QuestionDocument> {
    this.assertSuperAdmin(user);
    this.assertValidContent(dto);

    return this.questionModel.create({
      questionText: dto.questionText.trim(),
      questionType: dto.questionType,
      options: this.normalizeOptions(dto.options),
      correctOptionIds: dto.correctOptionIds ?? [],
      expectedAnswer: dto.expectedAnswer?.trim(),
      evaluationCriteria: dto.evaluationCriteria?.trim(),
      cognitiveDomain: dto.cognitiveDomain,
      difficulty: dto.difficulty,
      marks: dto.marks,
      explanation: dto.explanation?.trim(),
      generation: this.normalizeGeneration(dto.generation),
      status: QuestionStatus.DRAFT,
      usageCount: 0,
    });
  }

  async list(
    user: AuthUser,
    query: ListQuestionsQueryDto,
  ): Promise<PaginatedResult<QuestionDocument>> {
    this.assertSuperAdmin(user);

    const filter: QuestionFilter = {};
    if (query.status) {
      filter.status = query.status;
    }
    if (query.cognitiveDomain) {
      filter.cognitiveDomain = query.cognitiveDomain;
    }
    if (query.difficulty) {
      filter.difficulty = query.difficulty;
    }
    if (query.questionType) {
      filter.questionType = query.questionType;
    }
    if (query.source) {
      filter['generation.source'] = query.source;
    }
    if (query.search?.trim()) {
      const pattern = new RegExp(this.escapeRegex(query.search.trim()), 'i');
      filter.$or = [{ questionText: pattern }, { explanation: pattern }];
    }

    const page = query.page ?? 1;
    const limit = query.limit ?? 20;
    const [items, total] = await Promise.all([
      this.questionModel
        .find(filter)
        .sort({ createdAt: -1 })
        .skip((page - 1) * limit)
        .limit(limit)
        .exec(),
      this.questionModel.countDocuments(filter).exec(),
    ]);

    return buildPaginatedResult(items, total, page, limit);
  }

  /**
   * Student-facing approved question list.
   * Never returns answers, explanations, or generation metadata.
   */
  async listApproved(
    query: ListApprovedQuestionsQueryDto,
  ): Promise<StudentQuestionResponse[]> {
    const filter: QuestionFilter = {
      status: QuestionStatus.APPROVED,
    };

    if (query.cognitiveDomain) {
      filter.cognitiveDomain = query.cognitiveDomain;
    }
    if (query.difficulty) {
      filter.difficulty = query.difficulty;
    }

    const questions = await this.questionModel
      .find(filter)
      .select({
        questionText: 1,
        questionType: 1,
        cognitiveDomain: 1,
        difficulty: 1,
        options: 1,
        marks: 1,
        externalId: 1,
        diagramUrl: 1,
        diagramAltText: 1,
      })
      .lean()
      .exec();

    return this.sortDemoQuestions(questions).map((question) =>
      this.toStudentQuestion(question),
    );
  }

  /**
   * One curated demo paper set (typically 50 questions: 10 × 5 sections).
   */
  async getDemoExamQuestions(
    paperSet: number = 1,
  ): Promise<DemoExamQuestionsResponse> {
    const setNumber = paperSet === 2 ? 2 : 1;
    const questions = await this.listApprovedForPaperSet(setNumber);

    if (questions.length === 0) {
      throw new NotFoundException(
        `No approved demo questions found for paper set ${setNumber}.`,
      );
    }

    const marksPerQuestion = questions[0]?.marks ?? 2;

    return {
      title: `The IQ Olympiad — Paper Set ${setNumber}`,
      paperSet: setNumber,
      totalPaperSets: 2,
      totalQuestions: questions.length,
      totalMarks: questions.reduce((sum, question) => sum + question.marks, 0),
      marksPerQuestion,
      durationMinutes: Math.max(questions.length, 1),
      examSource: 'demo',
      questions,
    };
  }

  /**
   * Assign the next round-robin paper set to a student (or return their
   * existing sticky assignment for the active distributed pool).
   * Called automatically on student account creation / login.
   */
  async assignRoundRobinSetForStudent(userId: string): Promise<{
    poolId: string;
    setIndex: number;
    aiPaperId: string;
    totalSets: number;
  }> {
    const pool = await this.loadActiveDistributedPool();
    const assignment = await this.getOrAssignRoundRobinSet(
      userId,
      pool.poolId,
      pool.papers,
    );
    return {
      poolId: pool.poolId,
      setIndex: assignment.setIndex,
      aiPaperId: assignment.aiPaperId,
      totalSets: pool.papers.length,
    };
  }

  /**
   * Update setCount on an existing auto-managed pool without resetting
   * nextSetIndex (or initialize if missing).
   */
  async syncPaperPoolSetCount(
    poolId: string,
    setCount: number,
  ): Promise<PaperPoolStateDocument> {
    return this.ensurePaperPoolState(poolId, Math.max(1, Math.floor(setCount)));
  }

  /**
   * Serve a live paper from the active multi-set pool.
   * New students get the next set via atomic round-robin (1→2→…→N→1);
   * returning students keep their sticky assignment for the pool.
   */
  async getLiveExamQuestions(
    user: AuthUser,
    examSessionId?: string,
  ): Promise<DemoExamQuestionsResponse> {
    const sessionId = examSessionId?.trim() || '';
    const pool = await this.loadActiveDistributedPool();
    const assignment = await this.getOrAssignRoundRobinSet(
      user.userId,
      pool.poolId,
      pool.papers,
    );

    const paper = pool.papers.find((item) => item.setIndex === assignment.setIndex);
    if (!paper?.questionIds?.length) {
      throw new NotFoundException(
        `Assigned paper set ${assignment.setIndex} is missing from the active pool.`,
      );
    }

    // Olympiad rule: 1 minute per question (50 Q → 50 min). Ignore stale
    // paper.durationMinutes values (e.g. 40) that previously shortened the timer.
    const durationMinutes = Math.max(paper.questionIds.length, 1);

    const snapshot = await this.stampAcknowledgementOnAttempt(
      await this.getOrCreateLiveSnapshot({
        userId: user.userId,
        poolId: pool.poolId,
        examSessionId: sessionId,
        aiPaperId: paper.aiPaperId,
        setIndex: assignment.setIndex,
        masterQuestionIds: paper.questionIds,
        durationMinutes,
      }),
      user.userId,
      sessionId,
    );

    const questions = this.sortDemoQuestions(
      await this.loadQuestionsByOrderedIds(paper.questionIds),
    );
    const studentQuestions = questions.map((question) => {
      const base = this.toStudentQuestion(question);
      return {
        ...base,
        options: [...base.options].sort((a, b) => a.id.localeCompare(b.id)),
      };
    });

    const marksPerQuestion = studentQuestions[0]?.marks ?? 2;
    const now = new Date();

    return {
      title: paper.title || 'The IQ Olympiad',
      paperSet: assignment.setIndex,
      totalPaperSets: pool.papers.length,
      totalQuestions: studentQuestions.length,
      totalMarks: studentQuestions.reduce(
        (sum, question) => sum + question.marks,
        0,
      ),
      marksPerQuestion,
      durationMinutes: Math.max(studentQuestions.length, 1),
      examSource: 'live',
      poolId: pool.poolId,
      attemptSnapshotId: snapshot._id.toString(),
      startedAt: snapshot.startedAt?.toISOString(),
      expiresAt: snapshot.expiresAt?.toISOString(),
      serverNow: now.toISOString(),
      savedAnswers: snapshot.savedAnswers ?? {},
      questions: studentQuestions,
    };
  }

  /**
   * Save the student's declaration before the exam screen opens, and copy it
   * onto any live attempt already created for this session.
   */
  async recordLiveExamAcknowledgement(
    user: AuthUser,
    dto: RecordLiveExamAcknowledgementDto,
  ): Promise<{
    examSessionId: string;
    accepted: true;
    acknowledgedAt: string;
  }> {
    const examSessionId = dto.examSessionId.trim();
    if (!examSessionId) {
      throw new BadRequestException('examSessionId is required');
    }
    if (dto.accepted !== true) {
      throw new BadRequestException(
        'You must accept the examination declaration before starting.',
      );
    }

    const now = new Date();
    const userId = new Types.ObjectId(user.userId);
    const statements = [...EXAM_ACKNOWLEDGEMENT_STATEMENTS];

    await this.liveExamAcknowledgementModel
      .findOneAndUpdate(
        { userId, examSessionId },
        {
          $set: {
            userId,
            examSessionId,
            accepted: true,
            acknowledgedAt: now,
            statements,
          },
        },
        { upsert: true, new: true },
      )
      .exec();

    await this.liveExamAttemptSnapshotModel
      .updateMany(
        { userId, examSessionId },
        {
          $set: {
            acknowledgementAccepted: true,
            acknowledgedAt: now,
            acknowledgementStatements: statements,
          },
        },
      )
      .exec();

    return {
      examSessionId,
      accepted: true,
      acknowledgedAt: now.toISOString(),
    };
  }

  /**
   * Copy a previously saved declaration onto the live attempt snapshot.
   */
  private async stampAcknowledgementOnAttempt(
    snapshot: LiveExamAttemptSnapshotDocument,
    userId: string,
    examSessionId: string,
  ): Promise<LiveExamAttemptSnapshotDocument> {
    if (!examSessionId || !this.liveExamAcknowledgementModel) {
      return snapshot;
    }

    try {
      const acknowledgement = await this.liveExamAcknowledgementModel
        .findOne({
          userId: new Types.ObjectId(userId),
          examSessionId,
          accepted: true,
        })
        .exec();
      if (!acknowledgement) {
        return snapshot;
      }

      const updated = await this.liveExamAttemptSnapshotModel
        .findByIdAndUpdate(
          snapshot._id,
          {
            $set: {
              acknowledgementAccepted: true,
              acknowledgedAt: acknowledgement.acknowledgedAt,
              acknowledgementStatements: acknowledgement.statements,
            },
          },
          { new: true },
        )
        .exec();

      if (
        updated &&
        acknowledgement.attemptSnapshotId?.toString() !== updated._id.toString()
      ) {
        acknowledgement.attemptSnapshotId = updated._id;
        await acknowledgement.save();
      }

      return updated ?? snapshot;
    } catch {
      return snapshot;
    }
  }

  /**
   * Autosave live exam answers server-side and enforce the server-side timer.
   */
  async saveLiveExamAnswers(
    user: AuthUser,
    dto: SaveLiveExamAnswersDto,
  ): Promise<{ savedCount: number; expiresAt?: string; serverNow: string }> {
    const snapshot = await this.liveExamAttemptSnapshotModel
      .findById(dto.attemptSnapshotId)
      .select({ userId: 1, submittedAt: 1, expiresAt: 1, questionOrder: 1 })
      .lean()
      .exec();

    if (!snapshot || snapshot.userId.toString() !== user.userId) {
      throw new NotFoundException('Live exam attempt not found.');
    }

    if (snapshot.submittedAt) {
      throw new BadRequestException('This exam attempt has already been submitted.');
    }

    const now = new Date();
    const graceMs = 60_000;
    if (snapshot.expiresAt && now.getTime() > snapshot.expiresAt.getTime() + graceMs) {
      throw new BadRequestException('Exam time window has expired.');
    }

    const allowedIds = new Set(snapshot.questionOrder ?? []);
    const setOps: Record<string, string[]> = {};
    const unsetOps: Record<string, ''> = {};

    for (const answer of dto.answers ?? []) {
      if (!allowedIds.has(answer.questionId)) {
        throw new BadRequestException(
          `Question ${answer.questionId} is not part of this exam attempt.`,
        );
      }
      if (answer.selectedOptionIds.length === 0) {
        unsetOps[`savedAnswers.${answer.questionId}`] = '';
      } else {
        setOps[`savedAnswers.${answer.questionId}`] = [
          ...new Set(answer.selectedOptionIds),
        ];
      }
    }

    const updateDoc: Record<string, unknown> = {};
    if (Object.keys(setOps).length > 0) {
      updateDoc.$set = setOps;
    }
    if (Object.keys(unsetOps).length > 0) {
      updateDoc.$unset = unsetOps;
    }

    if (Object.keys(updateDoc).length > 0) {
      await this.liveExamAttemptSnapshotModel
        .updateOne({ _id: snapshot._id, userId: snapshot.userId }, updateDoc)
        .exec();
    }

    return {
      savedCount: (dto.answers ?? []).length,
      expiresAt: snapshot.expiresAt?.toISOString(),
      serverNow: now.toISOString(),
    };
  }

  private async listApprovedForPaperSet(
    paperSet: number,
  ): Promise<StudentQuestionResponse[]> {
    const questions = await this.questionModel
      .find({
        status: QuestionStatus.APPROVED,
        paperSet,
      })
      .select({
        questionText: 1,
        questionType: 1,
        cognitiveDomain: 1,
        difficulty: 1,
        options: 1,
        marks: 1,
        externalId: 1,
        diagramUrl: 1,
        diagramAltText: 1,
      })
      .lean()
      .exec();

    return this.sortDemoQuestions(questions).map((question) =>
      this.toStudentQuestion(question),
    );
  }

  private async loadDemoPaperQuestions(paperSet: number) {
    const paperQuestions = await this.questionModel
      .find({ status: QuestionStatus.APPROVED, paperSet })
      .select({
        questionText: 1,
        cognitiveDomain: 1,
        difficulty: 1,
        questionType: 1,
        marks: 1,
        options: 1,
        correctOptionIds: 1,
        externalId: 1,
        diagramUrl: 1,
        diagramAltText: 1,
        explanation: 1,
      })
      .lean()
      .exec();

    if (paperQuestions.length === 0) {
      throw new NotFoundException(
        `No approved demo questions found for paper set ${paperSet}.`,
      );
    }

    return this.sortDemoQuestions(paperQuestions);
  }

  private async loadActiveDistributedPool() {
    const now = Date.now();
    if (this.activePoolCache && this.activePoolCache.expiresAt > now) {
      return this.activePoolCache.value;
    }

    const papers = await this.generatedExamPaperModel
      .find({ status: GeneratedPaperStatus.DISTRIBUTED })
      .sort({ setIndex: 1, distributedAt: -1 })
      .exec();

    const withQuestions = papers.filter((paper) => paper.questionIds?.length);
    if (withQuestions.length === 0) {
      throw new NotFoundException(
        'No question paper has been distributed for the exam yet.',
      );
    }

    const poolId =
      withQuestions.find((paper) => paper.poolId)?.poolId ||
      withQuestions[0].aiPaperId;

    // Normalize legacy single-paper distributes that lack setIndex/poolId.
    const normalized = withQuestions.map((paper, index) => {
      if (!paper.poolId) {
        paper.poolId = poolId;
      }
      if (!paper.setIndex || paper.setIndex < 1) {
        paper.setIndex = index + 1;
      }
      return paper;
    });

    normalized.sort((a, b) => (a.setIndex ?? 0) - (b.setIndex ?? 0));

    await this.ensurePaperPoolState(poolId, normalized.length);

    const value = { poolId, papers: normalized };
    this.activePoolCache = {
      expiresAt: now + QuestionsService.POOL_CACHE_TTL_MS,
      value,
    };
    return value;
  }

  private async ensurePaperPoolState(poolId: string, setCount: number) {
    const existing = await this.paperPoolStateModel.findOne({ poolId }).exec();
    if (existing) {
      if (existing.setCount !== setCount) {
        existing.setCount = setCount;
        if (existing.nextSetIndex > setCount) {
          existing.nextSetIndex = 1;
        }
        await existing.save();
      }
      return existing;
    }
    return this.activatePaperPoolRoundRobin(poolId, setCount);
  }

  /**
   * Sticky assignment: reuse history for this student+pool, otherwise
   * atomically hand out the next round-robin set and append the log.
   */
  private async getOrAssignRoundRobinSet(
    userId: string,
    poolId: string,
    papers: GeneratedExamPaperDocument[],
  ): Promise<PaperSetAssignmentDocument> {
    const userObjectId = new Types.ObjectId(userId);
    const existing = await this.paperSetAssignmentModel
      .findOne({ userId: userObjectId, poolId })
      .exec();
    if (existing) {
      return existing;
    }

    const setCount = papers.length;
    const claimed = await this.claimNextRoundRobinSet(poolId, setCount);
    const paper =
      papers.find((item) => item.setIndex === claimed) ?? papers[claimed - 1];
    if (!paper) {
      throw new NotFoundException(
        `No paper available for round-robin set ${claimed}`,
      );
    }

    try {
      return await this.paperSetAssignmentModel.create({
        userId: userObjectId,
        poolId,
        setIndex: claimed,
        aiPaperId: paper.aiPaperId,
        assignedAt: new Date(),
        assignmentMethod: 'round_robin',
      });
    } catch (error) {
      // Concurrent first-start: unique (userId, poolId) won by another request.
      const raced = await this.paperSetAssignmentModel
        .findOne({ userId: userObjectId, poolId })
        .exec();
      if (raced) {
        return raced;
      }
      throw error;
    }
  }

  /** Atomically returns the set index to assign, then advances 1→…→N→1. */
  private async claimNextRoundRobinSet(
    poolId: string,
    setCount: number,
  ): Promise<number> {
    await this.ensurePaperPoolState(poolId, setCount);

    const before = await this.paperPoolStateModel
      .findOneAndUpdate(
        { poolId },
        [
          {
            $set: {
              lastAssignedSetIndex: '$nextSetIndex',
              nextSetIndex: {
                $cond: [
                  { $gte: ['$nextSetIndex', '$setCount'] },
                  1,
                  { $add: ['$nextSetIndex', 1] },
                ],
              },
            },
          },
        ],
        { returnDocument: 'before', updatePipeline: true },
      )
      .exec();

    if (!before?.nextSetIndex) {
      throw new ConflictException(
        'Could not claim the next paper set from the active pool.',
      );
    }

    return before.nextSetIndex;
  }

  private async getOrCreateLiveSnapshot(input: {
    userId: string;
    poolId: string;
    examSessionId: string;
    aiPaperId: string;
    setIndex: number;
    masterQuestionIds: string[];
    durationMinutes: number;
  }): Promise<LiveExamAttemptSnapshotDocument> {
    const userObjectId = new Types.ObjectId(input.userId);
    const now = new Date();
    const durationMs = Math.max(1, input.durationMinutes) * 60_000;

    const existing = await this.liveExamAttemptSnapshotModel
      .findOne({
        userId: userObjectId,
        poolId: input.poolId,
        examSessionId: input.examSessionId,
      })
      .exec();
    if (existing) {
      // Always give a fresh full timer when the student starts/re-enters the exam
      // (50 Q → 50 min). Do not continue from a previously stopped clock.
      const refreshed = await this.liveExamAttemptSnapshotModel
        .findOneAndUpdate(
          { _id: existing._id },
          {
            $set: {
              startedAt: now,
              expiresAt: new Date(now.getTime() + durationMs),
              savedAnswers: {},
            },
            $unset: { submittedAt: '' },
          },
          { new: true },
        )
        .exec();
      if (refreshed) {
        return refreshed;
      }
      return existing;
    }

    const seed = buildJumbleSeed(
      input.userId,
      input.poolId,
      input.examSessionId || 'default',
      input.aiPaperId,
    );
    const validIds = input.masterQuestionIds.filter((id) =>
      Types.ObjectId.isValid(id),
    );
    const orderedQuestions = this.sortDemoQuestions(
      await this.loadQuestionsByOrderedIds(validIds),
    );
    const questionOrder = orderedQuestions.map((question) =>
      question._id.toString(),
    );

    const optionOrders: Record<string, string[]> = {};
    for (const question of orderedQuestions) {
      const questionId = question._id.toString();
      optionOrders[questionId] = [...(question.options ?? [])]
        .map((option) => option.id)
        .sort((a, b) => a.localeCompare(b));
    }

    try {
      return await this.liveExamAttemptSnapshotModel.create({
        userId: userObjectId,
        poolId: input.poolId,
        examSessionId: input.examSessionId,
        aiPaperId: input.aiPaperId,
        setIndex: input.setIndex,
        seed,
        questionOrder,
        optionOrders,
        startedAt: now,
        expiresAt: new Date(now.getTime() + durationMs),
        savedAnswers: {},
      });
    } catch (error) {
      const raced = await this.liveExamAttemptSnapshotModel
        .findOne({
          userId: userObjectId,
          poolId: input.poolId,
          examSessionId: input.examSessionId,
        })
        .exec();
      if (raced) {
        return raced;
      }
      throw error;
    }
  }

  private async loadQuestionsByOrderedIds(orderedIds: string[]) {
    const ids = orderedIds.filter((id) => Types.ObjectId.isValid(id));
    const now = Date.now();
    const missingIds: string[] = [];

    for (const id of ids) {
      const cached = this.questionDocCache.get(id);
      if (!cached || cached.expiresAt <= now) {
        missingIds.push(id);
      }
    }

    if (missingIds.length > 0) {
      const fetched = await this.questionModel
        .find({
          _id: { $in: missingIds.map((id) => new Types.ObjectId(id)) },
          status: QuestionStatus.APPROVED,
        })
        .select({
          questionText: 1,
          cognitiveDomain: 1,
          difficulty: 1,
          questionType: 1,
          marks: 1,
          options: 1,
          correctOptionIds: 1,
          externalId: 1,
          diagramUrl: 1,
          diagramAltText: 1,
          explanation: 1,
        })
        .lean()
        .exec();

      const expiresAt = now + QuestionsService.QUESTION_CACHE_TTL_MS;
      for (const question of fetched) {
        this.questionDocCache.set(question._id.toString(), {
          expiresAt,
          doc: question as unknown as Record<string, unknown>,
        });
      }
    }

    type LeanExamQuestion = {
      _id: Types.ObjectId;
      questionText: string;
      cognitiveDomain: CognitiveDomain;
      difficulty: Question['difficulty'];
      questionType: QuestionType;
      marks: number;
      options: QuestionOption[];
      correctOptionIds?: string[];
      externalId?: string;
      diagramUrl?: string;
      diagramAltText?: string;
      explanation?: string;
    };

    const ordered = ids
      .map((id) => this.questionDocCache.get(id)?.doc as LeanExamQuestion | undefined)
      .filter((question): question is LeanExamQuestion => Boolean(question));

    if (ordered.length === 0) {
      throw new NotFoundException(
        'The assigned question paper has no questions available for the exam.',
      );
    }

    return ordered;
  }

  /** @deprecated Prefer loadActiveDistributedPool + per-student assignment. */
  private async loadDistributedExamQuestions() {
    const { papers } = await this.loadActiveDistributedPool();
    const paper = papers[0];
    const questions = await this.loadQuestionsByOrderedIds(paper.questionIds);
    return { paper, questions };
  }

  /**
   * Score demo/cognitive exam answers, persist student result + responses,
   * and return a review payload for the UI.
   */
  async submitDemoExam(
    user: AuthUser,
    dto: SubmitDemoExamAnswersDto,
  ): Promise<DemoExamResultResponse> {
    const answers = dto.answers ?? [];
    const submittedIds = answers.map((answer) => answer.questionId);

    if (new Set(submittedIds).size !== submittedIds.length) {
      throw new BadRequestException('Payload contains duplicate question IDs');
    }

    for (const questionId of submittedIds) {
      this.assertObjectId(questionId, 'Question');
    }

    for (const answer of answers) {
      const selected = answer.selectedOptionIds ?? [];
      if (new Set(selected).size !== selected.length) {
        throw new BadRequestException(
          'selectedOptionIds must not contain duplicates',
        );
      }
    }

    const useLivePaper = dto.examSource === 'live';
    let setNumber = dto.paperSet === 2 ? 2 : 1;
    let poolId: string | undefined;
    let aiPaperId: string | undefined;
    let jumbleSeed: string | undefined;
    let sortedPaper;

    let liveSnapshotId: Types.ObjectId | undefined;
    let serverSavedAnswers: Record<string, string[]> | undefined;

    if (useLivePaper) {
      const livePaper = await this.loadLivePaperForSubmit(user, dto);
      sortedPaper = livePaper.questions;
      setNumber = livePaper.setIndex;
      poolId = livePaper.poolId;
      aiPaperId = livePaper.aiPaperId;
      jumbleSeed = livePaper.jumbleSeed;
      liveSnapshotId = livePaper.snapshotId;
      serverSavedAnswers = livePaper.savedAnswers;

      // Enforce server-side deadline with 60s grace for network latency / auto-submit.
      if (livePaper.expiresAt) {
        const graceMs = 60_000;
        if (Date.now() > livePaper.expiresAt.getTime() + graceMs) {
          throw new BadRequestException(
            'Exam time window has expired. Submissions are no longer accepted for this attempt.',
          );
        }
      }
    } else {
      sortedPaper = await this.loadDemoPaperQuestions(setNumber);
    }

    const paperById = new Map(
      sortedPaper.map((question) => [question._id.toString(), question]),
    );

    for (const answer of answers) {
      const question = paperById.get(answer.questionId);
      if (!question) {
        throw new BadRequestException(
          `Question ${answer.questionId} is not part of the approved demo paper`,
        );
      }

      const optionIds = new Set(
        (question.options ?? []).map((option) => option.id),
      );
      const selected = answer.selectedOptionIds ?? [];
      if (selected.some((id) => !optionIds.has(id))) {
        throw new BadRequestException(
          `One or more selected option IDs are invalid for question ${answer.questionId}`,
        );
      }
    }

    const answerMap = new Map<string, string[]>(
      Object.entries(serverSavedAnswers ?? {}),
    );
    for (const answer of answers) {
      answerMap.set(answer.questionId, answer.selectedOptionIds ?? []);
    }

    let totalScore = 0;
    let totalMarks = 0;
    let attempted = 0;
    let correctAnswers = 0;
    let incorrectAnswers = 0;

    const sectionStats = new Map<
      CognitiveDomain,
      { score: number; maxScore: number; attempted: number; correct: number }
    >();

    for (const domain of DEMO_DOMAIN_ORDER) {
      sectionStats.set(domain, {
        score: 0,
        maxScore: 0,
        attempted: 0,
        correct: 0,
      });
    }

    const questionReviews: DemoExamQuestionReview[] = [];

    for (const [index, question] of sortedPaper.entries()) {
      const questionId = question._id.toString();
      const marks = question.marks;
      const domain = question.cognitiveDomain;
      const section = sectionStats.get(domain) ?? {
        score: 0,
        maxScore: 0,
        attempted: 0,
        correct: 0,
      };

      totalMarks += marks;
      section.maxScore += marks;

      const selected = answerMap.get(questionId) ?? [];
      const hasAttempt = selected.length > 0;
      const correctOptionIds = question.correctOptionIds ?? [];
      const isCorrect =
        hasAttempt &&
        selectedOptionsMatchCorrect(selected, correctOptionIds);
      let marksAwarded = 0;
      let status: DemoExamQuestionReview['status'] = 'unattempted';

      if (!hasAttempt) {
        status = 'unattempted';
      } else {
        attempted += 1;
        section.attempted += 1;
        if (isCorrect) {
          totalScore += marks;
          correctAnswers += 1;
          section.score += marks;
          section.correct += 1;
          marksAwarded = marks;
          status = 'correct';
        } else {
          incorrectAnswers += 1;
          status = 'incorrect';
        }
      }

      sectionStats.set(domain, section);

      questionReviews.push({
        questionId,
        questionNumber: index + 1,
        questionText: question.questionText,
        cognitiveDomain: domain,
        options: (question.options ?? []).map((option) => ({
          id: option.id,
          text: option.text,
        })),
        selectedOptionIds: selected,
        correctOptionIds,
        isCorrect,
        status,
        marks,
        marksAwarded,
        diagramUrl: question.diagramUrl?.trim() || undefined,
        diagramAltText: question.diagramAltText?.trim() || undefined,
        explanation: question.explanation?.trim() || undefined,
      });
    }

    const sectionScores = DEMO_DOMAIN_ORDER.map((domain) => {
      const section = sectionStats.get(domain)!;
      return {
        cognitiveDomain: domain,
        score: section.score,
        maxScore: section.maxScore,
        attempted: section.attempted,
        correct: section.correct,
      };
    });

    const submittedAt = new Date();
    let studentProfileId: Types.ObjectId | undefined;
    try {
      const profile = await this.studentsService.findByUserId(user.userId);
      studentProfileId = profile._id;
    } catch {
      // Profile may not exist yet — still store against userId.
    }

    const saved = await this.demoExamResultModel.create({
      userId: new Types.ObjectId(user.userId),
      studentProfileId,
      examKey: COGNITIVE_EXAM_KEY,
      examTitle: COGNITIVE_EXAM_TITLE,
      examSessionId: dto.examSessionId?.trim() || undefined,
      paperSet: setNumber,
      poolId,
      aiPaperId,
      jumbleSeed,
      totalScore,
      totalMarks,
      attempted,
      correctAnswers,
      incorrectAnswers,
      unattempted: sortedPaper.length - attempted,
      sectionScores,
      questionReviews: questionReviews.map((review) => ({
        ...review,
        diagramUrl: review.diagramUrl ?? undefined,
        diagramAltText: review.diagramAltText ?? undefined,
        explanation: review.explanation ?? undefined,
      })),
      submittedAt,
    });

    if (liveSnapshotId) {
      await this.liveExamAttemptSnapshotModel
        .updateOne({ _id: liveSnapshotId }, { $set: { submittedAt } })
        .exec();
    }

    return {
      resultId: String(saved._id ?? saved.id),
      examTitle: COGNITIVE_EXAM_TITLE,
      examKey: COGNITIVE_EXAM_KEY,
      paperSet: setNumber,
      totalScore,
      totalMarks,
      attempted,
      correctAnswers,
      incorrectAnswers,
      unattempted: sortedPaper.length - attempted,
      sectionScores,
      questionReviews,
      submittedAt: submittedAt.toISOString(),
    };
  }

  private async loadLivePaperForSubmit(
    user: AuthUser,
    dto: SubmitDemoExamAnswersDto,
  ) {
    const sessionId = dto.examSessionId?.trim() || '';

    if (dto.attemptSnapshotId && Types.ObjectId.isValid(dto.attemptSnapshotId)) {
      const snapshot = await this.liveExamAttemptSnapshotModel
        .findById(dto.attemptSnapshotId)
        .exec();
      if (
        snapshot &&
        snapshot.userId.toString() === user.userId &&
        snapshot.questionOrder?.length
      ) {
        const questions = this.sortDemoQuestions(
          await this.loadQuestionsByOrderedIds(snapshot.questionOrder),
        );
        return {
          questions,
          setIndex: snapshot.setIndex,
          poolId: snapshot.poolId,
          aiPaperId: snapshot.aiPaperId,
          jumbleSeed: snapshot.seed,
          snapshotId: snapshot._id,
          expiresAt: snapshot.expiresAt,
          savedAnswers: snapshot.savedAnswers,
        };
      }
    }

    const pool = await this.loadActiveDistributedPool();
    const assignment = await this.paperSetAssignmentModel
      .findOne({
        userId: new Types.ObjectId(user.userId),
        poolId: pool.poolId,
      })
      .exec();

    if (!assignment) {
      throw new BadRequestException(
        'No live paper assignment found for this student. Start the exam first.',
      );
    }

    const snapshot = await this.liveExamAttemptSnapshotModel
      .findOne({
        userId: new Types.ObjectId(user.userId),
        poolId: pool.poolId,
        examSessionId: sessionId,
      })
      .exec();

    if (snapshot?.questionOrder?.length) {
      const questions = await this.loadQuestionsByOrderedIds(
        snapshot.questionOrder,
      );
      return {
        questions,
        setIndex: snapshot.setIndex,
        poolId: snapshot.poolId,
        aiPaperId: snapshot.aiPaperId,
        jumbleSeed: snapshot.seed,
        snapshotId: snapshot._id,
        expiresAt: snapshot.expiresAt,
        savedAnswers: snapshot.savedAnswers,
      };
    }

    const paper = pool.papers.find(
      (item) => item.setIndex === assignment.setIndex,
    );
    if (!paper?.questionIds?.length) {
      throw new NotFoundException(
        `Assigned paper set ${assignment.setIndex} is missing from the active pool.`,
      );
    }

    const questions = await this.loadQuestionsByOrderedIds(paper.questionIds);
    return {
      questions,
      setIndex: assignment.setIndex,
      poolId: pool.poolId,
      aiPaperId: assignment.aiPaperId,
      jumbleSeed: undefined,
    };
  }

  async listMyDemoExamResults(
    user: AuthUser,
  ): Promise<StoredDemoExamResultSummary[]> {
    this.assertStudent(user);

    const rows = await this.demoExamResultModel
      .find({ userId: new Types.ObjectId(user.userId) })
      .sort({ submittedAt: -1 })
      .lean()
      .exec();

    return rows.map((row) => ({
      id: row._id.toString(),
      examTitle: row.examTitle,
      examKey: row.examKey,
      paperSet: row.paperSet,
      examSessionId: row.examSessionId ?? null,
      totalScore: row.totalScore,
      totalMarks: row.totalMarks,
      attempted: row.attempted,
      correctAnswers: row.correctAnswers,
      incorrectAnswers: row.incorrectAnswers,
      unattempted: row.unattempted,
      sectionScores: row.sectionScores ?? [],
      questionReviews: (row.questionReviews ?? []).map((review) => ({
        questionId: review.questionId,
        questionNumber: review.questionNumber,
        questionText: review.questionText,
        cognitiveDomain: review.cognitiveDomain,
        options: review.options ?? [],
        selectedOptionIds: review.selectedOptionIds ?? [],
        correctOptionIds: review.correctOptionIds ?? [],
        isCorrect: review.isCorrect,
        status: review.status,
        marks: review.marks,
        marksAwarded: review.marksAwarded,
        diagramUrl: review.diagramUrl || undefined,
        diagramAltText: review.diagramAltText || undefined,
        explanation: review.explanation || undefined,
      })),
      submittedAt: new Date(row.submittedAt).toISOString(),
    }));
  }

  private assertStudent(user: AuthUser): void {
    if (!user.roles.includes(UserRole.STUDENT)) {
      throw new ForbiddenException('Only students can access exam results');
    }
  }

  async getById(user: AuthUser, questionId: string): Promise<QuestionDocument> {
    this.assertSuperAdmin(user);
    return this.findQuestion(questionId);
  }

  async update(
    user: AuthUser,
    questionId: string,
    dto: UpdateQuestionDto,
  ): Promise<QuestionDocument> {
    this.assertSuperAdmin(user);

    if (Object.keys(dto).length === 0) {
      throw new BadRequestException('At least one field must be provided');
    }

    const question = await this.findQuestion(questionId);
    if (question.status === QuestionStatus.ARCHIVED) {
      throw new BadRequestException('Archived questions cannot be edited');
    }
    if (question.status === QuestionStatus.APPROVED) {
      throw new BadRequestException(
        'Approved questions cannot be edited; archive or create a new draft via a future workflow',
      );
    }
    if (!EDITABLE_STATUSES.includes(question.status)) {
      throw new BadRequestException(
        `Questions in ${question.status} status cannot be edited`,
      );
    }

    if (dto.questionText !== undefined) {
      question.questionText = dto.questionText.trim();
    }
    if (dto.questionType !== undefined) {
      question.questionType = dto.questionType;
    }
    if (dto.options !== undefined) {
      question.options = this.normalizeOptions(dto.options);
    }
    if (dto.correctOptionIds !== undefined) {
      question.correctOptionIds = dto.correctOptionIds;
    }
    if (dto.expectedAnswer !== undefined) {
      question.expectedAnswer = dto.expectedAnswer.trim();
    }
    if (dto.evaluationCriteria !== undefined) {
      question.evaluationCriteria = dto.evaluationCriteria.trim();
    }
    if (dto.cognitiveDomain !== undefined) {
      question.cognitiveDomain = dto.cognitiveDomain;
    }
    if (dto.difficulty !== undefined) {
      question.difficulty = dto.difficulty;
    }
    if (dto.marks !== undefined) {
      question.marks = dto.marks;
    }
    if (dto.explanation !== undefined) {
      question.explanation = dto.explanation.trim();
    }
    if (dto.generation !== undefined) {
      question.generation = this.normalizeGeneration(dto.generation);
    }

    this.assertValidContent({
      questionType: question.questionType,
      options: question.options,
      correctOptionIds: question.correctOptionIds,
      expectedAnswer: question.expectedAnswer,
      evaluationCriteria: question.evaluationCriteria,
    });

    await question.save();
    return question;
  }

  async updateStatus(
    user: AuthUser,
    questionId: string,
    dto: UpdateQuestionStatusDto,
  ): Promise<QuestionDocument> {
    this.assertSuperAdmin(user);

    const question = await this.findQuestion(questionId);
    if (question.status === dto.status) {
      return question;
    }

    const allowed = ALLOWED_STATUS_TRANSITIONS[question.status] ?? [];
    if (!allowed.includes(dto.status)) {
      throw new BadRequestException(
        `Cannot transition question status from ${question.status} to ${dto.status}`,
      );
    }

    if (dto.status === QuestionStatus.APPROVED) {
      this.assertValidContent({
        questionType: question.questionType,
        options: question.options,
        correctOptionIds: question.correctOptionIds,
        expectedAnswer: question.expectedAnswer,
        evaluationCriteria: question.evaluationCriteria,
      });
      await this.createImmutableVersion(question);
    }

    question.status = dto.status;
    await question.save();
    return question;
  }

  async listVersions(
    user: AuthUser,
    questionId: string,
  ): Promise<QuestionVersionDocument[]> {
    this.assertSuperAdmin(user);
    await this.findQuestion(questionId);

    return this.questionVersionModel
      .find({ questionId })
      .sort({ version: -1 })
      .exec();
  }

  async getVersion(
    user: AuthUser,
    questionId: string,
    versionId: string,
  ): Promise<QuestionVersionDocument> {
    this.assertSuperAdmin(user);
    await this.findQuestion(questionId);
    this.assertObjectId(versionId, 'Question version');

    const version = await this.questionVersionModel.findById(versionId).exec();
    if (!version || version.questionId.toString() !== questionId) {
      throw new NotFoundException('Question version not found');
    }
    return version;
  }

  /**
   * Idempotent AI import: upsert by externalId, approve, and ensure QuestionVersion.
   * Used by AiEngineService — does not re-check SUPER_ADMIN (caller already did).
   */
  async upsertAiImportedQuestion(input: {
    externalId: string;
    questionText: string;
    questionType: QuestionType;
    options: QuestionOptionDto[];
    correctOptionIds: string[];
    cognitiveDomain: CognitiveDomain;
    difficulty: Question['difficulty'];
    marks: number;
    explanation?: string;
    diagramUrl?: string | null;
    diagramAltText?: string | null;
    generation: QuestionGenerationDto;
  }): Promise<{ question: QuestionDocument; created: boolean }> {
    this.assertValidContent({
      questionType: input.questionType,
      options: input.options,
      correctOptionIds: input.correctOptionIds,
    });

    const existing = await this.questionModel
      .findOne({ externalId: input.externalId })
      .exec();

    if (existing) {
      // Always refresh diagram fields on re-import so overwritten/legacy
      // /static/diagrams/THINK_00N.png paths can be replaced with paper-scoped URLs.
      const nextDiagramUrl = input.diagramUrl?.trim() || undefined;
      const nextDiagramAlt = input.diagramAltText?.trim() || undefined;
      const diagramChanged =
        (existing.diagramUrl || undefined) !== nextDiagramUrl ||
        (existing.diagramAltText || undefined) !== nextDiagramAlt;

      if (existing.status !== QuestionStatus.APPROVED) {
        existing.questionText = input.questionText.trim();
        existing.questionType = input.questionType;
        existing.options = this.normalizeOptions(input.options);
        existing.correctOptionIds = input.correctOptionIds;
        existing.cognitiveDomain = input.cognitiveDomain;
        existing.difficulty = input.difficulty;
        existing.marks = input.marks;
        existing.explanation = input.explanation?.trim();
        existing.diagramUrl = nextDiagramUrl;
        existing.diagramAltText = nextDiagramAlt;
        existing.generation = this.normalizeGeneration(input.generation);
        existing.status = QuestionStatus.APPROVED;
        await existing.save();
        const hasVersion = await this.questionVersionModel.exists({
          questionId: existing._id,
        });
        if (!hasVersion) {
          await this.createImmutableVersion(existing);
        }
      } else if (diagramChanged) {
        existing.diagramUrl = nextDiagramUrl;
        existing.diagramAltText = nextDiagramAlt;
        await existing.save();
      }
      return { question: existing, created: false };
    }

    const question = await this.questionModel.create({
      externalId: input.externalId,
      questionText: input.questionText.trim(),
      questionType: input.questionType,
      options: this.normalizeOptions(input.options),
      correctOptionIds: input.correctOptionIds,
      cognitiveDomain: input.cognitiveDomain,
      difficulty: input.difficulty,
      marks: input.marks,
      explanation: input.explanation?.trim(),
      diagramUrl: input.diagramUrl?.trim() || undefined,
      diagramAltText: input.diagramAltText?.trim() || undefined,
      generation: this.normalizeGeneration(input.generation),
      status: QuestionStatus.APPROVED,
      usageCount: 0,
    });
    await this.createImmutableVersion(question);
    return { question, created: true };
  }

  private async createImmutableVersion(
    question: QuestionDocument,
  ): Promise<QuestionVersionDocument> {
    const latest = await this.questionVersionModel
      .findOne({ questionId: question._id })
      .sort({ version: -1 })
      .exec();
    const nextVersion = (latest?.version ?? 0) + 1;

    try {
      return await this.questionVersionModel.create({
        questionId: question._id,
        version: nextVersion,
        questionText: question.questionText,
        questionType: question.questionType,
        options: question.options,
        correctOptionIds: question.correctOptionIds,
        expectedAnswer: question.expectedAnswer,
        evaluationCriteria: question.evaluationCriteria,
        cognitiveDomain: question.cognitiveDomain,
        difficulty: question.difficulty,
        marks: question.marks,
        explanation: question.explanation,
        generation: question.generation,
      });
    } catch (error) {
      if (
        typeof error === 'object' &&
        error !== null &&
        'code' in error &&
        (error as { code?: number }).code === 11000
      ) {
        throw new ConflictException(
          'A question version for this approval already exists',
        );
      }
      throw error;
    }
  }

  private assertValidContent(content: {
    questionType: QuestionType;
    options?: QuestionOptionDto[] | QuestionOption[];
    correctOptionIds?: string[];
    expectedAnswer?: string;
    evaluationCriteria?: string;
  }): void {
    const options = content.options ?? [];
    const correctOptionIds = content.correctOptionIds ?? [];

    if (
      content.questionType === QuestionType.MCQ ||
      content.questionType === QuestionType.MULTIPLE_SELECT
    ) {
      if (options.length < 2) {
        throw new BadRequestException(
          `${content.questionType} questions must include at least two options`,
        );
      }
    }

    if (content.questionType === QuestionType.OPEN_ENDED) {
      if (options.length > 0) {
        throw new BadRequestException(
          'OPEN_ENDED questions cannot include options',
        );
      }
      if (!content.expectedAnswer?.trim() || !content.evaluationCriteria?.trim()) {
        throw new BadRequestException(
          'OPEN_ENDED questions require expectedAnswer and evaluationCriteria',
        );
      }
    }

    const answerResult = validateQuestionAnswers({
      questionType: content.questionType,
      options,
      correctOptionIds,
    });
    if (answerResult !== true) {
      throw new BadRequestException(answerResult);
    }
  }

  private normalizeOptions(
    options: QuestionOptionDto[] | QuestionOption[] | undefined,
  ): QuestionOption[] {
    return (options ?? []).map((option) => ({
      id: option.id.trim(),
      text: option.text.trim(),
    }));
  }

  private normalizeGeneration(
    generation: QuestionGenerationDto,
  ): QuestionGeneration {
    return {
      source: generation.source,
      model: generation.model?.trim(),
      promptVersion: generation.promptVersion?.trim(),
      generatedAt: generation.generatedAt
        ? new Date(generation.generatedAt)
        : undefined,
    };
  }

  private async findQuestion(questionId: string): Promise<QuestionDocument> {
    this.assertObjectId(questionId, 'Question');
    const question = await this.questionModel.findById(questionId).exec();
    if (!question) {
      throw new NotFoundException('Question not found');
    }
    return question;
  }

  private assertSuperAdmin(user: AuthUser): void {
    if (!user.roles.includes(UserRole.SUPER_ADMIN)) {
      throw new ForbiddenException(
        'Only super admins can manage the question bank',
      );
    }
  }

  private assertObjectId(id: string, label: string): void {
    if (!Types.ObjectId.isValid(id)) {
      throw new NotFoundException(`${label} not found`);
    }
  }

  private escapeRegex(value: string): string {
    return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  private normalizeStudentDiagramUrl(
    diagramUrl?: string | null,
  ): string | null {
    const trimmed = diagramUrl?.trim();
    if (!trimmed) {
      return null;
    }

    try {
      if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
        const parsed = new URL(trimmed);
        if (parsed.pathname.includes('/static/diagrams/')) {
          const fileName = parsed.pathname.split('/').pop();
          return fileName ? `/static/diagrams/${fileName}` : parsed.pathname;
        }
        return parsed.pathname || trimmed;
      }
    } catch {
      // fall through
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

  private toStudentQuestion(question: {
    _id: Types.ObjectId;
    questionText: string;
    questionType: Question['questionType'];
    cognitiveDomain: Question['cognitiveDomain'];
    difficulty: Question['difficulty'];
    options: QuestionOption[];
    marks: number;
    diagramUrl?: string | null;
    diagramAltText?: string | null;
  }): StudentQuestionResponse {
    return {
      id: question._id.toString(),
      questionText: question.questionText,
      questionType: question.questionType,
      cognitiveDomain: question.cognitiveDomain,
      difficulty: question.difficulty,
      options: (question.options ?? []).map((option) => ({
        id: option.id,
        text: option.text,
      })),
      marks: question.marks,
      diagramUrl: this.normalizeStudentDiagramUrl(question.diagramUrl),
      diagramAltText: question.diagramAltText?.trim() || null,
    };
  }

  private sortDemoQuestions<
    T extends {
      cognitiveDomain: CognitiveDomain;
      externalId?: string | null;
    },
  >(questions: T[]): T[] {
    return [...questions].sort((a, b) => {
      const domainDiff =
        DEMO_DOMAIN_ORDER.indexOf(a.cognitiveDomain) -
        DEMO_DOMAIN_ORDER.indexOf(b.cognitiveDomain);
      if (domainDiff !== 0) {
        return domainDiff;
      }

      return (
        this.extractExternalSequence(a.externalId) -
        this.extractExternalSequence(b.externalId)
      );
    });
  }

  private extractExternalSequence(externalId?: string | null): number {
    if (!externalId) {
      return Number.MAX_SAFE_INTEGER;
    }
    const match = externalId.match(/_(\d+)/);
    return match ? Number.parseInt(match[1], 10) : Number.MAX_SAFE_INTEGER;
  }
}
