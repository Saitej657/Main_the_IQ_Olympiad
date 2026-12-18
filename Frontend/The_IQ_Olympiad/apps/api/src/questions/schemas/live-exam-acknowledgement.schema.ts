import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

import { User } from '../../users/schemas/user.schema.js';

export type LiveExamAcknowledgementDocument =
  HydratedDocument<LiveExamAcknowledgement>;

/** Canonical declaration shown before Start Exam and stored with the attempt. */
export const EXAM_ACKNOWLEDGEMENT_STATEMENTS = [
  'I have read and understood all the examination instructions and rules.',
  'I will not switch browser tabs, change windows, minimise the browser or exit full-screen mode during the examination.',
  'I will not access other websites, applications, mobile phones, books, notes or external resources during the examination unless expressly permitted.',
  'I understand that restricted browser activities may be recorded and reviewed under the IQ Olympiad examination integrity policy.',
  'I understand that the examination duration is 50 minutes and the timer will start automatically when I begin.',
  'I understand that I cannot return to a previous question after proceeding to the next question.',
  'I understand that my answers are saved automatically and the examination will be submitted automatically when the timer expires.',
  'I understand that once the examination is submitted, it cannot be reopened or modified.',
  'I accept responsibility for following all examination rules and maintaining the integrity of the examination.',
  'I have carefully read and understood the examination instructions. I agree to follow all examination rules and regulations and confirm that I am ready to begin the examination.',
] as const;

/**
 * Recorded when the student accepts the declaration, before the exam screen opens.
 * Copied onto the live attempt snapshot once that attempt is created.
 */
@Schema({
  timestamps: true,
  collection: 'live_exam_acknowledgements',
})
export class LiveExamAcknowledgement {
  @Prop({
    type: Types.ObjectId,
    ref: User.name,
    required: true,
    index: true,
  })
  userId: Types.ObjectId;

  /** Client exam session / route id. */
  @Prop({ required: true, trim: true, maxlength: 80 })
  examSessionId: string;

  @Prop({ required: true, default: false })
  accepted: boolean;

  @Prop({ type: Date, required: true })
  acknowledgedAt: Date;

  @Prop({ type: [String], required: true, default: [] })
  statements: string[];

  /** Linked once the live attempt snapshot exists. */
  @Prop({ type: Types.ObjectId })
  attemptSnapshotId?: Types.ObjectId;
}

export const LiveExamAcknowledgementSchema = SchemaFactory.createForClass(
  LiveExamAcknowledgement,
);

LiveExamAcknowledgementSchema.index(
  { userId: 1, examSessionId: 1 },
  { unique: true },
);
