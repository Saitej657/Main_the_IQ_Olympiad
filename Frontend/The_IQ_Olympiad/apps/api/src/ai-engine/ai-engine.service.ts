import { randomUUID } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { basename, resolve } from 'node:path';

import {
  BadRequestException,
  Injectable,
  InternalServerErrorException,
  Logger,
  NotFoundException,
  type OnModuleInit,
} from '@nestjs/common';
import { InjectConnection, InjectModel } from '@nestjs/mongoose';
import type { Connection, Model } from 'mongoose';

import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { CognitiveDomain } from '../common/enums/cognitive-domain.enum.js';
import { MockTestStatus } from '../common/enums/mock-test-status.enum.js';
import { getDiagramsRoot } from '../common/utils/diagrams-path.js';
import { MockTestsService } from '../mock-tests/mock-tests.service.js';
import { QuestionsService } from '../questions/questions.service.js';
import { AiEngineClient } from './ai-engine.client.js';
import {
  DOMAIN_ORDER,
  mapAiPaperQuestions,
  type MappedAiQuestion,
} from './ai-engine.mapper.js';
import type {
  AiExportQuestion,
  AiPaperExport,
  CurrentPapersResult,
  DistributePaperDto,
  DistributePaperPoolDto,
  DistributePaperPoolResult,
  DistributePaperResult,
  GenerateAndImportDto,
  GenerateAndImportResult,
  GeneratePaperDto,
  GeneratePaperJobResult,
  GeneratePaperResult,
  ImportPaperDto,
  StoredPaperView,
} from './dto/ai-engine.dto.js';
import { FULL_PAPER_QUESTION_COUNT } from './dto/ai-engine.dto.js';
import {
  GeneratedExamPaper,
  GeneratedPaperStatus,
  type GeneratedExamPaperDocument,
} from './schemas/generated-exam-paper.schema.js';

const AUTO_POOL_ID = 'auto_pool_active';
const MAX_AUTO_POOL_SETS = 20;

const SYSTEM_AUTO_USER: AuthUser = {
  userId: 'system',
  email: 'system@iqolympiad.local',
  roles: [],
};

@Injectable()
export class AiEngineService implements OnModuleInit {
  private readonly logger = new Logger(AiEngineService.name);
  private autoDistributeInFlight: Promise<boolean> | null = null;

  constructor(
    private readonly client: AiEngineClient,
    private readonly questionsService: QuestionsService,
    private readonly mockTestsService: MockTestsService,
    @InjectModel(GeneratedExamPaper.name)
    private readonly generatedExamPaperModel: Model<GeneratedExamPaperDocument>,
    @InjectConnection()
    private readonly connection: Connection,
  ) {}

  onModuleInit(): void {
    // Best-effort auto-activation on startup if no distributed pool is active yet.
    void this.ensureActiveDistributedPool().catch((error) => {
      this.logger.warn(
        `Startup auto-distribution skipped: ${
          error instanceof Error ? error.message : String(error)
        }`,
      );
    });
  }

  getStatus() {
    return {
      aiEngineUrl: this.client.baseUrl,
      productMongoHint: 'DB name comes from Nest MONGODB_URI path (the_iq_olympiad)',
      aiMongoHint:
        'Same DB the_iq_olympiad — AI staging collections ai_papers / ai_questions',
    };
  }

  async health() {
    const ai = await this.client.health();
    return {
      nest: { status: 'ok' },
      ai,
      wiring: this.getStatus(),
    };
  }

  listPapers(limit = 50) {
    return this.client.listPapers(limit);
  }

  async getCurrentPapers(): Promise<CurrentPapersResult> {
    await this.syncRecentPapersFromDisk();

    const [latest, distributedPool, recent] = await Promise.all([
      this.generatedExamPaperModel
        .findOne()
        .sort({ generatedAt: -1, createdAt: -1 })
        .exec(),
      this.generatedExamPaperModel
        .find({ status: GeneratedPaperStatus.DISTRIBUTED })
        .sort({ setIndex: 1, distributedAt: -1 })
        .exec(),
      this.generatedExamPaperModel
        .find()
        .sort({ generatedAt: -1, createdAt: -1 })
        .limit(10)
        .exec(),
    ]);

    const poolViews = distributedPool.map((p) => this.toStoredPaperView(p));

    return {
      latest: latest ? this.toStoredPaperView(latest) : null,
      distributed: poolViews[0] ?? null,
      distributedPool: poolViews,
      recent: recent.map((p) => this.toStoredPaperView(p)),
    };
  }

