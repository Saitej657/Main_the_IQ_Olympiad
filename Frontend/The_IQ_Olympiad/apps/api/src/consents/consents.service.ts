import {
  BadRequestException,
  ConflictException,
  ForbiddenException,
  HttpException,
  HttpStatus,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import { InjectModel } from '@nestjs/mongoose';
import { createHash, randomBytes } from 'node:crypto';
import { Model, Types } from 'mongoose';

import {
  blindIndex,
  maskEmail,
  maskPhone,
} from '../common/crypto/field-encryption.js';
import { School, type SchoolDocument } from '../schools/schemas/school.schema.js';
import {
  calculateAge,
  StudentProfile,
  type StudentProfileDocument,
} from '../students/schemas/student-profile.schema.js';
import {
  CONSENT_NOTICE_VERSION,
  getConsentNotice,
  type ConsentNotice,
} from './consent-notice.js';
import { ConsentNotifier } from './consent-notifier.js';
import {
  ParentalConsent,
  ParentalConsentStatus,
  type ParentalConsentDocument,
} from './schemas/parental-consent.schema.js';

/** DPDP Act: a "child" is anyone under 18. */
const ADULT_AGE_YEARS = 18;
const PENDING_LINK_TTL_MS = 7 * 24 * 60 * 60 * 1000;
/** After consent, the same link keeps working so the guardian can withdraw. */
const MANAGE_LINK_TTL_MS = 90 * 24 * 60 * 60 * 1000;
const RESEND_COOLDOWN_MS = 5 * 60 * 1000;

export type ConsentState =
  | 'NOT_REQUIRED'
  | 'NONE'
  | 'PENDING'
  | 'GRANTED'
  | 'DECLINED'
  | 'WITHDRAWN'
  | 'EXPIRED';

export type StudentConsentView = {
  required: boolean;
  status: ConsentState;
  /** True when the student can (re)send a consent link to the guardian. */
  canSendLink: boolean;
  /** Set when canSendLink is false but consent is still needed. */
  blockedReason: string | null;
  grantedAt: string | null;
  noticeVersion: string;
  guardian: {
    name: string;
    phone: string | null;
    email: string | null;
  } | null;
};

export type SendConsentLinkResult = {
  expiresAt: string;
  sentTo: { phone: string | null; email: string | null };
  /** Only outside production, to make local testing possible. */
  debugLink?: string;
};

export type PublicConsentView = {
  status: ParentalConsentStatus;
  studentFirstName: string;
  schoolName: string | null;
  guardianName: string;
  guardianRelation: string;
  expiresAt: string;
  grantedAt: string | null;
  notice: ConsentNotice;
  availableActions: Array<'GRANT' | 'DECLINE' | 'WITHDRAW'>;
};

export type ConsentAction = 'GRANT' | 'DECLINE' | 'WITHDRAW';

export type RequestMeta = { ip?: string; userAgent?: string };

@Injectable()
export class ConsentsService {
  constructor(
    @InjectModel(ParentalConsent.name)
    private readonly consentModel: Model<ParentalConsentDocument>,
    @InjectModel(StudentProfile.name)
    private readonly studentModel: Model<StudentProfileDocument>,
    @InjectModel(School.name)
    private readonly schoolModel: Model<SchoolDocument>,
    private readonly notifier: ConsentNotifier,
  ) {}

  // ---------------------------------------------------------------------
  // Student-facing
  // ---------------------------------------------------------------------

  async getStudentConsent(userId: string): Promise<StudentConsentView> {
    const profile = await this.studentModel.findOne({ userId }).exec();
    return this.buildStudentView(profile);
  }

  async sendLink(
    userId: string,
    meta: RequestMeta,
  ): Promise<SendConsentLinkResult> {
    const profile = await this.studentModel.findOne({ userId }).exec();
    if (!profile) {
      throw new NotFoundException('Student profile not found');
    }
    if (!this.isConsentRequired(profile)) {
      throw new BadRequestException(
        'Parental consent is not required for this student.',
      );
    }

    const guardian = profile.guardian;
    if (!guardian?.name || !guardian.phone || !guardian.relation) {
      throw new BadRequestException(
        'Add your parent/guardian details to your profile first.',
      );
    }

    const latest = await this.findLatest(profile.id);
    const reusable =
      latest &&
      this.isReusable(latest, this.fingerprint(profile)) &&
      (latest.status === ParentalConsentStatus.PENDING ||
        latest.status === ParentalConsentStatus.GRANTED)
        ? latest
        : null;

    if (
      reusable?.linkSentAt &&
      Date.now() - reusable.linkSentAt.getTime() < RESEND_COOLDOWN_MS
    ) {
      throw new HttpException(
        'A consent link was sent recently. Please wait a few minutes before requesting another.',
        HttpStatus.TOO_MANY_REQUESTS,
      );
    }

    const token = randomBytes(32).toString('base64url');
    const expiresAt = new Date(
      Date.now() +
        (reusable?.status === ParentalConsentStatus.GRANTED
          ? MANAGE_LINK_TTL_MS
          : PENDING_LINK_TTL_MS),
    );

    let consent: ParentalConsentDocument;
    if (reusable) {
      reusable.tokenHash = this.hashToken(token);
      reusable.tokenExpiresAt = expiresAt;
      consent = await reusable.save();
    } else {
      consent = await this.consentModel.create({
        studentProfileId: profile._id,
        userId: profile.userId,
        guardianName: guardian.name,
        guardianRelation: guardian.relation,
        guardianFingerprint: this.fingerprint(profile),
        status: ParentalConsentStatus.PENDING,
        noticeVersion: CONSENT_NOTICE_VERSION,
        tokenHash: this.hashToken(token),
        tokenExpiresAt: expiresAt,
        events: [],
      });
    }

    const link = `${this.webBaseUrl()}/parental-consent/${token}`;
    await this.notifier.sendConsentLink({
      guardianName: guardian.name,
      studentName: profile.fullName,
      link,
      expiresAt,
      phone: guardian.phone,
      email: guardian.email,
    });

    await this.consentModel
      .updateOne(
        { _id: consent._id },
        {
          $set: { linkSentAt: new Date() },
          $push: {
            events: {
              type: 'LINK_SENT',
              at: new Date(),
              ip: meta.ip,
              userAgent: this.trimUa(meta.userAgent),
            },
          },
        },
      )
      .exec();

    return {
      expiresAt: expiresAt.toISOString(),
      sentTo: {
        phone: maskPhone(guardian.phone),
        email: maskEmail(guardian.email),
      },
      ...(process.env.NODE_ENV !== 'production' ? { debugLink: link } : {}),
    };
  }

  /** Throws unless this student may be processed (consent not needed/granted). */
  async assertConsent(userId: string): Promise<void> {
    const view = await this.getStudentConsent(userId);
    if (!view.required || view.status === 'GRANTED') {
      return;
    }

    const messages: Record<string, string> = {
      DECLINED:
        'Your parent/guardian declined consent, so you cannot take exams.',
      WITHDRAWN:
        'Your parent/guardian withdrew consent, so exam access is disabled.',
    };

    throw new ForbiddenException({
      statusCode: HttpStatus.FORBIDDEN,
      code: 'PARENTAL_CONSENT_REQUIRED',
      consentStatus: view.status,
      message:
        messages[view.status] ??
        'Parental consent is required before you can take exams. Ask your parent/guardian to approve the consent link from your dashboard.',
    });
  }

  // ---------------------------------------------------------------------
  // Guardian-facing (public, token-authenticated)
  // ---------------------------------------------------------------------

  async getPublicView(token: string): Promise<PublicConsentView> {
    const consent = await this.findByTokenOrThrow(token);
    return this.toPublicView(consent);
  }

  async decide(
    token: string,
    action: ConsentAction,
    confirmGuardian: boolean | undefined,
    meta: RequestMeta,
  ): Promise<PublicConsentView> {
    const consent = await this.findByTokenOrThrow(token);

    if (action === 'GRANT' && confirmGuardian !== true) {
      throw new BadRequestException(
        'Please confirm that you are the parent or legal guardian.',
      );
    }

    const target: Record<ConsentAction, ParentalConsentStatus> = {
      GRANT: ParentalConsentStatus.GRANTED,
      DECLINE: ParentalConsentStatus.DECLINED,
      WITHDRAW: ParentalConsentStatus.WITHDRAWN,
    };
    const allowedFrom: Record<ConsentAction, ParentalConsentStatus[]> = {
      GRANT: [ParentalConsentStatus.PENDING, ParentalConsentStatus.DECLINED],
      DECLINE: [ParentalConsentStatus.PENDING],
      WITHDRAW: [ParentalConsentStatus.GRANTED],
    };

    // Repeating an action that already took effect is a harmless no-op.
    if (consent.status === target[action]) {
      return this.toPublicView(consent);
    }
    if (!allowedFrom[action].includes(consent.status)) {
      throw new ConflictException(
        'This action is not available for the current consent status.',
      );
    }

    const now = new Date();
    const set: Record<string, unknown> = { status: target[action] };
    if (action === 'GRANT') {
      set.grantedAt = now;
      set.noticeVersion = CONSENT_NOTICE_VERSION;
      set.tokenExpiresAt = new Date(now.getTime() + MANAGE_LINK_TTL_MS);
    } else if (action === 'DECLINE') {
      set.declinedAt = now;
    } else {
      set.withdrawnAt = now;
    }

    const updated = await this.consentModel
      .findOneAndUpdate(
        { _id: consent._id, status: { $in: allowedFrom[action] } },
        {
          $set: set,
          $push: {
            events: {
              type: action === 'GRANT' ? 'GRANTED' : action === 'DECLINE' ? 'DECLINED' : 'WITHDRAWN',
              at: now,
              ip: meta.ip,
              userAgent: this.trimUa(meta.userAgent),
            },
          },
        },
        { returnDocument: 'after' },
      )
      .exec();

    if (!updated) {
      throw new ConflictException(
        'This consent was just updated. Please reload the page.',
      );
    }

    return this.toPublicView(updated);
  }

  // ---------------------------------------------------------------------
  // Internals
  // ---------------------------------------------------------------------

  isConsentRequired(profile: StudentProfileDocument | null): boolean {
    // Unknown age is treated as a minor until a date of birth is provided.
    if (!profile?.dateOfBirth) {
      return true;
    }
    return calculateAge(profile.dateOfBirth) < ADULT_AGE_YEARS;
  }

  private async buildStudentView(
    profile: StudentProfileDocument | null,
  ): Promise<StudentConsentView> {
    const required = this.isConsentRequired(profile);
    const guardian = profile?.guardian;
    const hasGuardian = Boolean(
      guardian?.name && guardian?.phone && guardian?.relation,
    );

    const base = {
      required,
      noticeVersion: CONSENT_NOTICE_VERSION,
      grantedAt: null as string | null,
      guardian: hasGuardian
        ? {
            name: guardian!.name,
            phone: maskPhone(guardian!.phone),
            email: maskEmail(guardian!.email),
          }
        : null,
    };

    if (!required) {
      return {
        ...base,
        status: 'NOT_REQUIRED',
        canSendLink: false,
        blockedReason: null,
      };
    }

    const latest = profile ? await this.findLatest(profile.id) : null;
    let status: ConsentState = 'NONE';
    if (latest) {
      const live =
        latest.status === ParentalConsentStatus.PENDING ||
        latest.status === ParentalConsentStatus.GRANTED;
      status =
        live && !this.isReusable(latest, this.fingerprint(profile!))
          ? 'EXPIRED'
          : latest.status;
    }

    return {
      ...base,
      status,
      grantedAt:
        status === 'GRANTED' && latest?.grantedAt
          ? latest.grantedAt.toISOString()
          : null,
      canSendLink: hasGuardian,
      blockedReason: hasGuardian
        ? null
        : 'Add your parent/guardian details to your profile to request consent.',
    };
  }

  /**
   * A consent row still counts only if the guardian is unchanged, it was
   * granted against the current notice, and a pending link hasn't lapsed.
   */
  private isReusable(
    consent: ParentalConsentDocument,
    currentFingerprint: string,
  ): boolean {
    if (consent.status === ParentalConsentStatus.WITHDRAWN) {
      return false;
    }
    if (consent.guardianFingerprint !== currentFingerprint) {
      return false;
    }
    if (
      consent.status === ParentalConsentStatus.GRANTED &&
      consent.noticeVersion !== CONSENT_NOTICE_VERSION
    ) {
      return false;
    }
    if (
      consent.status === ParentalConsentStatus.PENDING &&
      consent.tokenExpiresAt.getTime() < Date.now()
    ) {
      return false;
    }
    return true;
  }

  private async findLatest(
    studentProfileId: string | Types.ObjectId,
  ): Promise<ParentalConsentDocument | null> {
    return this.consentModel
      .findOne({ studentProfileId })
      .sort({ createdAt: -1 })
      .exec();
  }

  private async findByTokenOrThrow(
    token: string,
  ): Promise<ParentalConsentDocument> {
    const invalid = new NotFoundException(
      'This consent link is invalid or has expired.',
    );
    if (!token || token.length > 200) {
      throw invalid;
    }

    const consent = await this.consentModel
      .findOne({ tokenHash: this.hashToken(token) })
      .exec();
    if (!consent || consent.tokenExpiresAt.getTime() < Date.now()) {
      throw invalid;
    }

    // The link is void if the student changed the guardian after it was sent.
    const profile = await this.studentModel
      .findById(consent.studentProfileId)
      .exec();
    if (!profile || consent.guardianFingerprint !== this.fingerprint(profile)) {
      throw invalid;
    }

    return consent;
  }

  private async toPublicView(
    consent: ParentalConsentDocument,
  ): Promise<PublicConsentView> {
    const profile = await this.studentModel
      .findById(consent.studentProfileId)
      .exec();
    const school = profile?.schoolId
      ? await this.schoolModel.findById(profile.schoolId).exec()
      : null;

    const availableActions: PublicConsentView['availableActions'] =
      consent.status === ParentalConsentStatus.PENDING
        ? ['GRANT', 'DECLINE']
        : consent.status === ParentalConsentStatus.DECLINED
          ? ['GRANT']
          : consent.status === ParentalConsentStatus.GRANTED
            ? ['WITHDRAW']
            : [];

    return {
      status: consent.status,
      // First name only: the guardian needs to recognise the child, no more.
      studentFirstName: (profile?.fullName ?? '').trim().split(/\s+/)[0] ?? '',
      schoolName: school?.name ?? null,
      guardianName: consent.guardianName,
      guardianRelation: consent.guardianRelation,
      expiresAt: consent.tokenExpiresAt.toISOString(),
      grantedAt: consent.grantedAt ? consent.grantedAt.toISOString() : null,
      notice: getConsentNotice(),
      availableActions,
    };
  }

  private fingerprint(profile: StudentProfileDocument): string {
    const guardian = profile.guardian;
    return blindIndex(
      'guardian-consent-fingerprint',
      `${guardian?.phone ?? ''}|${(guardian?.email ?? '').toLowerCase()}`,
    );
  }

  private hashToken(token: string): string {
    return createHash('sha256').update(token).digest('hex');
  }

  private trimUa(userAgent?: string): string | undefined {
    return userAgent ? userAgent.slice(0, 300) : undefined;
  }

  private webBaseUrl(): string {
    const configured =
      process.env.WEB_APP_URL?.trim() ||
      process.env.CORS_ORIGIN?.split(',')[0]?.trim() ||
      'http://localhost:3000';
    return configured.replace(/\/$/, '');
  }
}
