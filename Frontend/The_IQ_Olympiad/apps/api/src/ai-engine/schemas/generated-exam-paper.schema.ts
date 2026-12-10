import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument } from 'mongoose';

export enum GeneratedPaperStatus {
  GENERATED = 'generated',
  DISTRIBUTED = 'distributed',
}

export const GENERATED_PAPER_STATUSES = Object.values(GeneratedPaperStatus);

export type GeneratedExamPaperDocument = HydratedDocument<GeneratedExamPaper>;

/**
 * Product record of an AI question paper.
 * Generation stores the paper id and metadata.
 * Distribute copies its questions into the student exam.
 *
 * Multiple papers may share one poolId and status=distributed so students
 * are assigned across a small fixed set (default 5) instead of one global paper.
 */
@Schema({
  timestamps: true,
  collection: 'generated_exam_papers',
})
export class GeneratedExamPaper {
  @Prop({ required: true, trim: true, unique: true, index: true })
  aiPaperId: string;

  @Prop({ required: true, trim: true, maxlength: 200 })
  title: string;

  @Prop({ required: true, min: 1 })
  totalQuestions: number;

  @Prop({ required: true, min: 0 })
  totalMarks: number;

  @Prop({ required: true, min: 1 })
  durationMinutes: number;

  @Prop({ type: Object, default: {} })
  sectionCounts: Record<string, number>;

  @Prop({ trim: true, maxlength: 40 })
  validationStatus?: string;

  @Prop({
    type: String,
    enum: GENERATED_PAPER_STATUSES,
    required: true,
    default: GeneratedPaperStatus.GENERATED,
    index: true,
  })
  status: GeneratedPaperStatus;

  /**
   * Shared id for the active multi-set distribution pool.
   * All currently distributed papers for one exam event share this value.
   */
  @Prop({ trim: true, maxlength: 80, index: true })
  poolId?: string;

  /** 1-based index of this master paper inside its pool (1..N). */
  @Prop({ type: Number, min: 1, max: 50, index: true })
  setIndex?: number;

  /** Product question ids, in exam order. Filled when the paper is distributed. */
  @Prop({ type: [String], default: [] })
  questionIds: string[];

  @Prop()
  generatedAt?: Date;

  @Prop()
  distributedAt?: Date;
}

export const GeneratedExamPaperSchema =
  SchemaFactory.createForClass(GeneratedExamPaper);
