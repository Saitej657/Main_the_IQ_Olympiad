import { Module } from '@nestjs/common';
import { MongooseModule } from '@nestjs/mongoose';

import {
  GeneratedExamPaper,
  GeneratedExamPaperSchema,
} from '../ai-engine/schemas/generated-exam-paper.schema.js';
import { StudentsModule } from '../students/students.module.js';
import { QuestionsController } from './questions.controller.js';
import { QuestionsService } from './questions.service.js';
import {
  DemoExamResult,
  DemoExamResultSchema,
} from './schemas/demo-exam-result.schema.js';
import {
  LiveExamAcknowledgement,
  LiveExamAcknowledgementSchema,
} from './schemas/live-exam-acknowledgement.schema.js';
import {
  LiveExamAttemptSnapshot,
  LiveExamAttemptSnapshotSchema,
} from './schemas/live-exam-attempt-snapshot.schema.js';
import {
  PaperPoolState,
  PaperPoolStateSchema,
} from './schemas/paper-pool-state.schema.js';
import {
  PaperSetAssignment,
  PaperSetAssignmentSchema,
} from './schemas/paper-set-assignment.schema.js';
import {
  QuestionVersion,
  QuestionVersionSchema,
} from './schemas/question-version.schema.js';
import { Question, QuestionSchema } from './schemas/question.schema.js';

@Module({
  imports: [
    StudentsModule,
    MongooseModule.forFeature([
      { name: Question.name, schema: QuestionSchema },
      { name: QuestionVersion.name, schema: QuestionVersionSchema },
      { name: DemoExamResult.name, schema: DemoExamResultSchema },
      { name: LiveExamAttemptSnapshot.name, schema: LiveExamAttemptSnapshotSchema },
      {
        name: LiveExamAcknowledgement.name,
        schema: LiveExamAcknowledgementSchema,
      },
      { name: PaperPoolState.name, schema: PaperPoolStateSchema },
      { name: PaperSetAssignment.name, schema: PaperSetAssignmentSchema },
      { name: GeneratedExamPaper.name, schema: GeneratedExamPaperSchema },
    ]),
  ],
  controllers: [QuestionsController],
  providers: [QuestionsService],
  exports: [MongooseModule, QuestionsService],
})
export class QuestionsModule {}
