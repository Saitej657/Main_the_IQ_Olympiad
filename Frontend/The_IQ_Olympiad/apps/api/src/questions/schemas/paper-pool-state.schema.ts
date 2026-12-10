import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument } from 'mongoose';

export type PaperPoolStateDocument = HydratedDocument<PaperPoolState>;

/**
 * Atomic round-robin cursor for an active multi-set paper pool.
 * nextSetIndex is the set (1..setCount) that the next new student receives.
 */
@Schema({
  timestamps: true,
  collection: 'paper_pool_states',
})
export class PaperPoolState {
  @Prop({ required: true, trim: true, maxlength: 80, unique: true, index: true })
  poolId: string;

  /** Number of master sets currently active in this pool (supports N, not only 6). */
  @Prop({ required: true, min: 1, max: 50 })
  setCount: number;

  /** 1-based index of the next set to assign (cycles 1..setCount). */
  @Prop({ required: true, min: 1, max: 50, default: 1 })
  nextSetIndex: number;

  /** Last set that was successfully handed out (audit convenience). */
  @Prop({ type: Number, min: 1, max: 50 })
  lastAssignedSetIndex?: number;
}

export const PaperPoolStateSchema = SchemaFactory.createForClass(PaperPoolState);
