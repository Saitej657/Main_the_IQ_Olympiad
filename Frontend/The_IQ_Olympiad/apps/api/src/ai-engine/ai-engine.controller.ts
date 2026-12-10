import { Body, Controller, Get, Param, Post, Query } from '@nestjs/common';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Public } from '../common/decorators/public.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { AiEngineService } from './ai-engine.service.js';
import {
  DistributePaperDto,
  DistributePaperPoolDto,
  GenerateAndImportDto,
  GeneratePaperDto,
  ImportPaperDto,
} from './dto/ai-engine.dto.js';

@Controller('ai')
export class AiEngineController {
  constructor(private readonly aiEngineService: AiEngineService) {}

  /** Public wiring check — does not leak secrets. */
  @Public()
  @Get('health')
  health() {
    return this.aiEngineService.health();
  }

  @Public()
  @Get('status')
  status() {
    return this.aiEngineService.getStatus();
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Get('papers')
  listPapers(@Query('limit') limit?: string) {
    const parsed = limit ? Number(limit) : 50;
    return this.aiEngineService.listPapers(
      Number.isFinite(parsed) ? parsed : 50,
    );
  }

  /** Latest stored paper, paper currently on the student exam, and 5 recent papers. */
  @Roles(UserRole.SUPER_ADMIN)
  @Get('generated-paper')
  currentPaper() {
    return this.aiEngineService.getCurrentPapers();
  }

  /** 5 recent generated question papers with accurate timestamps. */
  @Roles(UserRole.SUPER_ADMIN)
  @Get('history')
  getHistory(@Query('limit') limit?: string) {
    const parsed = limit ? Number(limit) : 5;
    return this.aiEngineService.getRecentPapers(
      Number.isFinite(parsed) && parsed > 0 ? parsed : 5,
    );
  }

  /**
   * Start async generation of a 50-question paper.
   * Poll GET generate-paper/jobs/:jobId until status is completed/failed.
   */
  @Roles(UserRole.SUPER_ADMIN)
  @Post('generate-paper')
  generatePaper(
    @Body() dto: GeneratePaperDto,
  ) {
    return this.aiEngineService.generateQuestionPaper(dto);
  }

  /** Poll async paper-generation job (short request — safe for browsers). */
  @Roles(UserRole.SUPER_ADMIN)
  @Get('generate-paper/jobs/:jobId')
  getGeneratePaperJob(@Param('jobId') jobId: string) {
    return this.aiEngineService.getGeneratePaperJob(jobId);
  }

  /**
   * Copy one stored paper into the student exam (single-set pool).
   */
  @Roles(UserRole.SUPER_ADMIN)
  @Post('distribute')
  distribute(
    @CurrentUser() user: AuthUser,
    @Body() dto: DistributePaperDto,
  ) {
    return this.aiEngineService.distributeQuestionPaper(user, dto);
  }

  /**
   * Activate N master papers as one live multi-set pool (recommended: 5).
   * Students are assigned across sets server-side with per-attempt jumbling.
   */
  @Roles(UserRole.SUPER_ADMIN)
  @Post('distribute-pool')
  distributePool(
    @CurrentUser() user: AuthUser,
    @Body() dto: DistributePaperPoolDto,
  ) {
    return this.aiEngineService.distributePaperPool(user, dto);
  }

  /**
   * Generate a paper in Python, import questions into Nest product DB,
   * and optionally create + publish a mock test.
   */
  @Roles(UserRole.SUPER_ADMIN)
  @Post('generate-and-import')
  generateAndImport(
    @CurrentUser() user: AuthUser,
    @Body() dto: GenerateAndImportDto,
  ) {
    return this.aiEngineService.generateAndImport(user, dto);
  }

  /** Import an already-generated AI paper into Nest (idempotent by externalId). */
  @Roles(UserRole.SUPER_ADMIN)
  @Post('import/:paperId')
  importPaper(
    @CurrentUser() user: AuthUser,
    @Param('paperId') paperId: string,
    @Body() dto: ImportPaperDto,
  ) {
    return this.aiEngineService.importPaper(user, paperId, dto);
  }
}