  async getRecentPapers(limit = 5): Promise<StoredPaperView[]> {
    await this.syncRecentPapersFromDisk();
    const papers = await this.generatedExamPaperModel
      .find()
      .sort({ generatedAt: -1, createdAt: -1 })
      .limit(limit)
      .exec();
    return papers.map((p) => this.toStoredPaperView(p));
  }

  /**
   * Start async 50-question paper generation. Returns a job id immediately
   * so the browser can poll instead of holding a long HTTP connection.
   */
  async generateQuestionPaper(
    dto: GeneratePaperDto,
  ): Promise<GeneratePaperJobResult> {
    const title =
      dto.title?.trim() || 'The IQ Olympiad — Cognitive Assessment';
    const job = await this.client.startGeneratePaper({
      title,
      total_questions: FULL_PAPER_QUESTION_COUNT,
      grade: dto.grade,
      subject: dto.subject,
      deterministic: dto.deterministic ?? false,
    });

    return {
      jobId: job.job_id,
      status: job.status,
      message:
        job.message ||
        'Paper generation started. Keep this page open — status updates automatically.',
      paper: null,
      error: job.error ?? null,
    };
  }

  /**
   * Poll an async generation job. When the AI engine finishes, store the
   * paper in Mongo the same way the old blocking generate path did.
   */
  async getGeneratePaperJob(jobId: string): Promise<GeneratePaperJobResult> {
    const job = await this.client.getGeneratePaperJob(jobId);

    if (job.status !== 'completed' || !job.paper_id) {
      return {
        jobId: job.job_id,
        status: job.status,
        message:
          job.message ||
          (job.status === 'failed'
            ? job.error || 'Paper generation failed'
            : 'Generating question paper…'),
        paper: null,
        error: job.error ?? null,
      };
    }

    let summary: Awaited<ReturnType<AiEngineClient['getPaper']>> | null = null;
    try {
      summary = await this.client.getPaper(job.paper_id);
    } catch (error) {
      this.logger.warn(
        `Paper ${job.paper_id} was generated but summary lookup failed: ${
          error instanceof Error ? error.message : String(error)
        }`,
      );
    }

    const saved = await this.generatedExamPaperModel.findOneAndUpdate(
      { aiPaperId: job.paper_id },
      {
        aiPaperId: job.paper_id,
        title: summary?.title || job.title || 'The IQ Olympiad — Cognitive Assessment',
        totalQuestions:
          summary?.total_questions ||
          job.total_questions ||
          FULL_PAPER_QUESTION_COUNT,
        totalMarks:
          summary?.total_marks ??
          (job.total_questions || FULL_PAPER_QUESTION_COUNT) * 2,
        durationMinutes:
          summary?.duration_minutes || FULL_PAPER_QUESTION_COUNT,
        sectionCounts: summary?.section_counts ?? {},
        validationStatus:
          job.validation_status || summary?.validation_status || 'PENDING',
        status: GeneratedPaperStatus.GENERATED,
        questionIds: [],
        generatedAt: summary?.created_at
          ? new Date(summary.created_at)
          : new Date(),
      },
      { upsert: true, new: true, setDefaultsOnInsert: true },
    );

    if (!saved) {
      throw new InternalServerErrorException(
        'The question paper was generated but could not be stored.',
      );
    }

    this.logger.log(
      `Stored AI paper ${saved.aiPaperId} (${saved.totalQuestions} questions)`,
    );

    return {
      jobId: job.job_id,
      status: 'completed',
      message: 'Paper generated successfully',
      paper: {
        ...this.toStoredPaperView(saved),
        message: 'Paper generated successfully',
      },
      error: null,
    };
  }

