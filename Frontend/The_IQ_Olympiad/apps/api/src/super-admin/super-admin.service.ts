import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectModel } from '@nestjs/mongoose';
import { Model, Types } from 'mongoose';

import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { SchoolStatus } from '../common/enums/school-status.enum.js';
import {
  ExamAttempt,
  type ExamAttemptDocument,
} from '../exam-attempts/schemas/exam-attempt.schema.js';
import {
  SchoolAdminStudent,
  type SchoolAdminStudentDocument,
} from '../school-admin/schemas/school-student.schema.js';
import { School, type SchoolDocument } from '../schools/schemas/school.schema.js';
import {
  StudentProfile,
  type StudentProfileDocument,
} from '../students/schemas/student-profile.schema.js';
import { User, type UserDocument } from '../users/schemas/user.schema.js';
import type {
  CreateSuperAdminOlympiadDto,
  CreateSuperAdminSchoolDto,
  CreateSuperAdminStudentDto,
  UpdateSuperAdminOlympiadStatusDto,
  UpdateSuperAdminSchoolStatusDto,
  UpdateSuperAdminSettingsDto,
} from './dto/super-admin.dto.js';
import {
  SuperAdminOlympiad,
  type SuperAdminOlympiadDocument,
} from './schemas/super-admin-olympiad.schema.js';
import {
  SuperAdminSettings,
  type SuperAdminSettingsDocument,
} from './schemas/super-admin-settings.schema.js';

const AVATAR_BGS = [
  'bg-emerald-100 text-emerald-700',
  'bg-blue-100 text-blue-700',
  'bg-purple-100 text-purple-700',
  'bg-amber-100 text-amber-700',
  'bg-pink-100 text-pink-700',
  'bg-cyan-100 text-cyan-700',
];

function mapSchoolStatusToUi(status?: string): 'Active' | 'Inactive' | 'Pending' {
  const s = (status ?? '').toLowerCase();
  if (s === 'inactive' || s === 'suspended') return 'Inactive';
  if (s === 'pending') return 'Pending';
  return 'Active';
}

function mapUiStatusToSchoolStatus(status?: string): SchoolStatus {
  const s = (status ?? '').toLowerCase();
  if (s === 'inactive') return SchoolStatus.INACTIVE;
  if (s === 'pending') return SchoolStatus.PENDING;
  return SchoolStatus.ACTIVE;
}

@Injectable()
export class SuperAdminService {
  constructor(
    @InjectModel(School.name)
    private readonly schoolModel: Model<SchoolDocument>,
    @InjectModel(ExamAttempt.name)
    private readonly examAttemptModel: Model<ExamAttemptDocument>,
    @InjectModel(SchoolAdminStudent.name)
    private readonly schoolAdminStudentModel: Model<SchoolAdminStudentDocument>,
    @InjectModel(StudentProfile.name)
    private readonly studentProfileModel: Model<StudentProfileDocument>,
    @InjectModel(User.name)
    private readonly userModel: Model<UserDocument>,
    @InjectModel(SuperAdminOlympiad.name)
    private readonly olympiadModel: Model<SuperAdminOlympiadDocument>,
    @InjectModel(SuperAdminSettings.name)
    private readonly settingsModel: Model<SuperAdminSettingsDocument>,
  ) {}

  async getDashboard() {
    const [
      totalSchools,
      schoolAdminStudentsCount,
      studentProfilesCount,
      activeOlympiadsCount,
      upcomingOlympiadsCount,
    ] = await Promise.all([
      this.schoolModel.countDocuments().exec(),
      this.schoolAdminStudentModel.countDocuments().exec(),
      this.studentProfileModel.countDocuments().exec(),
      this.olympiadModel.countDocuments({ status: 'Active' }).exec(),
      this.olympiadModel.countDocuments({ status: 'Upcoming' }).exec(),
    ]);

    return {
      totalSchools,
      totalStudents: schoolAdminStudentsCount + studentProfilesCount,
      practiceSeries: 0,
      activeExams: activeOlympiadsCount,
      upcomingExams: upcomingOlympiadsCount,
    };
  }

