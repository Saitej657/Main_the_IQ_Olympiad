import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
  Query,
} from '@nestjs/common';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import {
  CreateQuestionDto,
  DemoExamQueryDto,
  ListApprovedQuestionsQueryDto,
  ListQuestionsQueryDto,
  LiveExamQueryDto,
  RecordLiveExamAcknowledgementDto,
  SaveLiveExamAnswersDto,
  SubmitDemoExamAnswersDto,
  UpdateQuestionDto,
  UpdateQuestionStatusDto,
} from './dto/questions.dto.js';
import { QuestionsService } from './questions.service.js';

@Controller('questions')
export class QuestionsController {
  constructor(private readonly questionsService: QuestionsService) {}

  @Roles(UserRole.SUPER_ADMIN)
  @Post()
  create(@CurrentUser() user: AuthUser, @Body() dto: CreateQuestionDto) {
    return this.questionsService.create(user, dto);
  }

  /**
   * Admin question bank list (full documents, including answers).
   * Remains SUPER_ADMIN-only so student-safe routes can coexist.
   */
  @Roles(UserRole.SUPER_ADMIN)
  @Get()
  list(@CurrentUser() user: AuthUser, @Query() query: ListQuestionsQueryDto) {
    return this.questionsService.list(user, query);
  }

  /**
   * Student-facing approved questions (no answers / explanations / generation).
   * Optional filters: cognitiveDomain, difficulty.
   */
  @Roles(UserRole.STUDENT, UserRole.SUPER_ADMIN)
  @Get('approved')
  listApproved(@Query() query: ListApprovedQuestionsQueryDto) {
    return this.questionsService.listApproved(query);
  }

  /**
   * One demo paper set (50 questions): ?paperSet=1|2 (default 1).
   */
  @Roles(UserRole.STUDENT, UserRole.SUPER_ADMIN)
  @Get('demo')
  getDemoExamQuestions(@Query() query: DemoExamQueryDto) {
    return this.questionsService.getDemoExamQuestions(query.paperSet ?? 1);
  }

  /**
   * Live multi-set pool: assigns the next paper set round-robin
   * (sticky per student) and returns that student's frozen paper.
   */
  @Roles(UserRole.STUDENT, UserRole.SUPER_ADMIN)
  @Get('live')
  getLiveExamQuestions(
    @CurrentUser() user: AuthUser,
    @Query() query: LiveExamQueryDto,
  ) {
    return this.questionsService.getLiveExamQuestions(
      user,
      query.examSessionId,
    );
  }

  /**
   * Records the student's pre-exam declaration against this exam session.
   * Copied onto the live attempt when the exam screen loads.
   */
  @Roles(UserRole.STUDENT)
  @Post('live/acknowledgement')
  recordLiveExamAcknowledgement(
    @CurrentUser() user: AuthUser,
    @Body() dto: RecordLiveExamAcknowledgementDto,
  ) {
    return this.questionsService.recordLiveExamAcknowledgement(user, dto);
  }

  /**
   * Autosave live exam answers server-side so progress survives device/browser switches.
   */
  @Roles(UserRole.STUDENT)
  @Patch('live/answers')
  saveLiveExamAnswers(
    @CurrentUser() user: AuthUser,
    @Body() dto: SaveLiveExamAnswersDto,
  ) {
    return this.questionsService.saveLiveExamAnswers(user, dto);
  }

  /**
   * Score cognitive exam answers, store student result + responses, return review.
   */
  @Roles(UserRole.STUDENT)
  @Post('demo/submit')
  submitDemoExam(
    @CurrentUser() user: AuthUser,
    @Body() dto: SubmitDemoExamAnswersDto,
  ) {
    return this.questionsService.submitDemoExam(user, dto);
  }

  /** List stored cognitive exam results for the logged-in student. */
  @Roles(UserRole.STUDENT)
  @Get('demo/results')
  listMyDemoExamResults(@CurrentUser() user: AuthUser) {
    return this.questionsService.listMyDemoExamResults(user);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Get(':id/versions')
  listVersions(@CurrentUser() user: AuthUser, @Param('id') id: string) {
    return this.questionsService.listVersions(user, id);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Get(':id/versions/:versionId')
  getVersion(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
    @Param('versionId') versionId: string,
  ) {
    return this.questionsService.getVersion(user, id, versionId);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Get(':id')
  getById(@CurrentUser() user: AuthUser, @Param('id') id: string) {
    return this.questionsService.getById(user, id);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Patch(':id')
  update(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
    @Body() dto: UpdateQuestionDto,
  ) {
    return this.questionsService.update(user, id, dto);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Patch(':id/status')
  updateStatus(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
    @Body() dto: UpdateQuestionStatusDto,
  ) {
    return this.questionsService.updateStatus(user, id, dto);
  }
}