  /**
   * Import one stored paper and publish it as a single-set live pool
   * (backward-compatible distribute).
   */
  async distributeQuestionPaper(
    user: AuthUser,
    dto: DistributePaperDto = {},
  ): Promise<DistributePaperResult> {
    const record = dto.paperId
      ? await this.generatedExamPaperModel
          .findOne({ aiPaperId: dto.paperId })
          .exec()
      : await this.generatedExamPaperModel
          .findOne()
          .sort({ updatedAt: -1 })
          .exec();

    if (!record) {
      throw new NotFoundException(
        'Generate a question paper before distributing it.',
      );
    }

    const pool = await this.distributePaperPool(user, {
      paperIds: [record.aiPaperId],
    });
    const paper = pool.papers[0];

    return {
      ...paper,
      importedCount: pool.importedCount,
      skippedCount: pool.skippedCount,
      message: 'Question paper distributed to the student exam',
    };
  }

  /**
   * Import and activate N master papers as one live multi-set pool.
   * Students are assigned across sets server-side; jumbling happens at serve time.
   */
  async distributePaperPool(
    user: AuthUser,
    dto: DistributePaperPoolDto,
  ): Promise<DistributePaperPoolResult> {
    const uniqueIds = [...new Set((dto.paperIds ?? []).map((id) => id.trim()).filter(Boolean))];
    if (uniqueIds.length === 0) {
      throw new BadRequestException('Provide at least one paperId to distribute.');
    }
    if (uniqueIds.length > 20) {
      throw new BadRequestException('A live pool may contain at most 20 paper sets.');
    }

    const records: GeneratedExamPaperDocument[] = [];
    for (const paperId of uniqueIds) {
      const record = await this.generatedExamPaperModel
        .findOne({ aiPaperId: paperId })
        .exec();
      if (!record) {
        throw new NotFoundException(
          `Stored paper ${paperId} was not found. Generate it before distributing.`,
        );
      }
      records.push(record);
    }

    let importedCount = 0;
    let skippedCount = 0;
    const importedByPaperId = new Map<string, string[]>();

    for (const record of records) {
      const imported = await this.importPaper(user, record.aiPaperId, {
        createMockTest: false,
        publishMockTest: false,
      });
      importedCount += imported.importedCount;
      skippedCount += imported.skippedCount;
      importedByPaperId.set(record.aiPaperId, imported.questionIds);
    }

    const poolId = dto.poolId?.trim() || `pool_${randomUUID().replace(/-/g, '').slice(0, 16)}`;
    const distributedAt = new Date();

    await this.generatedExamPaperModel.updateMany(
      { status: GeneratedPaperStatus.DISTRIBUTED },
      {
        $set: {
          status: GeneratedPaperStatus.GENERATED,
          poolId: null,
          setIndex: null,
        },
      },
    );

    const activated: GeneratedExamPaperDocument[] = [];
    for (let index = 0; index < records.length; index += 1) {
      const record = records[index];
      record.status = GeneratedPaperStatus.DISTRIBUTED;
      record.poolId = poolId;
      record.setIndex = index + 1;
      record.questionIds = importedByPaperId.get(record.aiPaperId) ?? [];
      record.distributedAt = distributedAt;
      await record.save();
      activated.push(record);
    }

    await this.questionsService.activatePaperPoolRoundRobin(
      poolId,
      activated.length,
    );

    this.logger.log(
      `Distributed paper pool ${poolId} with ${activated.length} sets ` +
        `(${importedCount} imported, ${skippedCount} skipped); round-robin reset to set 1`,
    );

    return {
      poolId,
      setCount: activated.length,
      papers: activated.map((paper) => this.toStoredPaperView(paper)),
      importedCount,
      skippedCount,
      message: `Activated ${activated.length}-set paper pool for the student exam`,
    };
  }

  /**
   * Ensure an active distributed paper pool exists without requiring a manual
   * Super Admin distribute click.
   *
   * - If a Super Admin manually distributed a pool (poolId !== AUTO_POOL_ID),
   *   that manual pool is respected and left untouched.
   * - Otherwise, all valid paper sets stored in MongoDB `ai_papers` (sorted
   *   oldest -> newest so set-1, set-2, set-3... stay in order) are
   *   automatically imported and activated as one round-robin pool.
   */
  async ensureActiveDistributedPool(): Promise<boolean> {
    if (this.autoDistributeInFlight) {
      return this.autoDistributeInFlight;
    }

    this.autoDistributeInFlight = this.runEnsureActiveDistributedPool().finally(
      () => {
        this.autoDistributeInFlight = null;
      },
    );
    return this.autoDistributeInFlight;
  }