  async listSchools() {
    const schools = await this.schoolModel
      .find()
      .sort({ createdAt: -1 })
      .lean()
      .exec();

    const studentCounts = await this.schoolAdminStudentModel
      .aggregate<{ _id: Types.ObjectId; count: number }>([
        { $group: { _id: '$schoolId', count: { $sum: 1 } } },
      ])
      .exec();

    const countBySchoolId = new Map<string, number>();
    for (const row of studentCounts) {
      if (row._id) {
        countBySchoolId.set(String(row._id), row.count);
      }
    }

    return schools.map((school, idx) => {
      const id = String(school._id);
      const city = school.address?.city ?? '';
      const state = school.address?.state ?? '';
      const location = [city, state].filter(Boolean).join(', ') || 'India';
      return {
        id,
        num: idx + 1,
        name: school.name,
        code: school.code,
        admin: 'School Admin',
        email: school.email,
        phone: school.phone || '',
        location,
        branch: school.branch || 'Main Branch',
        students: String(countBySchoolId.get(id) ?? 0),
        exams: '0',
        status: mapSchoolStatusToUi(school.status),
        avatarBg: AVATAR_BGS[idx % AVATAR_BGS.length],
      };
    });
  }

  async createSchool(dto: CreateSuperAdminSchoolDto) {
    const rawCode = (dto.code || `SCH${Date.now().toString().slice(-6)}`)
      .toUpperCase()
      .replace(/[^A-Z0-9-]/g, '');
    const code = rawCode.length >= 6 ? rawCode.slice(0, 20) : `${rawCode}000000`.slice(0, 6);

    const [parsedCity, parsedState] = (dto.location || '')
      .split(',')
      .map((s) => s.trim());

    const created = await this.schoolModel.create({
      name: dto.name.trim(),
      code,
      branch: dto.branch?.trim() || 'Main Branch',
      email: (dto.email || `${code.toLowerCase()}@school.local`).toLowerCase().trim(),
      phone: dto.phone?.trim() || undefined,
      status: mapUiStatusToSchoolStatus(dto.status),
      address: {
        city: dto.city?.trim() || parsedCity || 'India',
        state: dto.state?.trim() || parsedState || undefined,
        country: 'India',
      },
    });

    const id = String(created._id);
    const location = [created.address?.city, created.address?.state]
      .filter(Boolean)
      .join(', ');

    return {
      id,
      num: 1,
      name: created.name,
      code: created.code,
      admin: dto.admin?.trim() || 'School Admin',
      email: created.email,
      phone: created.phone || '',
      location: location || 'India',
      branch: created.branch || 'Main Branch',
      students: '0',
      exams: '0',
      status: mapSchoolStatusToUi(created.status),
      avatarBg: AVATAR_BGS[0],
    };
  }

  async updateSchoolStatus(id: string, dto: UpdateSuperAdminSchoolStatusDto) {
    const updated = await this.schoolModel
      .findByIdAndUpdate(
        id,
        { status: mapUiStatusToSchoolStatus(dto.status) },
        { new: true },
      )
      .exec();

    if (!updated) {
      throw new NotFoundException('School not found');
    }

    return {
      id: String(updated._id),
      status: mapSchoolStatusToUi(updated.status),
    };
  }

