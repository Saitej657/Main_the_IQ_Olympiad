import {
  BadRequestException,
  ForbiddenException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import { InjectModel } from '@nestjs/mongoose';
import { Model, Types } from 'mongoose';

import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { ExamAttemptStatus } from '../common/enums/exam-attempt-status.enum.js';
import { OlympiadRegistrationStatus } from '../common/enums/olympiad-registration-status.enum.js';
import {
  ExamAttempt,
  type ExamAttemptDocument,
} from '../exam-attempts/schemas/exam-attempt.schema.js';
import { Exam, type ExamDocument } from '../exams/schemas/exam.schema.js';
import {
  Olympiad,
  type OlympiadDocument,
} from '../olympiads/schemas/olympiad.schema.js';
import {
  OlympiadRegistration,
  type OlympiadRegistrationDocument,
} from '../registrations/schemas/olympiad-registration.schema.js';
import {
  DemoExamResult,
  type DemoExamResultDocument,
} from '../questions/schemas/demo-exam-result.schema.js';
import { SchoolMembershipsService } from '../school-memberships/school-memberships.service.js';
import { School, type SchoolDocument } from '../schools/schemas/school.schema.js';
import {
  StudentProfile,
  type StudentProfileDocument,
} from '../students/schemas/student-profile.schema.js';
import type {
  BulkCreateSchoolStudentsDto,
  CreateSchoolExamDto,
  CreateSchoolExamRegistrationDto,
  CreateSchoolStudentDto,
  UpdateSchoolExamRegistrationStatusDto,
  UpdateSchoolPreferencesDto,
  UpdateSchoolProfileSettingsDto,
  UpdateSchoolStudentDto,
} from './dto/school-admin.dto.js';
import {
  SchoolAdminActivity,
  type SchoolAdminActivityDocument,
} from './schemas/school-activity.schema.js';
import {
  SchoolAdminExamRegistration,
  type SchoolAdminExamRegistrationDocument,
} from './schemas/school-exam-registration.schema.js';
import {
  SchoolAdminExam,
  type SchoolAdminExamDocument,
} from './schemas/school-exam.schema.js';
import {
  SchoolAdminSettings,
  type SchoolAdminSettingsDocument,
} from './schemas/school-settings.schema.js';
import {
  SchoolAdminStudent,
  type SchoolAdminStudentDocument,
} from './schemas/school-student.schema.js';

const CLASS_NUMBERS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] as const;
const ROMAN_CLASSES = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'];

function classOrdinal(classNumber: number): string {
  const mod100 = classNumber % 100;
  const suffix =
    mod100 >= 11 && mod100 <= 13
      ? 'th'
      : classNumber % 10 === 1
        ? 'st'
        : classNumber % 10 === 2
          ? 'nd'
          : classNumber % 10 === 3
            ? 'rd'
            : 'th';
  return `${classNumber}${suffix}`;
}

const PERFORMANCE_SUBJECTS = ['math', 'science', 'cognitive'] as const;
type PerformanceSubject = (typeof PERFORMANCE_SUBJECTS)[number];

/**
 * Same exam records the student portal loads and the super-admin cognitive
 * papers are released into. Mathematics and Science are matched by title or
 * key; English is no longer a performance subject. Every other student exam,
 * including the live Cognitive abilities paper, counts as cognitive.
 */
function performanceSubject(
  examKey?: string | null,
  examTitle?: string | null,
): PerformanceSubject | null {
  const blob = `${examKey ?? ''} ${examTitle ?? ''}`.toLowerCase();
  if (blob.includes('math')) return 'math';
  if (blob.includes('science') || blob.includes('nso')) return 'science';
  if (blob.includes('english') || blob.includes('ieo')) return null;
  return 'cognitive';
}

function examTitleFromAttempt(examId: unknown): string | null {
  if (examId && typeof examId === 'object' && 'title' in examId) {
    const title = (examId as { title?: unknown }).title;
    return typeof title === 'string' ? title : null;
  }
  return null;
}

function emptySubjectBuckets() {
  return {
    math: { appeared: 0, qualified: 0, scoreSum: 0 },
    science: { appeared: 0, qualified: 0, scoreSum: 0 },
    cognitive: { appeared: 0, qualified: 0, scoreSum: 0 },
  };
}

/** Maps stored class labels (1, 1st, Class 10, CLASS_10, V, XII) to 1–12. */
function classNumberFromLabel(raw: string | null | undefined): number | null {
  if (!raw?.trim()) return null;
  const stripped = raw.trim().toUpperCase().replace(/^CLASS[\s_-]*/, '');
  const numberMatch = stripped.match(/^(\d{1,2})/);
  if (numberMatch) {
    const classNumber = Number(numberMatch[1]);
    return classNumber >= 1 && classNumber <= 12 ? classNumber : null;
  }
  const letters = stripped.replace(/[^A-Z]/g, '');
  const romanIndex = ROMAN_CLASSES.indexOf(letters);
  return romanIndex >= 0 ? romanIndex + 1 : null;
}

/** Indian school year: 1 April through 31 March. Returns null for a bad YYYY-YY value. */
function academicYearWindow(
  year: string,
): { start: Date; end: Date } | null {
  const match = /^(\d{4})-(\d{2})$/.exec(year.trim());
  if (!match) return null;
  const startYear = Number(match[1]);
  const endShort = Number(match[2]);
  if ((startYear + 1) % 100 !== endShort) return null;
  return {
    start: new Date(startYear, 3, 1),
    end: new Date(startYear + 1, 3, 1),
  };
}

function timestampInWindow(
  value: Date | string | undefined | null,
  window: { start: Date; end: Date } | null,
): boolean {
  if (!window) return true;
  if (!value) return false;
  const time = new Date(value).getTime();
  if (Number.isNaN(time)) return false;
  return time >= window.start.getTime() && time < window.end.getTime();
}

function recordInAcademicYear(
  academicYear: string | undefined | null,
  createdAt: Date | undefined | null,
  year: string | undefined,
  window: { start: Date; end: Date } | null,
): boolean {
  if (!year || !window) return true;
  const stored = academicYear?.trim();
  if (stored) return stored === year;
  return timestampInWindow(createdAt, window);
}

function academicYearFromDate(date: Date): string {
  const startYear = date.getMonth() >= 3 ? date.getFullYear() : date.getFullYear() - 1;
  return `${startYear}-${String((startYear + 1) % 100).padStart(2, '0')}`;
}

function resolveAcademicYear(
  stored: string | undefined | null,
  date: Date | null,
): string {
  const trimmed = stored?.trim() ?? '';
  if (/^\d{4}-\d{2}$/.test(trimmed)) return trimmed;
  return date ? academicYearFromDate(date) : '';
}

function displayClassName(raw: string | null | undefined): string {
  const classNumber = classNumberFromLabel(raw);
  return classNumber ? `${classOrdinal(classNumber)} Class` : raw?.trim() ?? '';
}

function formatDay(date: Date): string {
  return date.toLocaleDateString('en-GB');
}

function registrationStatusLabel(status: string | undefined | null): string {
  switch ((status ?? '').trim()) {
    case OlympiadRegistrationStatus.PENDING:
    case 'Pending':
      return 'Pending';
    case OlympiadRegistrationStatus.CANCELLED:
    case OlympiadRegistrationStatus.REJECTED:
    case 'Cancelled':
      return 'Cancelled';
    case 'Closed':
      return 'Closed';
    default:
      return 'Registered';
  }
}