  /**
   * Called automatically on student account creation / login.
   * Ensures a live pool is active and assigns the student their sticky
   * round-robin set (1 -> 2 -> ... -> N -> 1).
   */
  async autoAssignPaperForStudent(userId: string): Promise<{
    poolId: string;
    setIndex: number;
    aiPaperId: string;
    totalSets: number;
  } | null> {
    const ready = await this.ensureActiveDistributedPool();
    if (!ready) {
      return null;
    }
    const assigned =
      await this.questionsService.assignRoundRobinSetForStudent(userId);
    this.logger.log(
      `Auto-assigned paper set ${assigned.setIndex}/${assigned.totalSets} ` +
        `(${assigned.aiPaperId}) to student ${userId} (pool ${assigned.poolId})`,
    );
    return assigned;
  }

  private async runEnsureActiveDistributedPool(): Promise<boolean> {
    const activeDistributed = await this.generatedExamPaperModel
      .find({ status: GeneratedPaperStatus.DISTRIBUTED })
      .sort({ setIndex: 1 })
      .exec();

    const activeWithQuestions = activeDistributed.filter(
      (paper) => paper.questionIds?.length,
    );

    const isManualPool =
      activeWithQuestions.length > 0 &&
      activeWithQuestions.some(
        (paper) => paper.poolId && paper.poolId !== AUTO_POOL_ID,
      );

    // Respect explicit Super Admin manual distribution.
    if (isManualPool) {
      return true;
    }

    const dbPapers = await this.loadValidAiPapersFromDb();
    if (dbPapers.length === 0) {
      return activeWithQuestions.length > 0;
    }

    // If auto pool already matches the exact stored DB paper sets, nothing to do.
    const activeIds = new Set(activeWithQuestions.map((p) => p.aiPaperId));
    const dbIds = dbPapers.map((p) => p.paper_id);
    if (
      activeWithQuestions.length === dbIds.length &&
      dbIds.every((id) => activeIds.has(id))
    ) {
      return true;
    }

    const isExpandingExistingAutoPool = activeWithQuestions.length > 0;
    const distributedAt = new Date();
    const activated: GeneratedExamPaperDocument[] = [];
    let importedTotal = 0;

    for (let index = 0; index < dbPapers.length; index += 1) {
      const src = dbPapers[index];
      const existing = await this.generatedExamPaperModel
        .findOne({ aiPaperId: src.paper_id })
        .exec();

      let questionIds = existing?.questionIds ?? [];
      if (questionIds.length === 0) {
        const imported = await this.importPaper(SYSTEM_AUTO_USER, src.paper_id, {
          createMockTest: false,
          publishMockTest: false,
        });
        questionIds = imported.questionIds;
        importedTotal += imported.importedCount;
      }

      if (questionIds.length === 0) {
        continue;
      }

      const saved = await this.generatedExamPaperModel
        .findOneAndUpdate(
          { aiPaperId: src.paper_id },
          {
            $set: {
              title: src.title || `Set ${index + 1}`,
              totalQuestions: src.total_questions || questionIds.length,
              totalMarks: src.total_marks || questionIds.length * 2,
              durationMinutes: src.duration_minutes || 90,
              sectionCounts: src.section_counts || {},
              validationStatus: src.validation_status || 'PASSED',
              generatedAt: src.created_at ? new Date(src.created_at) : new Date(),
              status: GeneratedPaperStatus.DISTRIBUTED,
              poolId: AUTO_POOL_ID,
              setIndex: activated.length + 1,
              questionIds,
              distributedAt: existing?.distributedAt ?? distributedAt,
            },
          },
          { upsert: true, returnDocument: 'after' },
        )
        .exec();

      if (saved) {
        activated.push(saved);
      }
    }

    if (activated.length === 0) {
      return false;
    }

    if (isExpandingExistingAutoPool) {
      await this.questionsService.syncPaperPoolSetCount(
        AUTO_POOL_ID,
        activated.length,
      );
    } else {
      await this.questionsService.activatePaperPoolRoundRobin(
        AUTO_POOL_ID,
        activated.length,
      );
    }

    this.logger.log(
      `Auto-distributed ${activated.length} paper sets into ${AUTO_POOL_ID} ` +
        `(${importedTotal} newly imported questions): ` +
        activated.map((p) => `Set ${p.setIndex}=${p.title}`).join(', '),
    );
    return true;
  }

