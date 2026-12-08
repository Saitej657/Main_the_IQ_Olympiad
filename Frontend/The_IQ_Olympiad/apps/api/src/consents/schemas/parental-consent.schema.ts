import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, SchemaTypes, Types } from 'mongoose';

import {
  GuardianRelation,
  GUARDIAN_RELATIONS,
} from '../../common/enums/guardian-relation.enum.js';
import { StudentProfile } from '../../students/schemas/student-profile.schema.js';
import { User } from '../../users/schemas/user.schema.js';

export enum ParentalConsentStatus {
  PENDING = 'PENDING',
  GRANTED = 'GRANTED',
  DECLINED = 'DECLINED',
  WITHDRAWN = 'WITHDRAWN',
}

export const PARENTAL_CONSENT_STATUSES = Object.values(ParentalConsentStatus);

export type ParentalConsentEventType =
  | 'LINK_SENT'
  | 'GRANTED'
  | 'DECLINED'
  | 'WITHDRAWN';

@Schema({ _id: false })
export class ParentalConsentEvent {
  @Prop({
    type: String,
    enum: ['LINK_SENT', 'GRANTED', 'DECLINED', 'WITHDRAWN'],
    required: true,
  })
  type: ParentalConsentEventType;

  @Prop({ type: Date, required: true })
  at: Date;

  @Prop({ trim: true, maxlength: 64 })
  ip?: string;

  @Prop({ trim: true, maxlength: 300 })
  userAgent?: string;
}

export const ParentalConsentEventSchema =
  SchemaFactory.createForClass(ParentalConsentEvent);

export type ParentalConsentDocument = HydratedDocument<ParentalConsent>;

/**
 * Verifiable parental/guardian consent for a student under 18 (DPDP Act s.9).
 * Append-only audit trail in `events`; a new row is created for every new
 * consent cycle so history is never overwritten.
 */
@Schema({ timestamps: true, collection: 'parental_consents' })
export class ParentalConsent {
  @Prop({
    type: SchemaTypes.ObjectId,
    ref: StudentProfile.name,
    required: true,
    index: true,
  })
  studentProfileId: Types.ObjectId;

  @Prop({
    type: SchemaTypes.ObjectId,
    ref: User.name,
    required: true,
    index: true,
  })
  userId: Types.ObjectId;

  /** Snapshot of who was asked. */
  @Prop({ required: true, trim: true, maxlength: 120 })
  guardianName: string;

  @Prop({ type: String, enum: GUARDIAN_RELATIONS, required: true })
  guardianRelation: GuardianRelation;

  /** Keyed hash of guardian phone+email; a change invalidates the consent. */
  @Prop({ required: true })
  guardianFingerprint: string;

  @Prop({
    type: String,
    enum: PARENTAL_CONSENT_STATUSES,
    default: ParentalConsentStatus.PENDING,
    index: true,
  })
  status: ParentalConsentStatus;

  @Prop({ required: true })
  noticeVersion: string;

  /** SHA-256 of the one-time link token; the raw token is never stored. */
  @Prop({ type: String, unique: true, sparse: true, select: false })
  tokenHash?: string;

  @Prop({ type: Date, required: true })
  tokenExpiresAt: Date;

  @Prop({ type: Date })
  linkSentAt?: Date;

  @Prop({ type: Date })
  grantedAt?: Date;

  @Prop({ type: Date })
  declinedAt?: Date;

  @Prop({ type: Date })
  withdrawnAt?: Date;

  @Prop({ type: [ParentalConsentEventSchema], default: [] })
  events: ParentalConsentEvent[];
}

export const ParentalConsentSchema =
  SchemaFactory.createForClass(ParentalConsent);

ParentalConsentSchema.index({ studentProfileId: 1, createdAt: -1 });
