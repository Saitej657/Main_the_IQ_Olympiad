import { Module } from '@nestjs/common';
import { MongooseModule } from '@nestjs/mongoose';

import {
  ExamAttempt,
  ExamAttemptSchema,
} from '../exam-attempts/schemas/exam-attempt.schema.js';
import { Exam, ExamSchema } from '../exams/schemas/exam.schema.js';
import { Olympiad, OlympiadSchema } from '../olympiads/schemas/olympiad.schema.js';
import {
  OlympiadRegistration,
  OlympiadRegistrationSchema,
} from '../registrations/schemas/olympiad-registration.schema.js';
import { SchoolMembershipsModule } from '../school-memberships/school-memberships.module.js';
import {
  DemoExamResult,
  DemoExamResultSchema,
} from '../questions/schemas/demo-exam-result.schema.js';
import { School, SchoolSchema } from '../schools/schemas/school.schema.js';
import {
  StudentProfile,
  StudentProfileSchema,
} from '../students/schemas/student-profile.schema.js';
import { SchoolAdminController } from './school-admin.controller.js';
import { SchoolAdminService } from './school-admin.service.js';
import {
  SchoolAdminActivity,
  SchoolAdminActivitySchema,
} from './schemas/school-activity.schema.js';
import {
  SchoolAdminExamRegistration,
  SchoolAdminExamRegistrationSchema,
} from './schemas/school-exam-registration.schema.js';
import {
  SchoolAdminExam,
  SchoolAdminExamSchema,
} from './schemas/school-exam.schema.js';
import {
  SchoolAdminSettings,
  SchoolAdminSettingsSchema,
} from './schemas/school-settings.schema.js';
import {
  SchoolAdminStudent,
  SchoolAdminStudentSchema,
} from './schemas/school-student.schema.js';

@Module({
  imports: [
    MongooseModule.forFeature([
      { name: School.name, schema: SchoolSchema },
      { name: StudentProfile.name, schema: StudentProfileSchema },
      { name: DemoExamResult.name, schema: DemoExamResultSchema },
      { name: ExamAttempt.name, schema: ExamAttemptSchema },
      { name: Exam.name, schema: ExamSchema },
      { name: Olympiad.name, schema: OlympiadSchema },
      { name: OlympiadRegistration.name, schema: OlympiadRegistrationSchema },
      { name: SchoolAdminStudent.name, schema: SchoolAdminStudentSchema },
      { name: SchoolAdminExam.name, schema: SchoolAdminExamSchema },
      {
        name: SchoolAdminExamRegistration.name,
        schema: SchoolAdminExamRegistrationSchema,
      },
      { name: SchoolAdminSettings.name, schema: SchoolAdminSettingsSchema },
      { name: SchoolAdminActivity.name, schema: SchoolAdminActivitySchema },
    ]),
    SchoolMembershipsModule,
  ],
  controllers: [SchoolAdminController],
  providers: [SchoolAdminService],
})
export class SchoolAdminModule {}