  private async loadValidAiPapersFromDb(): Promise<
    Array<{
      paper_id: string;
      title?: string;
      total_questions?: number;
      total_marks?: number;
      duration_minutes?: number;
      section_counts?: Record<string, number>;
      validation_status?: string;
      created_at?: Date | string;
    }>
  > {
    const db = this.connection.db;
    if (!db) {
      return [];
    }
    const collectionName =
      process.env.MONGODB_AI_PAPERS_COLLECTION?.trim() || 'ai_papers';
    const docs = await db
      .collection(collectionName)
      .find(
        {
          paper_id: { $type: 'string', $ne: '' },
          validation_status: { $ne: 'FAILED' },
          total_questions: { $gt: 0 },
        },
        {
          projection: {
            paper_id: 1,
            title: 1,
            total_questions: 1,
            total_marks: 1,
            duration_minutes: 1,
            section_counts: 1,
            validation_status: 1,
            created_at: 1,
          },
        },
      )
      .sort({ created_at: 1, _id: 1 })
      .limit(MAX_AUTO_POOL_SETS)
      .toArray();

    return docs as unknown as Array<{
      paper_id: string;
      title?: string;
      total_questions?: number;
      total_marks?: number;
      duration_minutes?: number;
      section_counts?: Record<string, number>;
      validation_status?: string;
      created_at?: Date | string;
    }>;
  }

  private toStoredPaperView(
    paper: GeneratedExamPaperDocument,
  ): StoredPaperView {
    const sectionCounts = paper.sectionCounts ?? {};
    const updatedAt = (paper as { updatedAt?: Date }).updatedAt;
    const createdAt = (paper as { createdAt?: Date }).createdAt;
    const generatedDate = paper.generatedAt || createdAt;
    return {
      aiPaperId: paper.aiPaperId,
      title: paper.title,
      totalQuestions: paper.totalQuestions,
      totalMarks: paper.totalMarks,
      durationMinutes: paper.durationMinutes,
      sectionCounts,
      sectionCount: Object.keys(sectionCounts).length,
      validationStatus: paper.validationStatus,
      status: paper.status,
      questionCount: paper.questionIds?.length ?? 0,
      poolId: paper.poolId ?? null,
      setIndex: paper.setIndex ?? null,
      generatedAt: generatedDate
        ? new Date(generatedDate).toISOString()
        : null,
      distributedAt: paper.distributedAt
        ? paper.distributedAt.toISOString()
        : null,
      createdAt: createdAt ? new Date(createdAt).toISOString() : null,
      updatedAt: updatedAt ? new Date(updatedAt).toISOString() : null,
    };
  }

  async generateAndImport(
    user: AuthUser,
    dto: GenerateAndImportDto,
  ): Promise<GenerateAndImportResult> {
    const generated = await this.client.generatePaper({
      title: dto.title,
      total_questions: dto.totalQuestions,
      grade: dto.grade,
      subject: dto.subject,
      deterministic: dto.deterministic ?? false,
    });

    this.logger.log(
      `AI generated paper ${generated.paper_id} (${generated.total_questions} questions)`,
    );

    return this.importPaper(user, generated.paper_id, {
      createMockTest: dto.createMockTest,
      publishMockTest: dto.publishMockTest,
    });
  }