  async listStudents() {
    const [schoolStudents, studentProfiles, schools] = await Promise.all([
      this.schoolAdminStudentModel.find().sort({ createdAt: -1 }).lean().exec(),
      this.studentProfileModel
        .find()
        .populate('userId', 'name email')
        .sort({ createdAt: -1 })
        .lean()
        .exec(),
      this.schoolModel.find().select('_id name').lean().exec(),
    ]);

    const schoolNameById = new Map<string, string>();
    for (const s of schools) {
      schoolNameById.set(String(s._id), s.name);
    }

    const active: any[] = [];
    const inactive: any[] = [];

    schoolStudents.forEach((st: any, idx) => {
      const name = st.studentName || 'Student';
      const initials = name
        .split(' ')
        .map((p: string) => p[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);

      const record = {
        id: String(st._id),
        sNo: idx + 1,
        initials: initials || 'ST',
        name,
        regId: st.admissionNo || `REG-${String(st._id).slice(-6).toUpperCase()}`,
        rollNo: st.rollNumber || '-',
        className: st.className || '-',
        schoolName: schoolNameById.get(String(st.schoolId)) || 'School',
        olympiad: 'IQ Olympiad',
        registeredOn: st.createdAt
          ? new Date(st.createdAt).toLocaleDateString('en-GB', {
              day: '2-digit',
              month: 'short',
              year: 'numeric',
            })
          : '-',
        avatarBg: `${AVATAR_BGS[idx % AVATAR_BGS.length]} font-bold`,
      };

      if ((st.status || 'Active').toLowerCase() === 'inactive') {
        inactive.push(record);
      } else {
        active.push(record);
      }
    });

    studentProfiles.forEach((sp: any, idx: number) => {
      const name = sp.userId?.name || sp.fullName || 'Student';
      const initials = name
        .split(' ')
        .map((p: string) => p[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);

      active.push({
        id: String(sp._id),
        sNo: active.length + 1,
        initials: initials || 'ST',
        name,
        regId: sp.registrationNumber || `STU-${String(sp._id).slice(-6).toUpperCase()}`,
        rollNo: sp.rollNumber || '-',
        className: sp.studentClass ? `Class ${sp.studentClass}` : '-',
        schoolName: sp.schoolId ? schoolNameById.get(String(sp.schoolId)) || 'School' : 'Independent',
        olympiad: 'IQ Olympiad',
        registeredOn: sp.createdAt
          ? new Date(sp.createdAt).toLocaleDateString('en-GB', {
              day: '2-digit',
              month: 'short',
              year: 'numeric',
            })
          : '-',
        avatarBg: `${AVATAR_BGS[(idx + 2) % AVATAR_BGS.length]} font-bold`,
      });
    });

    return {
      total: active.length + inactive.length,
      active,
      inactive,
    };
  }

  async createStudent(dto: CreateSuperAdminStudentDto) {
    let schoolId: Types.ObjectId | undefined;
    if (dto.schoolName) {
      const matched = await this.schoolModel
        .findOne({ name: new RegExp(`^${dto.schoolName.trim()}$`, 'i') })
        .select('_id')
        .lean()
        .exec();
      if (matched) {
        schoolId = matched._id as Types.ObjectId;
      }
    }

    if (!schoolId) {
      const firstSchool = await this.schoolModel.findOne().select('_id').lean().exec();
      schoolId = (firstSchool?._id as Types.ObjectId) ?? new Types.ObjectId();
    }

    const created = await this.schoolAdminStudentModel.create({
      schoolId,
      studentName: dto.name.trim(),
      email: dto.email?.trim() || '',
      phone: dto.phone?.trim() || '',
      className: dto.className?.trim() || 'Class 8',
      rollNumber: dto.rollNo?.trim() || `ROLL${Date.now().toString().slice(-4)}`,
      aadharNumber: dto.aadharNumber?.trim() || '',
      hasDevice: dto.hasDevice?.trim() || '',
      deviceTypes:
        dto.hasDevice?.trim() === 'No'
          ? []
          : Array.isArray(dto.deviceTypes)
            ? dto.deviceTypes.map((d) => d.trim()).filter(Boolean)
            : [],
      admissionNo: dto.regId?.trim() || `REG${Date.now().toString().slice(-6)}`,
      status: dto.status || 'Active',
    });

    const initials = created.studentName
      .split(' ')
      .map((p: string) => p[0])
      .join('')
      .toUpperCase()
      .slice(0, 2);

    return {
      id: String(created._id),
      sNo: 1,
      initials: initials || 'ST',
      name: created.studentName,
      regId: created.admissionNo,
      rollNo: created.rollNumber,
      className: created.className,
      schoolName: dto.schoolName?.trim() || 'School',
      olympiad: dto.olympiad?.trim() || 'IQ Olympiad',
      registeredOn: new Date().toLocaleDateString('en-GB', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      }),
      avatarBg: 'bg-purple-100 text-purple-700 font-bold',
    };
  }

  async listOlympiads() {
    const items = await this.olympiadModel
      .find()
      .sort({ createdAt: -1 })
      .lean()
      .exec();

    return items.map((item) => ({
      id: String(item._id),
      name: item.name,
      subtitle: item.subtitle || '',
      code: item.code,
      classes: item.classes || '1 - 12',
      category: item.category || 'General',
      categoryColor: item.categoryColor || 'bg-purple-100/70 text-purple-600',
      status: item.status,
      registrations: item.status === 'Upcoming' ? null : item.registrations ?? 0,
      avatarCode: item.avatarCode || item.code.slice(0, 4),
      avatarBg: item.avatarBg || 'bg-[#3B1EAE] text-white',
      startDate: item.startDate,
      startTime: item.startTime,
      regEndDate: item.regEndDate,
      regEndTime: item.regEndTime,
      completedDate: item.completedDate,
      completedTime: item.completedTime,
    }));
  }

  async createOlympiad(dto: CreateSuperAdminOlympiadDto) {
    const created = await this.olympiadModel.create({
      name: dto.name.trim(),
      subtitle: dto.subtitle?.trim() || '',
      code: dto.code.trim().toUpperCase(),
      classes: dto.classes?.trim() || '1 - 12',
      category: dto.category?.trim() || 'General',
      categoryColor: dto.categoryColor || 'bg-purple-100/70 text-purple-600',
      status: dto.status || 'Active',
      registrations: 0,
      avatarCode: dto.avatarCode || dto.code.trim().toUpperCase().slice(0, 4),
      avatarBg: dto.avatarBg || 'bg-[#3B1EAE] text-white',
      startDate: dto.startDate,
      startTime: dto.startTime,
      regEndDate: dto.regEndDate,
      regEndTime: dto.regEndTime,
    });

    return {
      id: String(created._id),
      name: created.name,
      subtitle: created.subtitle,
      code: created.code,
      classes: created.classes,
      category: created.category,
      categoryColor: created.categoryColor,
      status: created.status,
      registrations: created.status === 'Upcoming' ? null : 0,
      avatarCode: created.avatarCode,
      avatarBg: created.avatarBg,
      startDate: created.startDate,
      startTime: created.startTime,
      regEndDate: created.regEndDate,
      regEndTime: created.regEndTime,
    };
  }

  async updateOlympiadStatus(id: string, dto: UpdateSuperAdminOlympiadStatusDto) {
    const updated = await this.olympiadModel
      .findByIdAndUpdate(id, { status: dto.status }, { new: true })
      .exec();

    if (!updated) {
      throw new NotFoundException('Olympiad not found');
    }

    return {
      id: String(updated._id),
      status: updated.status,
    };
  }

  async getResults() {
    const [studentsData, attempts, olympiads] = await Promise.all([
      this.listStudents(),
      this.examAttemptModel
        .find()
        .populate({
          path: 'studentId',
          populate: [
            { path: 'userId', select: 'name email' },
            { path: 'schoolId', select: 'name address' },
          ],
        })
        .sort({ totalScore: -1 })
        .lean()
        .exec(),
      this.olympiadModel.find().sort({ createdAt: -1 }).lean().exec(),
    ]);

    const combinedStudents = [...studentsData.active, ...studentsData.inactive];

    const allStudents = combinedStudents.map((st, idx) => ({
      id: st.id,
      sNo: idx + 1,
      studentName: st.name,
      avatarInitials: st.initials,
      registrationId: st.regId,
      rollNo: st.rollNo,
      schoolName: st.schoolName,
      schoolLocation: 'India',
      classNum: st.className.replace(/^Class\s+/i, '') || '-',
      olympiadsRegistered: 1,
      status: 'Active' as const,
    }));

    const registeredStudents = combinedStudents.map((st, idx) => ({
      id: st.id,
      sNo: idx + 1,
      studentName: st.name,
      avatarInitials: st.initials,
      registrationId: st.regId,
      rollNo: st.rollNo,
      schoolName: st.schoolName,
      schoolLocation: 'India',
      classNum: st.className.replace(/^Class\s+/i, '') || '-',
      registeredOn: st.registeredOn,
      status: 'Registered' as const,
    }));

    const rankSheet = attempts.map((att: any, idx: number) => {
      const studentName = att.studentId?.userId?.name || 'Student';
      const initials = studentName
        .split(' ')
        .map((p: string) => p[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);
      const totalMarks = att.totalMarks || 100;
      const totalScore = att.totalScore || 0;
      const pct = totalMarks > 0 ? (totalScore / totalMarks) * 100 : 0;

      return {
        id: String(att._id),
        rank: idx + 1,
        studentName,
        avatarInitials: initials || 'ST',
        avatarBg: 'bg-purple-100 text-purple-700',
        registrationId:
          att.studentId?.registrationNumber ||
          `REG-${String(att._id).slice(-6).toUpperCase()}`,
        rollNo: att.studentId?.rollNumber || '-',
        schoolName: att.studentId?.schoolId?.name || 'Independent',
        schoolLocation: att.studentId?.schoolId?.address?.city || 'India',
        classNum: att.studentId?.studentClass
          ? String(att.studentId.studentClass)
          : '-',
        score: `${totalScore} / ${totalMarks}`,
        percentage: `${pct.toFixed(2)}%`,
        status: pct >= 50 ? ('Qualified' as const) : ('Not Qualified' as const),
      };
    });

    const meritList = rankSheet
      .filter((r) => parseFloat(r.percentage) >= 60)
      .map((r, idx) => {
        const pctVal = parseFloat(r.percentage);
        const medal: 'Gold' | 'Silver' | 'Bronze' =
          pctVal >= 85 ? 'Gold' : pctVal >= 75 ? 'Silver' : 'Bronze';
        return {
          id: r.id,
          rank: idx + 1,
          studentName: r.studentName,
          avatarInitials: r.avatarInitials,
          registrationId: r.registrationId,
          rollNo: r.rollNo,
          schoolName: r.schoolName,
          schoolLocation: r.schoolLocation,
          classNum: r.classNum,
          score: r.score,
          percentage: r.percentage,
          medal,
        };
      });

    const publishedResults = olympiads
      .filter((o) => o.status === 'Completed')
      .map((o, idx) => ({
        id: String(o._id),
        sNo: idx + 1,
        olympiadName: o.name,
        examCode: o.code,
        classRange: o.classes || '1 - 12',
        participatedStudents: o.registrations ?? 0,
        publishedOn: o.completedDate || '-',
        publishedBy: 'Super Admin',
        iconBg: 'bg-purple-100/80',
        iconColor: 'text-purple-600',
      }));

    return {
      allStudents,
      registeredStudents,
      rankSheet,
      meritList,
      publishedResults,
    };
  }

  async getSettings(user: AuthUser) {
    const [adminUser, settings] = await Promise.all([
      this.userModel.findById(user.userId).lean().exec(),
      this.settingsModel.findOne({ key: 'default' }).lean().exec(),
    ]);

    return {
      profile: {
        name: adminUser?.name || 'Super Admin',
        email: adminUser?.email || '',
      },
      platform: {
        platformName: settings?.platformName || 'The IQ Olympiad',
        supportEmail: settings?.supportEmail || '',
        supportPhone: settings?.supportPhone || '',
        logoIcon: settings?.logoIcon || 'GraduationCap',
        logoBgColor: settings?.logoBgColor || '#6332ec',
      },
    };
  }

  async updateSettings(user: AuthUser, dto: UpdateSuperAdminSettingsDto) {
    if (dto.name !== undefined || dto.email !== undefined) {
      const userUpdate: Record<string, string> = {};
      if (dto.name?.trim()) userUpdate.name = dto.name.trim();
      if (dto.email?.trim()) userUpdate.email = dto.email.trim().toLowerCase();
      if (Object.keys(userUpdate).length > 0) {
        await this.userModel.findByIdAndUpdate(user.userId, userUpdate).exec();
      }
    }

    const platformUpdate: Record<string, string> = {};
    if (dto.platformName !== undefined) platformUpdate.platformName = dto.platformName.trim();
    if (dto.supportEmail !== undefined) platformUpdate.supportEmail = dto.supportEmail.trim();
    if (dto.supportPhone !== undefined) platformUpdate.supportPhone = dto.supportPhone.trim();
    if (dto.logoIcon !== undefined) platformUpdate.logoIcon = dto.logoIcon;
    if (dto.logoBgColor !== undefined) platformUpdate.logoBgColor = dto.logoBgColor;

    if (Object.keys(platformUpdate).length > 0) {
      await this.settingsModel
        .findOneAndUpdate(
          { key: 'default' },
          { $set: platformUpdate },
          { upsert: true, new: true },
        )
        .exec();
    }

    return this.getSettings(user);
  }
}