function parseLooseDate(value: string | Date | undefined | null): Date | null {
  if (!value) return null;
  if (value instanceof Date) {
    return Number.isNaN(value.getTime()) ? null : value;
  }
  const trimmed = value.trim();
  if (!trimmed || trimmed === '-') return null;
  const iso = trimmed.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) {
    return new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]));
  }
  const dayMonthYear = trimmed.match(/^(\d{1,2})[/. -](\d{1,2})[/. -](\d{4})/);
  if (dayMonthYear) {
    return new Date(
      Number(dayMonthYear[3]),
      Number(dayMonthYear[2]) - 1,
      Number(dayMonthYear[1]),
    );
  }
  if (!/\d{4}/.test(trimmed)) return null;
  const parsed = new Date(trimmed);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

@Injectable()
export class SchoolAdminService {
  constructor(
    @InjectModel(School.name)
    private readonly schoolModel: Model<SchoolDocument>,
    @InjectModel(StudentProfile.name)
    private readonly studentProfileModel: Model<StudentProfileDocument>,
    @InjectModel(DemoExamResult.name)
    private readonly demoExamResultModel: Model<DemoExamResultDocument>,
    @InjectModel(ExamAttempt.name)
    private readonly examAttemptModel: Model<ExamAttemptDocument>,
    @InjectModel(Exam.name)
    private readonly officialExamModel: Model<ExamDocument>,
    @InjectModel(Olympiad.name)
    private readonly olympiadModel: Model<OlympiadDocument>,
    @InjectModel(OlympiadRegistration.name)
    private readonly olympiadRegistrationModel: Model<OlympiadRegistrationDocument>,
    @InjectModel(SchoolAdminStudent.name)
    private readonly studentModel: Model<SchoolAdminStudentDocument>,
    @InjectModel(SchoolAdminExam.name)
    private readonly examModel: Model<SchoolAdminExamDocument>,
    @InjectModel(SchoolAdminExamRegistration.name)
    private readonly registrationModel: Model<SchoolAdminExamRegistrationDocument>,
    @InjectModel(SchoolAdminSettings.name)
    private readonly settingsModel: Model<SchoolAdminSettingsDocument>,
    @InjectModel(SchoolAdminActivity.name)
    private readonly activityModel: Model<SchoolAdminActivityDocument>,
    private readonly schoolMembershipsService: SchoolMembershipsService,
  ) {}

  private async resolveSchool(user: AuthUser): Promise<SchoolDocument> {
    const memberships =
      await this.schoolMembershipsService.findActiveByUser(user.userId);
    if (!memberships.length) {
      throw new ForbiddenException('No active school membership found');
    }

    for (const membership of memberships) {
      const school = await this.schoolModel.findById(membership.schoolId).exec();
      if (school) {
        return school;
      }
    }

    throw new NotFoundException('School not found for this administrator');
  }

  private async logActivity(
    schoolId: Types.ObjectId,
    title: string,
    description: string,
    type: string,
    iconType: string,
  ): Promise<void> {
    await this.activityModel.create({
      schoolId,
      title,
      description,
      type,
      iconType,
    });
  }

  private formatAddress(school: SchoolDocument, addressText?: string): string {
    if (addressText && addressText.trim()) {
      return addressText.trim();
    }
    const parts = [
      school.address?.line1,
      school.address?.line2,
      school.address?.city,
      school.address?.state,
      school.address?.pincode,
      school.address?.country,
    ].filter((p) => Boolean(p && p.trim()));
    return parts.join(', ');
  }

  async getDashboard(user: AuthUser, academicYear?: string) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;
    const requestedYear = academicYear?.trim();
    const yearWindow = requestedYear ? academicYearWindow(requestedYear) : null;
    if (requestedYear && !yearWindow) {
      throw new BadRequestException('academicYear must look like 2026-27');
    }

    const [
      schoolStudents,
      profileDocs,
      pendingRegistrations,
      rejectedRegistrations,
      exams,
      activities,
      settings,
    ] = await Promise.all([
      this.studentModel
        .find({ schoolId })
        .select({ className: 1, isRegistered: 1, academicYear: 1, createdAt: 1 })
        .lean()
        .exec(),
      this.studentProfileModel
        .find({ schoolId })
        .select({ academicClass: 1, userId: 1, academicYear: 1, createdAt: 1 })
        .lean()
        .exec(),
      this.registrationModel
        .countDocuments({ schoolId, status: 'Pending' })
        .exec(),
      this.registrationModel
        .countDocuments({ schoolId, status: 'Cancelled' })
        .exec(),
      this.examModel.find({ schoolId }).sort({ createdAt: -1 }).exec(),
      this.activityModel
        .find({ schoolId })
        .sort({ createdAt: -1 })
        .limit(20)
        .exec(),
      this.settingsModel.findOne({ schoolId }).exec(),
    ]);

    const studentsInYear = schoolStudents.filter((student) =>
      recordInAcademicYear(
        student.academicYear,
        (student as { createdAt?: Date }).createdAt,
        requestedYear,
        yearWindow,
      ),
    );
    const profileClassDocs = profileDocs.filter((profile) =>
      recordInAcademicYear(
        profile.academicYear,
        (profile as { createdAt?: Date }).createdAt,
        requestedYear,
        yearWindow,
      ),
    );
    const registeredClassDocs = studentsInYear.filter(
      (student) => student.isRegistered,
    );

    const totalStudents = studentsInYear.length + profileClassDocs.length;
    const registeredStudents = registeredClassDocs.length + profileClassDocs.length;

    const upcomingExams = exams.filter(
      (e) => e.status === 'Open' || e.status === 'Upcoming',
    );
    const completedExamsCount = exams.filter((exam) => {
      if (exam.status !== 'Completed') return false;
      if (!yearWindow) return true;
      const examDate = parseLooseDate(exam.examDate);
      if (examDate) return timestampInWindow(examDate, yearWindow);
      return timestampInWindow(
        (exam as unknown as { createdAt?: Date }).createdAt,
        yearWindow,
      );
    }).length;

    const registeredPercentage =
      totalStudents > 0
        ? Math.round((registeredStudents / totalStudents) * 100)
        : 0;
    const pendingPercentage =
      totalStudents > 0
        ? Math.round((pendingRegistrations / totalStudents) * 100)
        : 0;
    const rejectedPercentage =
      totalStudents > 0
        ? Math.round((rejectedRegistrations / totalStudents) * 100)
        : 0;

    const registeredCounts = CLASS_NUMBERS.map(() => 0);
    for (const student of registeredClassDocs) {
      const classNumber = classNumberFromLabel(student.className);
      if (classNumber) registeredCounts[classNumber - 1] += 1;
    }
    for (const profile of profileClassDocs) {
      const classNumber = classNumberFromLabel(profile.academicClass);
      if (classNumber) registeredCounts[classNumber - 1] += 1;
    }
    const registeredByClass = CLASS_NUMBERS.map((classNumber, index) => ({
      classNumber,
      label: classOrdinal(classNumber),
      registeredStudents: registeredCounts[index],
    }));

    const classByUserId = new Map<string, number>();
    const classByProfileId = new Map<string, number>();
    const userKeyByProfileId = new Map<string, string>();
    const profileUserIds: Types.ObjectId[] = [];
    const profileIds: Types.ObjectId[] = [];
    for (const profile of profileClassDocs) {
      const profileId = profile._id as Types.ObjectId;
      profileIds.push(profileId);
      const classNumber = classNumberFromLabel(profile.academicClass);
      if (classNumber) classByProfileId.set(String(profileId), classNumber);
      if (profile.userId) {
        profileUserIds.push(profile.userId as Types.ObjectId);
        userKeyByProfileId.set(String(profileId), String(profile.userId));
        if (classNumber) classByUserId.set(String(profile.userId), classNumber);
      } else {
        userKeyByProfileId.set(String(profileId), String(profileId));
      }
    }

