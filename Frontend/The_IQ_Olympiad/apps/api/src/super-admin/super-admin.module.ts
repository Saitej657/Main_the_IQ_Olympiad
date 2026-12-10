import { Module } from '@nestjs/common';
import { MongooseModule } from '@nestjs/mongoose';

import {
  ExamAttempt,
  ExamAttemptSchema,
} from '../exam-attempts/schemas/exam-attempt.schema.js';
import {
  SchoolAdminStudent,
  SchoolAdminStudentSchema,
} from '../school-admin/schemas/school-student.schema.js';
import { School, SchoolSchema } from '../schools/schemas/school.schema.js';
import {
  StudentProfile,
  StudentProfileSchema,
} from '../students/schemas/student-profile.schema.js';
import { User, UserSchema } from '../users/schemas/user.schema.js';
import {
  SuperAdminOlympiad,
  SuperAdminOlympiadSchema,
} from './schemas/super-admin-olympiad.schema.js';
import {
  SuperAdminSettings,
  SuperAdminSettingsSchema,
} from './schemas/super-admin-settings.schema.js';
import { SuperAdminController } from './super-admin.controller.js';
import { SuperAdminService } from './super-admin.service.js';

@Module({
  imports: [
    MongooseModule.forFeature([
      { name: School.name, schema: SchoolSchema },
      { name: ExamAttempt.name, schema: ExamAttemptSchema },
      { name: SchoolAdminStudent.name, schema: SchoolAdminStudentSchema },
      { name: StudentProfile.name, schema: StudentProfileSchema },
      { name: User.name, schema: UserSchema },
      { name: SuperAdminOlympiad.name, schema: SuperAdminOlympiadSchema },
      { name: SuperAdminSettings.name, schema: SuperAdminSettingsSchema },
    ]),
  ],
  controllers: [SuperAdminController],
  providers: [SuperAdminService],
})
export class SuperAdminModule {}
