import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

import {
  CognitiveDomain,
  COGNITIVE_DOMAINS,
} from '../../common/enums/cognitive-domain.enum.js';
import { StudentProfile } from '../../students/schemas/student-profile.schema.js';
import { User } from '../../users/schemas/user.schema.js';

export type DemoExamResultDocument = HydratedDocument<DemoExamResult>;

@Schema({ _id: false })
export class DemoExamResultOption {
  @Prop({ required: true, trim: true, maxlength: 40 })
  id: string;

  @Prop({ required: true, trim: true, maxlength: 1000 })
  text: string;
}

export const DemoExamResultOptionSchema =
  SchemaFactory.createForClass(DemoExamResultOption);

@Schema({ _id: false })
export class DemoExamResultSectionScore {
  @Prop({ type: String, enum: COGNITIVE_DOMAINS, required: true })
  cognitiveDomain: CognitiveDomain;

  @Prop({ default: 0, min: 0 })
  score: number;

  @Prop({ required: true, min: 0 })
  maxScore: number;

  @Prop({ default: 0, min: 0 })
  attempted: number;

  @Prop({ default: 0, min: 0 })
  correct: number;
}

export const DemoExamResultSectionScoreSchema = SchemaFactory.createForClass(
  DemoExamResultSectionScore,
);

@Schema({ _id: false })
export class DemoExamResultQuestionReview {
  @Prop({ required: true, trim: true })
  questionId: string;

  @Prop({ required: true, min: 1 })
  questionNumber: number;

  @Prop({ required: true, trim: true, maxlength: 5000 })
  questionText: string;

  @Prop({ type: String, enum: COGNITIVE_DOMAINS, required: true })
  cognitiveDomain: CognitiveDomain;

  @Prop({ type: [DemoExamResultOptionSchema], default: [] })
  options: DemoExamResultOption[];

  @Prop({ type: [String], default: [] })
  selectedOptionIds: string[];

  @Prop({ type: [String], default: [] })
  correctOptionIds: string[];

  @Prop({ required: true })
  isCorrect: boolean;

  @Prop({
    type: String,
    enum: ['correct', 'incorrect', 'unattempted'],
    required: true,
  })
  status: 'correct' | 'incorrect' | 'unattempted';

  @Prop({ required: true, min: 1 })
  marks: number;

  @Prop({ default: 0, min: 0 })
  marksAwarded: number;

  @Prop({ trim: true, maxlength: 1000 })
  diagramUrl?: string;

  @Prop({ trim: true, maxlength: 500 })
  diagramAltText?: string;

  @Prop({ trim: true, maxlength: 5000 })
  explanation?: string;
}

export const DemoExamResultQuestionReviewSchema = SchemaFactory.createForClass(
  DemoExamResultQuestionReview,
);

/**
 * Stored student demo/cognitive exam attempt with full response review.
 */
@Schema({
  timestamps: true,
  collection: 'demo_exam_results',
})
export class DemoExamResult {
  @Prop({
    type: Types.ObjectId,
    ref: User.name,
    required: true,
    index: true,
  })
  userId: Types.ObjectId;

  @Prop({
    type: Types.ObjectId,
    ref: StudentProfile.name,
    index: true,
  })
  studentProfileId?: Types.ObjectId;

  @Prop({
    required: true,
    trim: true,
    maxlength: 80,
    default: 'cognitive-abilities',
    index: true,
  })
  examKey: string;

  @Prop({
    required: true,
    trim: true,
    maxlength: 200,
    default: 'Cognitive abilities',
  })
  examTitle: string;

  @Prop({ trim: true, maxlength: 80 })
  examSessionId?: string;

  /** Assigned master set index within the live pool (or demo set 1|2). */
  @Prop({ required: true, min: 1, max: 50 })
  paperSet: number;

  /** Active live pool id when examSource was live. */
  @Prop({ trim: true, maxlength: 80, index: true })
  poolId?: string;

  /** Master AI paper id assigned to this attempt. */
  @Prop({ trim: true, maxlength: 80 })
  aiPaperId?: string;

  @Prop({ trim: true, maxlength: 64 })
  jumbleSeed?: string;

  @Prop({ required: true, min: 0 })
  totalScore: number;

  @Prop({ required: true, min: 0 })
  totalMarks: number;

  @Prop({ required: true, min: 0 })
  attempted: number;

  @Prop({ required: true, min: 0 })
  correctAnswers: number;

  @Prop({ required: true, min: 0 })
  incorrectAnswers: number;

  @Prop({ required: true, min: 0 })
  unattempted: number;

  @Prop({ type: [DemoExamResultSectionScoreSchema], default: [] })
  sectionScores: DemoExamResultSectionScore[];

  @Prop({ type: [DemoExamResultQuestionReviewSchema], default: [] })
  questionReviews: DemoExamResultQuestionReview[];

  @Prop({ required: true })
  submittedAt: Date;
}

export const DemoExamResultSchema = SchemaFactory.createForClass(DemoExamResult);

DemoExamResultSchema.index({ userId: 1, submittedAt: -1 });
