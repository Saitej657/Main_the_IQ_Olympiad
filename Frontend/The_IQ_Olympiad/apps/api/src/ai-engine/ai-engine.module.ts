import { Module } from '@nestjs/common';
import { MongooseModule } from '@nestjs/mongoose';

import { MockTestsModule } from '../mock-tests/mock-tests.module.js';
import { QuestionsModule } from '../questions/questions.module.js';
import { AiEngineClient } from './ai-engine.client.js';
import { AiEngineController } from './ai-engine.controller.js';
import { AiEngineService } from './ai-engine.service.js';
import {
  GeneratedExamPaper,
  GeneratedExamPaperSchema,
} from './schemas/generated-exam-paper.schema.js';

@Module({
  imports: [
    QuestionsModule,
    MockTestsModule,
    MongooseModule.forFeature([
      { name: GeneratedExamPaper.name, schema: GeneratedExamPaperSchema },
    ]),
  ],
  controllers: [AiEngineController],
  providers: [AiEngineClient, AiEngineService],
  exports: [AiEngineClient, AiEngineService],
})
export class AiEngineModule {}
