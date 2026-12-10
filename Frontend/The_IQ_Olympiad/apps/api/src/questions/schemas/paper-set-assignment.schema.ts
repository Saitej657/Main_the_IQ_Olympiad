import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

import { User } from '../../users/schemas/user.schema.js';

export type PaperSetAssignmentDocument = HydratedDocument<PaperSetAssignment>;

/**
 * Sticky per-student assignment within an active paper pool.
 * Also serves as the activity / history log for round-robin distribution.
 */
@Schema({
  timestamps: true,
  collection: 'paper_set_assignments',
})
export class PaperSetAssignment {
  @Prop({
    type: Types.ObjectId,
    ref: User.name,
    required: true,
    index: true,
  })
  userId: Types.ObjectId;

  @Prop({ required: true, trim: true, maxlength: 80, index: true })
  poolId: string;

  /** 1-based set index within the pool. */
  @Prop({ required: true, min: 1, max: 50, index: true })
  setIndex: number;

  @Prop({ required: true, trim: true, maxlength: 80, index: true })
  aiPaperId: string;

  @Prop({ required: true, default: () => new Date(), index: true })
  assignedAt: Date;

  /** How the set was chosen (always round_robin for this pipeline). */
  @Prop({
    required: true,
    trim: true,
    maxlength: 40,
    default: 'round_robin',
  })
  assignmentMethod: string;
}

export const PaperSetAssignmentSchema =
  SchemaFactory.createForClass(PaperSetAssignment);

PaperSetAssignmentSchema.index({ userId: 1, poolId: 1 }, { unique: true });
PaperSetAssignmentSchema.index({ poolId: 1, assignedAt: -1 });
