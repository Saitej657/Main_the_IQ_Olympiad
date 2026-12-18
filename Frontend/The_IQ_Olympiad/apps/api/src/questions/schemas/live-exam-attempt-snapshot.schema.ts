import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

import { User } from '../../users/schemas/user.schema.js';

export type LiveExamAttemptSnapshotDocument =
  HydratedDocument<LiveExamAttemptSnapshot>;

/**
 * Frozen per-student live paper: assigned master set + seeded jumble.
 * Reused on refresh so question/option order does not change mid-exam.
 */
@Schema({
  timestamps: true,
  collection: 'live_exam_attempt_snapshots',
})
export class LiveExamAttemptSnapshot {
  @Prop({
    type: Types.ObjectId,
    ref: User.name,
    required: true,
    index: true,
  })
  userId: Types.ObjectId;

  /** Active distribution pool id (shared across the N master papers). */
  @Prop({ required: true, trim: true, maxlength: 80, index: true })
  poolId: string;

  /** Client exam session / route id. Empty string when not provided. */
  @Prop({ required: true, trim: true, maxlength: 80, default: '', index: true })
  examSessionId: string;

  @Prop({ required: true, trim: true, maxlength: 80, index: true })
  aiPaperId: string;

  /** 1-based index within the active pool. */
  @Prop({ required: true, min: 1, max: 50 })
  setIndex: number;

  @Prop({ required: true, trim: true, maxlength: 64 })
  seed: string;

  /** Product question ids in the student's display order. */
  @Prop({ type: [String], required: true, default: [] })
  questionOrder: string[];

  /**
   * Per-question option id order as shown to the student.
   * Keys are product question ids.
   */
  @Prop({ type: Object, required: true, default: {} })
  optionOrders: Record<string, string[]>;

  /** Server-side exam attempt start timestamp. */
  @Prop({ type: Date })
  startedAt?: Date;

  /** Server-side hard deadline (`startedAt + durationMinutes`). */
  @Prop({ type: Date })
  expiresAt?: Date;

  /** Server-side autosaved answers keyed by product questionId. */
  @Prop({ type: Object, default: {} })
  savedAnswers?: Record<string, string[]>;

  /** Set when this attempt is submitted; cleared if student starts a new attempt. */
  @Prop({ type: Date })
  submittedAt?: Date;

  /** Student accepted the pre-exam acknowledgement for this attempt. */
  @Prop({ type: Boolean, default: false })
  acknowledgementAccepted?: boolean;

  /** When the student accepted the acknowledgement. */
  @Prop({ type: Date })
  acknowledgedAt?: Date;

  /** Declaration statements the student agreed to. */
  @Prop({ type: [String], default: [] })
  acknowledgementStatements?: string[];
}

export const LiveExamAttemptSnapshotSchema = SchemaFactory.createForClass(
  LiveExamAttemptSnapshot,
);

LiveExamAttemptSnapshotSchema.index(
  { userId: 1, poolId: 1, examSessionId: 1 },
  { unique: true },
);