  async importPaper(
    user: AuthUser,
    paperId: string,
    dto: ImportPaperDto = {},
  ): Promise<GenerateAndImportResult> {
    let paper: AiPaperExport;
    try {
      paper = await this.client.exportPaper(paperId);
    } catch (clientError) {
      this.logger.warn(
        `FastAPI export unreachable for ${paperId}: ${
          clientError instanceof Error ? clientError.message : String(clientError)
        }. Loading directly from disk...`,
      );
      paper = this.loadPaperFromDisk(paperId);
    }

    const mapped = mapAiPaperQuestions(paper, this.client.baseUrl);

    let importedCount = 0;
    let skippedCount = 0;
    const questionIds: string[] = [];
    const mappedByExternal = new Map<string, MappedAiQuestion>();

    for (const item of mapped) {
      mappedByExternal.set(item.externalId, item);
      const { question, created } =
        await this.questionsService.upsertAiImportedQuestion({
          externalId: item.externalId,
          questionText: item.questionText,
          questionType: item.questionType,
          options: item.options,
          correctOptionIds: item.correctOptionIds,
          cognitiveDomain: item.cognitiveDomain,
          difficulty: item.difficulty,
          marks: item.marks,
          explanation: item.explanation,
          diagramUrl: item.diagramUrl,
          diagramAltText: item.diagramAltText,
          generation: item.generation,
        });
      questionIds.push(question.id);
      if (created) {
        importedCount += 1;
      } else {
        skippedCount += 1;
      }
    }

    const createMockTest = dto.createMockTest !== false;
    const publishMockTest = dto.publishMockTest !== false;

    let mockTestId: string | undefined;
    let mockTestStatus: string | undefined;

    if (createMockTest && questionIds.length > 0) {
      const mock = await this.buildAndCreateMockTest(
        user,
        paper,
        questionIds,
        mappedByExternal,
        publishMockTest,
      );
      mockTestId = mock.id;
      mockTestStatus = mock.status;
    }

    return {
      aiPaperId: paper.paper_id,
      title: paper.title,
      validationStatus: paper.validation_status,
      importedCount,
      skippedCount,
      questionIds,
      mockTestId,
      mockTestStatus,
    };
  }

  private async buildAndCreateMockTest(
    user: AuthUser,
    paper: {
      title: string;
      duration_minutes: number;
      total_marks: number;
      total_questions: number;
      target_audience?: string;
    },
    questionIds: string[],
    mappedByExternal: Map<string, MappedAiQuestion>,
    publish: boolean,
  ) {
    // Prefer AI q_number order via mapped list sorted by order
    const mappedList = [...mappedByExternal.values()].sort(
      (a, b) => a.order - b.order,
    );

    // questionIds were pushed in mapped iteration order (same as mapAiPaperQuestions)
    const questionsPayload = questionIds.map((questionId, index) => {
      const mapped = mappedList[index];
      return {
        questionId,
        marks: mapped?.marks ?? 2,
        order: index + 1,
      };
    });

    const sectionBuckets = new Map<
      CognitiveDomain,
      { count: number; marks: number }
    >();
    for (const domain of DOMAIN_ORDER) {
      sectionBuckets.set(domain, { count: 0, marks: 0 });
    }
    for (let i = 0; i < questionIds.length; i += 1) {
      const mapped = mappedList[i];
      if (!mapped) continue;
      const bucket = sectionBuckets.get(mapped.cognitiveDomain)!;
      bucket.count += 1;
      bucket.marks += mapped.marks;
    }

    const sections = DOMAIN_ORDER.filter(
      (domain) => (sectionBuckets.get(domain)?.count ?? 0) > 0,
    ).map((domain) => {
      const bucket = sectionBuckets.get(domain)!;
      return {
        cognitiveDomain: domain,
        title: domain.charAt(0) + domain.slice(1).toLowerCase(),
        instructions: `${domain} section`,
        marks: bucket.marks,
        questionCount: bucket.count,
      };
    });

    const totalMarks = questionsPayload.reduce((sum, q) => sum + q.marks, 0);

    const mockTest = await this.mockTestsService.create(user, {
      title: paper.title || 'AI Generated Mock Test',
      description: `Imported from AI paper. Audience: ${paper.target_audience ?? 'Classes 7–12'}`,
      durationMinutes: paper.duration_minutes || Math.max(questionIds.length, 1),
      totalMarks,
      totalQuestions: questionIds.length,
      sections,
      questions: questionsPayload,
    });

    if (publish) {
      return this.mockTestsService.updateStatus(user, mockTest.id, {
        status: MockTestStatus.PUBLISHED,
      });
    }

    return mockTest;
  }

