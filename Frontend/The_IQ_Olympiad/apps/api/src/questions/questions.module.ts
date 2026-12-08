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
      { name: GeneratedExamPaper.name, schema: GeneratedExamPaperSchema },
    ]),
  ],
  controllers: [QuestionsController],
  providers: [QuestionsService],
  exports: [MongooseModule, QuestionsService],
})
export class QuestionsModule {}