    const [examResults, officialAttempts] = await Promise.all([
      profileUserIds.length
        ? this.demoExamResultModel
            .find({ userId: { $in: profileUserIds } })
            .sort({ submittedAt: -1 })
            .select({
              userId: 1,
              totalScore: 1,
              totalMarks: 1,
              examKey: 1,
              examTitle: 1,
              submittedAt: 1,
            })
            .lean()
            .exec()
        : Promise.resolve([]),
      profileIds.length
        ? this.examAttemptModel
            .find({
              studentId: { $in: profileIds },
              status: {
                $in: [ExamAttemptStatus.SUBMITTED, ExamAttemptStatus.EVALUATED],
              },
            })
            .populate({ path: 'examId', select: 'title' })
            .select({
              studentId: 1,
              totalScore: 1,
              totalMarks: 1,
              submittedAt: 1,
              evaluatedAt: 1,
              examId: 1,
            })
            .lean()
            .exec()
        : Promise.resolve([]),
    ]);

    const resultsForYear = yearWindow
      ? examResults.filter((result) =>
          timestampInWindow(result.submittedAt, yearWindow),
        )
      : examResults;
    const attemptsForYear = yearWindow
      ? officialAttempts.filter((attempt) =>
          timestampInWindow(
            attempt.submittedAt ?? attempt.evaluatedAt,
            yearWindow,
          ),
        )
      : officialAttempts;

    const latestScoreByUser = new Map<string, number>();
    for (const result of resultsForYear) {
      const userId = String(result.userId);
      if (latestScoreByUser.has(userId)) continue;
      const totalMarks = result.totalMarks || 0;
      const percentage =
        totalMarks > 0 ? Math.round((result.totalScore / totalMarks) * 100) : 0;
      latestScoreByUser.set(userId, percentage);
    }

    const resultBuckets = CLASS_NUMBERS.map(() => ({
      appeared: 0,
      qualified: 0,
      scoreSum: 0,
    }));
    const latestSubjectScore = new Map<
      string,
      {
        percentage: number;
        at: number;
        classNumber: number;
        subject: PerformanceSubject;
      }
    >();
    const considerSubject = (
      userKey: string,
      subject: PerformanceSubject,
      classNumber: number,
      percentage: number,
      at: number,
    ) => {
      const key = `${userKey}:${subject}`;
      const current = latestSubjectScore.get(key);
      if (!current || at >= current.at) {
        latestSubjectScore.set(key, { percentage, at, classNumber, subject });
      }
    };

    for (const result of resultsForYear) {
      const subject = performanceSubject(result.examKey, result.examTitle);
      if (!subject) continue;
      const userId = String(result.userId);
      const classNumber = classByUserId.get(userId);
      if (!classNumber) continue;
      const totalMarks = result.totalMarks || 0;
      const percentage =
        totalMarks > 0 ? Math.round((result.totalScore / totalMarks) * 100) : 0;
      const at = result.submittedAt ? new Date(result.submittedAt).getTime() : 0;
      considerSubject(userId, subject, classNumber, percentage, at);
    }

    for (const attempt of attemptsForYear) {
      const subject = performanceSubject(null, examTitleFromAttempt(attempt.examId));
      if (!subject) continue;
      const profileId = String(attempt.studentId);
      const classNumber = classByProfileId.get(profileId);
      if (!classNumber) continue;
      const userKey = userKeyByProfileId.get(profileId) ?? profileId;
      const totalMarks = attempt.totalMarks || 0;
      const percentage =
        totalMarks > 0 ? Math.round((attempt.totalScore / totalMarks) * 100) : 0;
      const at = new Date(attempt.submittedAt ?? attempt.evaluatedAt ?? 0).getTime();
      considerSubject(userKey, subject, classNumber, percentage, at);
    }

    const subjectBuckets = CLASS_NUMBERS.map(() => emptySubjectBuckets());
    for (const score of latestSubjectScore.values()) {
      const bucket = subjectBuckets[score.classNumber - 1][score.subject];
      bucket.appeared += 1;
      bucket.scoreSum += score.percentage;
      if (score.percentage >= 40) bucket.qualified += 1;
    }

    let appeared = 0;
    let qualified = 0;
    let scoreSum = 0;
    for (const [userId, percentage] of latestScoreByUser) {
      appeared += 1;
      scoreSum += percentage;
      if (percentage >= 40) qualified += 1;
      const classNumber = classByUserId.get(userId);
      if (!classNumber) continue;
      const bucket = resultBuckets[classNumber - 1];
      bucket.appeared += 1;
      bucket.scoreSum += percentage;
      if (percentage >= 40) bucket.qualified += 1;
    }

    const resultsByClass = CLASS_NUMBERS.map((classNumber, index) => {
      const bucket = resultBuckets[index];
      return {
        classNumber,
        label: classOrdinal(classNumber),
        appeared: bucket.appeared,
        qualified: bucket.qualified,
        averageScore:
          bucket.appeared > 0 ? Math.round(bucket.scoreSum / bucket.appeared) : 0,
        passRate:
          bucket.appeared > 0
            ? Math.round((bucket.qualified / bucket.appeared) * 100)
            : 0,
      };
    });

    const resultsSummary = {
      appeared,
      qualified,
      passRate: appeared > 0 ? Math.round((qualified / appeared) * 100) : 0,
      averageScore: appeared > 0 ? Math.round(scoreSum / appeared) : 0,
    };

    const subjectPerformanceByClass = CLASS_NUMBERS.map((classNumber, index) => {
      const buckets = subjectBuckets[index];
      const subjects = {} as Record<
        PerformanceSubject,
        { averageScore: number; passRate: number; studentCount: number }
      >;
      for (const subject of PERFORMANCE_SUBJECTS) {
        const bucket = buckets[subject];
        subjects[subject] = {
          studentCount: bucket.appeared,
          averageScore:
            bucket.appeared > 0
              ? Math.round(bucket.scoreSum / bucket.appeared)
              : 0,
          passRate:
            bucket.appeared > 0
              ? Math.round((bucket.qualified / bucket.appeared) * 100)
              : 0,
        };
      }
      return {
        classNumber,
        label: classOrdinal(classNumber),
        subjects,
      };
    });