  private loadPaperFromDisk(paperId: string): AiPaperExport {
    const diagramsDir = getDiagramsRoot();
    const outputPapersDir = resolve(diagramsDir, '..');
    const jsonPath = resolve(outputPapersDir, `paper_${paperId}.json`);

    if (!existsSync(jsonPath)) {
      throw new NotFoundException(
        `Paper file paper_${paperId}.json not found at ${jsonPath}`,
      );
    }

    const raw = readFileSync(jsonPath, 'utf8');
    const parsed = JSON.parse(raw);
    const questions: AiExportQuestion[] = (parsed.questions || []).map(
      (q: Record<string, unknown>, idx: number) => {
        let diagramUrl: string | null = null;
        const diagram = q.diagram as { file_path?: string; description?: string; alt_text?: string } | undefined;
        if (diagram?.file_path) {
          diagramUrl = `/static/diagrams/${basename(diagram.file_path)}`;
        }
        const generation = q.generation as { generator_model?: string } | undefined;
        return {
          question_id: (q.question_id as string) || `${paperId}_Q${idx + 1}`,
          q_number: (q.q_number as number) || idx + 1,
          section: (q.section as string) || 'THINK',
          cognitive_skill: (q.cognitive_skill as string) || '',
          difficulty: (q.difficulty as string) || 'medium',
          question: (q.question as string) || '',
          options: (q.options as Record<string, string>) || {},
          correct_answer: (q.correct_answer as string) || '',
          verification: (q.verification as string) || '',
          topic: (q.topic as string) || 'General Cognitive Reasoning',
          marks: (q.marks as number) || 2,
          diagram_required: Boolean(q.diagram_required),
          diagram_url: diagramUrl,
          diagram_description: diagram?.description || '',
          diagram_alt_text: diagram?.alt_text || '',
          generator_model: generation?.generator_model || '',
        };
      },
    );

    return {
      paper_id: parsed.paper_id,
      title: parsed.title,
      target_audience: parsed.target_audience || 'Classes 7–12',
      total_questions: parsed.total_questions || questions.length,
      total_marks: parsed.total_marks || questions.length * 2,
      duration_minutes: parsed.duration_minutes || 90,
      marks_per_question: parsed.marks_per_question || 2,
      section_counts: parsed.section_counts || {},
      validation_status: parsed.validation_status || 'PASSED',
      created_at: parsed.created_at || null,
      questions,
    };
  }

  private async syncRecentPapersFromDisk(limit = 10): Promise<void> {
    try {
      const diagramsDir = getDiagramsRoot();
      const outputPapersDir = resolve(diagramsDir, '..');
      if (!existsSync(outputPapersDir)) return;

      const files = readdirSync(outputPapersDir).filter(
        (f) =>
          f.startsWith('paper_') &&
          f.endsWith('.json') &&
          !f.includes('_FAILED'),
      );
      if (files.length === 0) return;

      const fileStats = files
        .map((file) => {
          const full = resolve(outputPapersDir, file);
          return { file, full, stat: statSync(full) };
        })
        .sort((a, b) => b.stat.mtimeMs - a.stat.mtimeMs)
        .slice(0, limit);

      for (const { file, full, stat } of fileStats) {
        const paperId = file.replace(/^paper_/, '').replace(/\.json$/, '');
        const raw = readFileSync(full, 'utf8');
        const parsed = JSON.parse(raw);
        const generatedAt = parsed.created_at
          ? new Date(parsed.created_at)
          : new Date(stat.mtimeMs);

        await this.generatedExamPaperModel
          .findOneAndUpdate(
            { aiPaperId: paperId },
            {
              $set: {
                generatedAt,
                title: parsed.title || 'The IQ Olympiad — Cognitive Assessment',
                totalQuestions: parsed.total_questions || 50,
                totalMarks: parsed.total_marks || 100,
                durationMinutes: parsed.duration_minutes || 90,
                sectionCounts: parsed.section_counts || {},
                validationStatus: parsed.validation_status || 'PASSED',
              },
              $setOnInsert: {
                aiPaperId: paperId,
                status: GeneratedPaperStatus.GENERATED,
                questionIds: [],
              },
            },
            { upsert: true },
          )
          .exec();
      }
    } catch {
      // Best-effort disk sync
    }
  }
}