    return {
      school: {
        id: school.id,
        schoolName: school.name,
        schoolCode: school.code,
        email: school.email,
        phone: school.phone ?? '',
        principalName: settings?.principalName ?? '',
        website: settings?.website ?? '',
        address: this.formatAddress(school, settings?.addressText),
        branch: school.branch ?? '',
      },
      stats: {
        totalStudents,
        registeredStudents,
        registeredPercentage,
        pendingRegistrations,
        upcomingExamsCount: upcomingExams.length,
        completedExamsCount,
      },
      registeredByClass,
      resultsByClass,
      resultsSummary,
      subjectPerformanceByClass,
      registrationStatus: {
        totalStudents,
        registeredCount: registeredStudents,
        registeredPercentage,
        pendingCount: pendingRegistrations,
        pendingPercentage,
        rejectedCount: rejectedRegistrations,
        rejectedPercentage,
      },
      upcomingExams: upcomingExams.map((exam) => ({
        id: exam.id,
        name: exam.examName,
        code: exam.examCode,
        examDate: exam.examDate || '-',
        duration: exam.duration || '-',
        registeredCount: 0,
        capacityCount: Number.parseInt(exam.maxParticipants || '0', 10) || 0,
        status: exam.status === 'Upcoming' ? 'Upcoming' : 'Open',
        registrationEndsDate: exam.registrationEnds || exam.regEndDate || '-',
      })),
      activities: activities.map((act) => ({
        id: act.id,
        title: act.title,
        description: act.description,
        type: act.type,
        iconType: act.iconType,
        createdAt: (act as unknown as { createdAt?: Date }).createdAt,
      })),
    };
  }

  async listStudents(user: AuthUser) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;
    const [students, profiles] = await Promise.all([
      this.studentModel.find({ schoolId }).sort({ createdAt: -1 }).exec(),
      this.studentProfileModel
        .find({ schoolId })
        .populate('userId', 'name email phone')
        .sort({ createdAt: -1 })
        .lean()
        .exec(),
    ]);

    const profileUserIds = profiles
      .map((p: any) => p.userId?._id ?? p.userId)
      .filter((id: unknown): id is Types.ObjectId => Boolean(id));

    const latestResultByUserId = new Map<
      string,
      { totalScore: number; totalMarks: number; percentage: number; examTitle: string }
    >();
    if (profileUserIds.length > 0) {
      const results = await this.demoExamResultModel
        .find({ userId: { $in: profileUserIds } })
        .sort({ submittedAt: -1 })
        .select({ userId: 1, totalScore: 1, totalMarks: 1, examTitle: 1 })
        .lean()
        .exec();

      for (const r of results) {
        const uid = String(r.userId);
        if (!latestResultByUserId.has(uid)) {
          const totalMarks = r.totalMarks || 100;
          const totalScore = r.totalScore || 0;
          const percentage =
            totalMarks > 0 ? Math.round((totalScore / totalMarks) * 100) : 0;
          latestResultByUserId.set(uid, {
            totalScore,
            totalMarks,
            percentage,
            examTitle: r.examTitle || 'IQ Olympiad Exam',
          });
        }
      }
    }

    const mappedProfiles = profiles.map((p: any) => {
      const studentName = p.userId?.name || p.fullName || 'Student';
      const initials = studentName
        .split(/\s+/)
        .map((part: string) => part[0] ?? '')
        .join('')
        .slice(0, 2)
        .toUpperCase();
      const uid = String(p.userId?._id ?? p.userId ?? '');
      const latestResult = latestResultByUserId.get(uid);

      return {
        id: String(p._id),
        name: studentName,
        studentName,
        gender: p.gender || '',
        dob: p.dateOfBirth ? new Date(p.dateOfBirth).toISOString().slice(0, 10) : '',
        admissionNo: p.registrationNumber || `STU-${String(p._id).slice(-6).toUpperCase()}`,
        rollNumber: p.rollNumber || '-',
        bloodGroup: '',
        aadharNumber: '',
        phone: p.userId?.phone || p.parentPhone || '',
        email: p.userId?.email || '',
        className: p.studentClass ? `Class ${p.studentClass}` : '',
        section: p.section || '',
        academicYear: '',
        guardianName: p.parentName || '',
        relationship: 'Parent',
        guardianPhone: p.parentPhone || '',
        guardianEmail: p.parentEmail || '',
        address: '',
        previousSchool: '',
        transportRequired: '',
        medicalCondition: '',
        hasDevice: '',
        status: 'Active',
        avatarBg: 'bg-[#E8F0FE] text-[#1A73E8]',
        initials: initials || 'ST',
        isRegistered: true,
        score: latestResult ? latestResult.totalScore : null,
        totalMarks: latestResult ? latestResult.totalMarks : null,
        percentage: latestResult ? latestResult.percentage : null,
        scoreDisplay: latestResult
          ? `${latestResult.totalScore} / ${latestResult.totalMarks}`
          : 'Not Attempted',
        createdAt: p.createdAt,
      };
    });

    return [
      ...students.map((s) => ({
        ...this.serializeStudent(s),
        score: null,
        totalMarks: null,
        percentage: null,
        scoreDisplay: 'Not Attempted',
      })),
      ...mappedProfiles,
    ];
  }

  async getResults(user: AuthUser) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const profiles = await this.studentProfileModel
      .find({ schoolId })
      .populate('userId', 'name email phone')
      .lean()
      .exec();

    const profileByUserId = new Map<string, any>();
    const userIds: Types.ObjectId[] = [];
    for (const p of profiles as any[]) {
      const uid = p.userId?._id ?? p.userId;
      if (uid) {
        profileByUserId.set(String(uid), p);
        userIds.push(new Types.ObjectId(String(uid)));
      }
    }

    const examResults =
      userIds.length > 0
        ? await this.demoExamResultModel
            .find({ userId: { $in: userIds } })
            .sort({ submittedAt: -1 })
            .lean()
            .exec()
        : [];

    const gradeForPct = (pct: number): { grade: string; gradeBg: string } => {
      if (pct >= 90) return { grade: 'A+', gradeBg: 'bg-emerald-100 text-emerald-700' };
      if (pct >= 80) return { grade: 'A', gradeBg: 'bg-teal-100 text-teal-700' };
      if (pct >= 70) return { grade: 'B+', gradeBg: 'bg-blue-100 text-blue-700' };
      if (pct >= 60) return { grade: 'B', gradeBg: 'bg-indigo-100 text-indigo-700' };
      if (pct >= 50) return { grade: 'C', gradeBg: 'bg-amber-100 text-amber-700' };
      return { grade: 'F', gradeBg: 'bg-rose-100 text-rose-700' };
    };

    const results = examResults.map((r: any) => {
      const profile = profileByUserId.get(String(r.userId));
      const studentName = profile?.userId?.name || profile?.fullName || 'Student';
      const className = profile?.studentClass
        ? `Class ${profile.studentClass}`
        : 'N/A';
      const totalMarks = r.totalMarks || 100;
      const marksObtained = r.totalScore || 0;
      const percentage =
        totalMarks > 0 ? Math.round((marksObtained / totalMarks) * 100) : 0;
      const { grade, gradeBg } = gradeForPct(percentage);
      const publishedOn = r.submittedAt
        ? new Date(r.submittedAt).toLocaleDateString('en-IN', {
            day: '2-digit',
            month: 'short',
            year: 'numeric',
          })
        : '-';

      return {
        id: String(r._id),
        studentName,
        className,
        examName: r.examTitle || 'IQ Olympiad Exam',
        marksObtained,
        totalMarks,
        percentage,
        avgScorePercentage: percentage,
        grade,
        gradeBg,
        resultStatus: percentage >= 40 ? ('Pass' as const) : ('Fail' as const),
        publishedOn,
        avatarBg: 'bg-purple-100 text-purple-700',
      };
    });

    const appearedStudents = examResults.map((r: any) => {
      const profile = profileByUserId.get(String(r.userId));
      const studentName = profile?.userId?.name || profile?.fullName || 'Student';
      const className = profile?.studentClass
        ? `Class ${profile.studentClass}`
        : 'N/A';
      const examDate = r.submittedAt
        ? new Date(r.submittedAt).toLocaleDateString('en-IN', {
            day: '2-digit',
            month: 'short',
            year: 'numeric',
          })
        : '-';

      return {
        id: String(r._id),
        studentName,
        className,
        examName: r.examTitle || 'IQ Olympiad Exam',
        registrationNo:
          profile?.registrationNumber ||
          `STU-${String(r._id).slice(-6).toUpperCase()}`,
        examDate,
        attendanceStatus: 'Present' as const,
        status: 'Appeared' as const,
        avatarInitial: studentName.charAt(0).toUpperCase() || 'S',
        avatarColor: 'bg-purple-100 text-purple-700',
      };
    });

    const qualifiedCount = results.filter((r) => r.resultStatus === 'Pass').length;
    const appearedCount = appearedStudents.length;
    const qualifiedPct =
      appearedCount > 0 ? Math.round((qualifiedCount / appearedCount) * 100) : 0;
    const avgScorePct =
      results.length > 0
        ? Math.round(
            results.reduce((sum, r) => sum + r.percentage, 0) / results.length,
          )
        : 0;

    const topResult =
      results.length > 0
        ? [...results].sort((a, b) => b.marksObtained - a.marksObtained)[0]
        : null;

    return {
      results,
      appearedStudents,
      summary: {
        appearedCount,
        qualifiedCount,
        qualifiedPercentage: `${qualifiedPct}% Qualified`,
        avgScore: `${avgScorePct}%`,
        meritStudentName: topResult ? topResult.studentName : '-',
        meritStudentScore: topResult
          ? `${topResult.marksObtained}/${topResult.totalMarks} (${topResult.percentage}%)`
          : 'No data',
      },
    };
  }

  private mapDtoToStudentDoc(
    schoolId: Types.ObjectId,
    dto: CreateSchoolStudentDto,
  ) {
    return {
      schoolId,
      studentName: dto.studentName.trim(),
      gender: dto.gender?.trim() ?? '',
      dob: dto.dob?.trim() ?? '',
      admissionNo: dto.admissionNo?.trim() ?? '',
      rollNumber: dto.rollNumber?.trim() ?? '',
      bloodGroup: dto.bloodGroup?.trim() ?? '',
      aadharNumber: dto.aadharNumber?.trim() ?? '',
      phone: dto.phone?.trim() ?? '',
      email: dto.email?.trim().toLowerCase() ?? '',
      className: dto.className?.trim() ?? '',
      section: dto.section?.trim() ?? '',
      academicYear: dto.academicYear?.trim() ?? '',
      guardianName: dto.guardianName?.trim() ?? '',
      relationship: dto.relationship?.trim() ?? '',
      guardianPhone: dto.guardianPhone?.trim() ?? '',
      guardianEmail: dto.guardianEmail?.trim().toLowerCase() ?? '',
      address: dto.address?.trim() ?? '',
      previousSchool: dto.previousSchool?.trim() ?? '',
      transportRequired: dto.transportRequired?.trim() ?? '',
      medicalCondition: dto.medicalCondition?.trim() ?? '',
      hasDevice: dto.hasDevice?.trim() ?? '',
      deviceTypes:
        dto.hasDevice?.trim() === 'No'
          ? []
          : Array.isArray(dto.deviceTypes)
            ? dto.deviceTypes.map((d) => d.trim()).filter(Boolean)
            : [],
      status: dto.status?.trim() || 'Active',
      isRegistered: dto.isRegistered ?? true,
    };
  }

  async createStudent(user: AuthUser, dto: CreateSchoolStudentDto) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const student = await this.studentModel.create(
      this.mapDtoToStudentDoc(schoolId, dto),
    );

    await this.logActivity(
      schoolId,
      `New student added - ${student.studentName}`,
      `Student ${student.studentName} (Class ${student.className || '-'}${student.section ? `-${student.section}` : ''}) was added.`,
      'student',
      'check',
    );

    return this.serializeStudent(student);
  }

  async bulkCreateStudents(
    user: AuthUser,
    dto: BulkCreateSchoolStudentsDto,
  ) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const existingAdmissions = await this.studentModel
      .find({ schoolId, admissionNo: { $ne: '' } })
      .select('admissionNo')
      .lean()
      .exec();

    const seenAdmissions = new Set(
      existingAdmissions
        .map((s) => s.admissionNo?.trim().toLowerCase())
        .filter((v): v is string => Boolean(v)),
    );

    const docs: ReturnType<SchoolAdminService['mapDtoToStudentDoc']>[] = [];
    const errors: Array<{ row: number; studentName: string; reason: string }> =
      [];

    dto.students.forEach((item, idx) => {
      const rowNumber = idx + 1;
      const name = item.studentName?.trim() ?? '';
      if (!name) {
        errors.push({
          row: rowNumber,
          studentName: '-',
          reason: 'Student name is required',
        });
        return;
      }

      const admissionKey = item.admissionNo?.trim().toLowerCase() ?? '';
      if (admissionKey) {
        if (seenAdmissions.has(admissionKey)) {
          errors.push({
            row: rowNumber,
            studentName: name,
            reason: `Duplicate admission number "${item.admissionNo?.trim()}"`,
          });
          return;
        }
        seenAdmissions.add(admissionKey);
      }

      docs.push(this.mapDtoToStudentDoc(schoolId, item));
    });

    const inserted =
      docs.length > 0
        ? await this.studentModel.insertMany(docs, { ordered: false })
        : [];

    if (inserted.length > 0) {
      await this.logActivity(
        schoolId,
        `Bulk uploaded ${inserted.length} student${inserted.length === 1 ? '' : 's'}`,
        `Imported ${inserted.length} student${inserted.length === 1 ? '' : 's'} via spreadsheet.`,
        'student',
        'check',
      );
    }

    return {
      insertedCount: inserted.length,
      skippedCount: errors.length,
      students: inserted.map((s) => this.serializeStudent(s)),
      errors,
    };
  }

  async updateStudent(
    user: AuthUser,
    id: string,
    dto: UpdateSchoolStudentDto,
  ) {
    if (!Types.ObjectId.isValid(id)) {
      throw new NotFoundException('Student not found');
    }
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const student = await this.studentModel
      .findOne({ _id: id, schoolId })
      .exec();

    if (student) {
      const stringFields = [
        'studentName',
        'gender',
        'dob',
        'admissionNo',
        'rollNumber',
        'bloodGroup',
        'aadharNumber',
        'phone',
        'className',
        'section',
        'academicYear',
        'guardianName',
        'relationship',
        'guardianPhone',
        'address',
        'previousSchool',
        'transportRequired',
        'medicalCondition',
        'hasDevice',
        'status',
      ] as const;

      for (const field of stringFields) {
        const val = dto[field];
        if (val !== undefined) {
          student[field] = val.trim();
        }
      }
      if (dto.email !== undefined) {
        student.email = dto.email.trim().toLowerCase();
      }
      if (dto.guardianEmail !== undefined) {
        student.guardianEmail = dto.guardianEmail.trim().toLowerCase();
      }
      if (dto.isRegistered !== undefined) {
        student.isRegistered = dto.isRegistered;
      }
      if (dto.hasDevice?.trim() === 'No') {
        student.deviceTypes = [];
      } else if (dto.deviceTypes !== undefined) {
        student.deviceTypes = dto.deviceTypes.map((d) => d.trim()).filter(Boolean);
      }

      await student.save();
      await this.logActivity(
        schoolId,
        `Student updated - ${student.studentName}`,
        `Student ${student.studentName} details were updated.`,
        'student',
        'check',
      );
      return this.serializeStudent(student);
    }

    const profile = await this.studentProfileModel
      .findOne({ _id: id, schoolId })
      .populate('userId', 'name email phone')
      .exec();
    if (!profile) {
      throw new NotFoundException('Student not found');
    }

    if (dto.studentName !== undefined && dto.studentName.trim()) {
      profile.fullName = dto.studentName.trim();
    }
    if (dto.dob !== undefined && dto.dob.trim()) {
      const parsedDob = new Date(dto.dob.trim());
      if (!Number.isNaN(parsedDob.getTime())) {
        profile.dateOfBirth = parsedDob;
      }
    }
    if (dto.rollNumber !== undefined) {
      profile.rollNumber = dto.rollNumber.trim();
    }
    if (dto.section !== undefined) {
      profile.section = dto.section.trim();
    }
    if (dto.academicYear !== undefined && /^\d{4}-\d{2}$/.test(dto.academicYear.trim())) {
      profile.academicYear = dto.academicYear.trim();
    }
    if (profile.guardian) {
      if (dto.guardianName !== undefined && dto.guardianName.trim()) {
        profile.guardian.name = dto.guardianName.trim();
      }
      if (dto.guardianPhone !== undefined && dto.guardianPhone.trim()) {
        profile.guardian.phone = dto.guardianPhone.trim();
      }
      if (dto.guardianEmail !== undefined) {
        profile.guardian.email = dto.guardianEmail.trim().toLowerCase();
      }
    }

    await profile.save();
    const p: any = profile.toObject();
    const studentName = p.userId?.name || p.fullName || 'Student';
    const initials = studentName
      .split(/\s+/)
      .map((part: string) => part[0] ?? '')
      .join('')
      .slice(0, 2)
      .toUpperCase();

    return {
      id: String(p._id),
      name: studentName,
      studentName,
      gender: '',
      dob: p.dateOfBirth ? new Date(p.dateOfBirth).toISOString().slice(0, 10) : '',
      admissionNo: `STU-${String(p._id).slice(-6).toUpperCase()}`,
      rollNumber: p.rollNumber || '-',
      bloodGroup: '',
      aadharNumber: '',
      phone: p.userId?.phone || p.guardian?.phone || '',
      email: p.userId?.email || '',
      className: p.academicClass ? `Class ${p.academicClass}` : '',
      section: p.section || '',
      academicYear: p.academicYear || '',
      guardianName: p.guardian?.name || '',
      relationship: p.guardian?.relation || 'Parent',
      guardianPhone: p.guardian?.phone || '',
      guardianEmail: p.guardian?.email || '',
      address: '',
      hasDevice: '',
      status: 'Active',
      avatarBg: 'bg-[#E8F0FE] text-[#1A73E8]',
      initials: initials || 'ST',
      isRegistered: true,
    };
  }

  async deleteStudent(user: AuthUser, id: string) {
    if (!Types.ObjectId.isValid(id)) {
      throw new NotFoundException('Student not found');
    }
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const deleted = await this.studentModel
      .findOneAndDelete({ _id: id, schoolId })
      .exec();

    if (deleted) {
      await this.logActivity(
        schoolId,
        `Student deleted - ${deleted.studentName}`,
        `Student ${deleted.studentName} was removed from the school roster.`,
        'student',
        'check',
      );
      return { id, deleted: true };
    }

    const detached = await this.studentProfileModel
      .updateOne({ _id: id, schoolId }, { $unset: { schoolId: '' } })
      .exec();
    if (detached.matchedCount === 0) {
      throw new NotFoundException('Student not found');
    }

    return { id, deleted: true };
  }

  async listExams(user: AuthUser) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;
    const exams = await this.examModel
      .find({ schoolId })
      .sort({ createdAt: -1 })
      .exec();

    return exams.map((e) => this.serializeExam(e));
  }

  async createExam(user: AuthUser, dto: CreateSchoolExamDto) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const schedule =
      dto.schedule?.trim() ||
      (dto.startTime && dto.endTime
        ? `${dto.startTime.trim()} - ${dto.endTime.trim()}`
        : '');

    const exam = await this.examModel.create({
      schoolId,
      examName: dto.examName.trim(),
      examCode: dto.examCode.trim().toUpperCase(),
      subject: dto.subject?.trim() ?? '',
      classes: dto.classes?.trim() ?? '',
      classSelectionType: dto.classSelectionType?.trim() ?? 'custom',
      selectedClasses: dto.selectedClasses ?? [],
      examDate: dto.examDate?.trim() ?? '',
      duration: dto.duration?.trim() ?? '',
      startTime: dto.startTime?.trim() ?? '',
      endTime: dto.endTime?.trim() ?? '',
      schedule,
      regStartDate: dto.regStartDate?.trim() ?? '',
      regEndDate: dto.regEndDate?.trim() ?? '',
      registrationEnds: dto.registrationEnds?.trim() || dto.regEndDate?.trim() || '',
      maxParticipants: dto.maxParticipants?.trim() ?? '',
      examFee: dto.examFee?.trim() ?? '',
      lateFee: dto.lateFee?.trim() ?? '',
      instructions: dto.instructions?.trim() ?? '',
      examPattern: dto.examPattern?.trim() ?? '',
      status: dto.status?.trim() || 'Open',
    });

    await this.logActivity(
      schoolId,
      `Exam created - ${exam.examName}`,
      `Exam ${exam.examName} (${exam.examCode}) was created.`,
      'creation',
      'check',
    );

    return this.serializeExam(exam);
  }

  async listRegistrations(user: AuthUser) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const [registrations, closedExams, students, profiles, schoolExams] =
      await Promise.all([
        this.registrationModel
          .find({ schoolId })
          .sort({ createdAt: -1 })
          .exec(),
        this.examModel
          .find({ schoolId, status: 'Closed' })
          .sort({ createdAt: -1 })
          .exec(),
        this.studentModel.find({ schoolId }).exec(),
        this.studentProfileModel.find({ schoolId }).exec(),
        this.examModel.find({ schoolId }).exec(),
      ]);

    const profileIds = profiles.map((profile) => profile._id as Types.ObjectId);
    const olympiadRegistrations = profileIds.length
      ? await this.olympiadRegistrationModel
          .find({ studentId: { $in: profileIds } })
          .sort({ registeredAt: -1 })
          .exec()
      : [];
    const olympiadIds = [
      ...new Set(olympiadRegistrations.map((registration) => String(registration.olympiadId))),
    ].map((id) => new Types.ObjectId(id));
    const [olympiads, officialExams] = await Promise.all([
      olympiadIds.length
        ? this.olympiadModel.find({ _id: { $in: olympiadIds } }).exec()
        : Promise.resolve([] as OlympiadDocument[]),
      olympiadIds.length
        ? this.officialExamModel
            .find({ olympiadId: { $in: olympiadIds } })
            .select({ olympiadId: 1, title: 1, startsAt: 1, endsAt: 1 })
            .exec()
        : Promise.resolve([] as ExamDocument[]),
    ]);

    const studentById = new Map(
      students.map((student) => [String(student._id), student]),
    );
    const studentByRoll = new Map<string, SchoolAdminStudentDocument>();
    for (const student of students) {
      const roll = student.rollNumber?.trim().toLowerCase();
      const admission = student.admissionNo?.trim().toLowerCase();
      if (roll) studentByRoll.set(roll, student);
      if (admission) studentByRoll.set(admission, student);
    }
    const profileById = new Map(
      profiles.map((profile) => [String(profile._id), profile]),
    );
    const profileByRoll = new Map<string, StudentProfileDocument>();
    for (const profile of profiles) {
      const roll = profile.rollNumber?.trim().toLowerCase();
      if (roll) profileByRoll.set(roll, profile);
    }
    const examById = new Map(schoolExams.map((exam) => [String(exam._id), exam]));
    const examByName = new Map(
      schoolExams.map((exam) => [exam.examName.trim().toLowerCase(), exam]),
    );
    const olympiadById = new Map(
      olympiads.map((olympiad) => [String(olympiad._id), olympiad]),
    );
    const officialExamsByOlympiad = new Map<string, ExamDocument[]>();
    for (const exam of officialExams) {
      const key = String(exam.olympiadId);
      const list = officialExamsByOlympiad.get(key) ?? [];
      list.push(exam);
      officialExamsByOlympiad.set(key, list);
    }

    const represented = new Set<string>();
    const rememberStudent = (
      student?: SchoolAdminStudentDocument,
      profile?: StudentProfileDocument,
      roll?: string,
    ) => {
      if (student) represented.add(`student:${String(student._id)}`);
      if (profile) represented.add(`profile:${String(profile._id)}`);
      const keys = [
        roll,
        student?.rollNumber,
        student?.admissionNo,
        profile?.rollNumber,
      ];
      for (const key of keys) {
        const normalized = key?.trim().toLowerCase();
        if (normalized) represented.add(`roll:${normalized}`);
      }
    };
    const alreadyListed = (
      student?: SchoolAdminStudentDocument,
      profile?: StudentProfileDocument,
      roll?: string,
    ) => {
      if (student && represented.has(`student:${String(student._id)}`)) return true;
      if (profile && represented.has(`profile:${String(profile._id)}`)) return true;
      const normalized = roll?.trim().toLowerCase();
      return Boolean(normalized && represented.has(`roll:${normalized}`));
    };

    const rows: Array<{
      id: string;
      studentId: string;
      studentName: string;
      className: string;
      section: string;
      examName: string;
      examSubject: string;
      schedule: string;
      registrationDate: string;
      academicYear: string;
      status: string;
      avatarBg: string;
    }> = [];

    for (const registration of registrations) {
      const createdAt = (registration as { createdAt?: Date }).createdAt ?? null;
      const registeredOn =
        parseLooseDate(registration.registrationDate) ?? createdAt;
      const roll = registration.studentId?.trim().toLowerCase();
      const student = registration.studentRecordId
        ? studentById.get(String(registration.studentRecordId))
        : roll
          ? studentByRoll.get(roll)
          : undefined;
      const profile = roll ? profileByRoll.get(roll) : undefined;
      const exam = registration.examRecordId
        ? examById.get(String(registration.examRecordId))
        : examByName.get(registration.examName.trim().toLowerCase());
      rememberStudent(student, profile, registration.studentId);
      rows.push({
        id: registration.id,
        studentId: registration.studentId || student?.rollNumber || student?.admissionNo || '',
        studentName: registration.studentName || student?.studentName || profile?.fullName || '',
        className: displayClassName(
          registration.className || student?.className || profile?.academicClass,
        ),
        section: student?.section?.trim() || profile?.section?.trim() || '',
        examName: registration.examName,
        examSubject: exam?.subject ?? '',
        schedule: registration.schedule?.trim() || exam?.schedule?.trim() || exam?.examDate || '',
        registrationDate: registeredOn ? formatDay(registeredOn) : registration.registrationDate,
        academicYear: resolveAcademicYear(
          student?.academicYear || profile?.academicYear,
          registeredOn,
        ),
        status: registrationStatusLabel(registration.status),
        avatarBg: 'bg-blue-100 text-blue-700',
      });
    }

    for (const registration of olympiadRegistrations) {
      const profile = profileById.get(String(registration.studentId));
      if (!profile) continue;
      const olympiad = olympiadById.get(String(registration.olympiadId));
      const papers = officialExamsByOlympiad.get(String(registration.olympiadId)) ?? [];
      const earliest = [...papers].sort(
        (left, right) => left.startsAt.getTime() - right.startsAt.getTime(),
      )[0];
      const roll = profile.rollNumber?.trim().toLowerCase();
      const student = roll ? studentByRoll.get(roll) : undefined;
      const registeredOn = registration.registeredAt ?? (registration as { createdAt?: Date }).createdAt ?? null;
      rememberStudent(student, profile, profile.rollNumber);
      rows.push({
        id: `olympiad-${registration.id}`,
        studentId: profile.rollNumber?.trim() || student?.rollNumber || profile.id,
        studentName: profile.fullName || student?.studentName || '',
        className: displayClassName(profile.academicClass || student?.className),
        section: profile.section?.trim() || student?.section?.trim() || '',
        examName: olympiad?.name || earliest?.title || 'Olympiad',
        examSubject: [olympiad?.name, ...papers.map((paper) => paper.title)]
          .filter((value): value is string => Boolean(value))
          .join(' '),
        schedule: earliest
          ? `${formatDay(earliest.startsAt)} - ${formatDay(earliest.endsAt)}`
          : olympiad
            ? `${formatDay(olympiad.registrationStartsAt)} - ${formatDay(olympiad.registrationEndsAt)}`
            : '',
        registrationDate: registeredOn ? formatDay(registeredOn) : '',
        academicYear: resolveAcademicYear(
          olympiad?.academicYear || profile.academicYear || student?.academicYear,
          registeredOn,
        ),
        status: registrationStatusLabel(registration.status),
        avatarBg: 'bg-blue-100 text-blue-700',
      });
    }

    for (const student of students) {
      if (student.isRegistered === false) continue;
      if (alreadyListed(student, undefined, student.rollNumber || student.admissionNo)) continue;
      const createdAt = (student as { createdAt?: Date }).createdAt ?? null;
      rememberStudent(student, undefined, student.rollNumber || student.admissionNo);
      rows.push({
        id: `student-${student.id}`,
        studentId: student.rollNumber || student.admissionNo || student.id,
        studentName: student.studentName,
        className: displayClassName(student.className),
        section: student.section?.trim() || '',
        examName: '',
        examSubject: '',
        schedule: '',
        registrationDate: createdAt ? formatDay(createdAt) : '',
        academicYear: resolveAcademicYear(student.academicYear, createdAt),
        status: 'Registered',
        avatarBg: 'bg-blue-100 text-blue-700',
      });
    }

    for (const profile of profiles) {
      const roll = profile.rollNumber || '';
      if (alreadyListed(undefined, profile, roll)) continue;
      const createdAt = (profile as { createdAt?: Date }).createdAt ?? null;
      rows.push({
        id: `profile-${profile.id}`,
        studentId: roll || profile.id,
        studentName: profile.fullName,
        className: displayClassName(profile.academicClass),
        section: profile.section?.trim() || '',
        examName: '',
        examSubject: '',
        schedule: '',
        registrationDate: createdAt ? formatDay(createdAt) : '',
        academicYear: resolveAcademicYear(profile.academicYear, createdAt),
        status: 'Registered',
        avatarBg: 'bg-blue-100 text-blue-700',
      });
    }

    return {
      registrations: rows,
      closedExams: closedExams.map((e) => ({
        id: e.id,
        badgeText: e.examCode.slice(0, 4).toUpperCase(),
        badgeBg: 'bg-[#6B46C1] text-white',
        examName: e.examName,
        subtitle: e.subject || e.examPattern || 'School Examination',
        code: e.examCode,
        classes: e.classes || '-',
        category: e.subject || 'General',
        categoryBg: 'bg-purple-100/80 text-purple-700',
        registrationPeriod:
          e.regStartDate && e.regEndDate
            ? `${e.regStartDate} - ${e.regEndDate}`
            : e.registrationEnds || '-',
        closedOn: e.registrationEnds || e.regEndDate || '-',
        totalRegistrations: 0,
        status: 'Closed',
      })),
    };
  }

  async createRegistration(
    user: AuthUser,
    dto: CreateSchoolExamRegistrationDto,
  ) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const reg = await this.registrationModel.create({
      schoolId,
      studentRecordId:
        dto.studentRecordId && Types.ObjectId.isValid(dto.studentRecordId)
          ? new Types.ObjectId(dto.studentRecordId)
          : undefined,
      studentId: dto.studentId?.trim() ?? '',
      studentName: dto.studentName.trim(),
      className: dto.className?.trim() ?? '',
      examRecordId:
        dto.examRecordId && Types.ObjectId.isValid(dto.examRecordId)
          ? new Types.ObjectId(dto.examRecordId)
          : undefined,
      examName: dto.examName.trim(),
      schedule: dto.schedule?.trim() ?? '',
      registrationDate:
        dto.registrationDate?.trim() || new Date().toLocaleDateString('en-GB'),
      status: dto.status?.trim() || 'Registered',
    });

    await this.logActivity(
      schoolId,
      `Exam registration added - ${reg.studentName}`,
      `${reg.studentName} registered for ${reg.examName}.`,
      'approval',
      'check',
    );

    return {
      id: reg.id,
      studentId: reg.studentId,
      studentName: reg.studentName,
      className: reg.className,
      examName: reg.examName,
      schedule: reg.schedule,
      registrationDate: reg.registrationDate,
      status: reg.status,
      avatarBg: 'bg-blue-100 text-blue-700',
    };
  }

  async updateRegistrationStatus(
    user: AuthUser,
    registrationId: string,
    dto: UpdateSchoolExamRegistrationStatusDto,
  ) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    if (!Types.ObjectId.isValid(registrationId)) {
      throw new NotFoundException('Registration not found');
    }

    const updated = await this.registrationModel
      .findOneAndUpdate(
        { _id: registrationId, schoolId },
        { status: dto.status.trim() },
        { new: true },
      )
      .exec();

    if (!updated) {
      throw new NotFoundException('Registration not found');
    }

    return {
      id: updated.id,
      status: updated.status,
    };
  }

  async getSettings(user: AuthUser) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const [settings, activities] = await Promise.all([
      this.settingsModel.findOne({ schoolId }).exec(),
      this.activityModel
        .find({ schoolId })
        .sort({ createdAt: -1 })
        .limit(20)
        .exec(),
    ]);

    return {
      profile: {
        schoolName: school.name,
        schoolCode: school.code,
        principalName: settings?.principalName ?? '',
        address: this.formatAddress(school, settings?.addressText),
        email: school.email,
        phone: school.phone ?? '',
        website: settings?.website ?? '',
      },
      notifications: settings?.notifications ?? [],
      twoFactorEnabled: settings?.twoFactorEnabled ?? false,
      activities: activities.map((act) => ({
        id: act.id,
        title: act.title,
        description: act.description,
        iconType: act.iconType,
        createdAt: (act as unknown as { createdAt?: Date }).createdAt,
      })),
    };
  }

  async updateProfileSettings(
    user: AuthUser,
    dto: UpdateSchoolProfileSettingsDto,
  ) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    if (dto.schoolName?.trim()) {
      school.name = dto.schoolName.trim();
    }
    if (dto.email?.trim()) {
      school.email = dto.email.trim().toLowerCase();
    }
    if (dto.phone !== undefined) {
      const digits = dto.phone.replace(/\D/g, '');
      const normalized =
        digits.length === 12 && digits.startsWith('91')
          ? digits.slice(2)
          : digits;
      if (/^[6-9]\d{9}$/.test(normalized)) {
        school.phone = normalized;
      }
    }
    if (dto.address !== undefined && dto.address.trim()) {
      school.address = {
        ...school.address,
        line1: dto.address.trim().slice(0, 200),
      };
    }

    await school.save();

    const settings = await this.settingsModel
      .findOneAndUpdate(
        { schoolId },
        {
          $set: {
            ...(dto.principalName !== undefined
              ? { principalName: dto.principalName.trim() }
              : {}),
            ...(dto.website !== undefined
              ? { website: dto.website.trim() }
              : {}),
            ...(dto.address !== undefined
              ? { addressText: dto.address.trim() }
              : {}),
          },
        },
        { upsert: true, new: true },
      )
      .exec();

    await this.logActivity(
      schoolId,
      'Profile Updated',
      'School profile information was updated.',
      'update',
      'check',
    );

    return {
      schoolName: school.name,
      schoolCode: school.code,
      principalName: settings.principalName,
      address: this.formatAddress(school, settings.addressText),
      email: school.email,
      phone: school.phone ?? '',
      website: settings.website,
    };
  }

  async updatePreferences(user: AuthUser, dto: UpdateSchoolPreferencesDto) {
    const school = await this.resolveSchool(user);
    const schoolId = school._id as Types.ObjectId;

    const update: Record<string, unknown> = {};
    if (dto.notifications !== undefined) {
      update.notifications = dto.notifications;
    }
    if (dto.twoFactorEnabled !== undefined) {
      update.twoFactorEnabled = dto.twoFactorEnabled;
    }

    const settings = await this.settingsModel
      .findOneAndUpdate({ schoolId }, { $set: update }, { upsert: true, new: true })
      .exec();

    if (dto.notifications !== undefined) {
      await this.logActivity(
        schoolId,
        'Notification Preferences Updated',
        'Notification settings were modified.',
        'update',
        'bell',
      );
    }
    if (dto.twoFactorEnabled !== undefined) {
      await this.logActivity(
        schoolId,
        dto.twoFactorEnabled
          ? 'Two-Factor Authentication Enabled'
          : 'Two-Factor Authentication Disabled',
        'Security settings were updated.',
        'update',
        'lock',
      );
    }

    return {
      notifications: settings.notifications,
      twoFactorEnabled: settings.twoFactorEnabled,
    };
  }

  private serializeStudent(s: SchoolAdminStudentDocument) {
    const initials = (s.studentName || 'ST')
      .split(/\s+/)
      .map((part) => part[0] ?? '')
      .join('')
      .slice(0, 2)
      .toUpperCase();

    return {
      id: s.id,
      name: s.studentName,
      studentName: s.studentName,
      gender: s.gender,
      dob: s.dob,
      admissionNo: s.admissionNo,
      rollNumber: s.rollNumber,
      bloodGroup: s.bloodGroup,
      aadharNumber: s.aadharNumber,
      phone: s.phone,
      email: s.email,
      className: s.className,
      section: s.section,
      academicYear: s.academicYear,
      guardianName: s.guardianName,
      relationship: s.relationship,
      guardianPhone: s.guardianPhone,
      guardianEmail: s.guardianEmail,
      address: s.address,
      previousSchool: s.previousSchool,
      transportRequired: s.transportRequired,
      medicalCondition: s.medicalCondition,
      hasDevice: s.hasDevice,
      deviceTypes: s.deviceTypes ?? [],
      status: s.status,
      avatarBg: 'bg-[#E8F0FE] text-[#1A73E8]',
      initials: initials || 'ST',
      isRegistered: s.isRegistered,
    };
  }

  private serializeExam(e: SchoolAdminExamDocument) {
    return {
      id: e.id,
      examName: e.examName,
      examCode: e.examCode,
      subject: e.subject,
      classes: e.classes,
      classSelectionType: e.classSelectionType,
      selectedClasses: e.selectedClasses,
      examDate: e.examDate,
      duration: e.duration,
      startTime: e.startTime,
      endTime: e.endTime,
      schedule: e.schedule,
      regStartDate: e.regStartDate,
      regEndDate: e.regEndDate,
      registrationEnds: e.registrationEnds,
      maxParticipants: e.maxParticipants,
      examFee: e.examFee,
      lateFee: e.lateFee,
      instructions: e.instructions,
      examPattern: e.examPattern,
      daysLeft: e.registrationEnds ? 'Open' : '-',
      status: e.status,
    };
  }
}
