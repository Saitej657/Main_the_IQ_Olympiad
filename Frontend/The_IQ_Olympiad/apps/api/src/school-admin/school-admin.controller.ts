import {
  Body,
  Controller,
  Delete,
  Get,
  Param,
  Patch,
  Post,
  Query,
} from '@nestjs/common';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import {
  BulkCreateSchoolStudentsDto,
  CreateSchoolExamDto,
  CreateSchoolExamRegistrationDto,
  CreateSchoolStudentDto,
  UpdateSchoolExamRegistrationStatusDto,
  UpdateSchoolPreferencesDto,
  UpdateSchoolProfileSettingsDto,
  UpdateSchoolStudentDto,
} from './dto/school-admin.dto.js';
import { SchoolAdminService } from './school-admin.service.js';

@Roles(UserRole.SCHOOL_ADMIN, UserRole.SUPER_ADMIN)
@Controller('school-admin')
export class SchoolAdminController {
  constructor(private readonly schoolAdminService: SchoolAdminService) {}

  @Get('dashboard')
  getDashboard(
    @CurrentUser() user: AuthUser,
    @Query('academicYear') academicYear?: string,
  ) {
    return this.schoolAdminService.getDashboard(user, academicYear);
  }

  @Get('students')
  listStudents(@CurrentUser() user: AuthUser) {
    return this.schoolAdminService.listStudents(user);
  }

  @Get('results')
  getResults(@CurrentUser() user: AuthUser) {
    return this.schoolAdminService.getResults(user);
  }

  @Post('students')
  createStudent(
    @CurrentUser() user: AuthUser,
    @Body() dto: CreateSchoolStudentDto,
  ) {
    return this.schoolAdminService.createStudent(user, dto);
  }

  @Post('students/bulk')
  bulkCreateStudents(
    @CurrentUser() user: AuthUser,
    @Body() dto: BulkCreateSchoolStudentsDto,
  ) {
    return this.schoolAdminService.bulkCreateStudents(user, dto);
  }

  @Patch('students/:id')
  updateStudent(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
    @Body() dto: UpdateSchoolStudentDto,
  ) {
    return this.schoolAdminService.updateStudent(user, id, dto);
  }

  @Delete('students/:id')
  deleteStudent(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
  ) {
    return this.schoolAdminService.deleteStudent(user, id);
  }

  @Get('exams')
  listExams(@CurrentUser() user: AuthUser) {
    return this.schoolAdminService.listExams(user);
  }

  @Post('exams')
  createExam(
    @CurrentUser() user: AuthUser,
    @Body() dto: CreateSchoolExamDto,
  ) {
    return this.schoolAdminService.createExam(user, dto);
  }

  @Get('registrations')
  listRegistrations(@CurrentUser() user: AuthUser) {
    return this.schoolAdminService.listRegistrations(user);
  }

  @Post('registrations')
  createRegistration(
    @CurrentUser() user: AuthUser,
    @Body() dto: CreateSchoolExamRegistrationDto,
  ) {
    return this.schoolAdminService.createRegistration(user, dto);
  }

  @Patch('registrations/:id/status')
  updateRegistrationStatus(
    @CurrentUser() user: AuthUser,
    @Param('id') id: string,
    @Body() dto: UpdateSchoolExamRegistrationStatusDto,
  ) {
    return this.schoolAdminService.updateRegistrationStatus(user, id, dto);
  }

  @Get('settings')
  getSettings(@CurrentUser() user: AuthUser) {
    return this.schoolAdminService.getSettings(user);
  }

  @Patch('settings/profile')
  updateProfileSettings(
    @CurrentUser() user: AuthUser,
    @Body() dto: UpdateSchoolProfileSettingsDto,
  ) {
    return this.schoolAdminService.updateProfileSettings(user, dto);
  }

  @Patch('settings/preferences')
  updatePreferences(
    @CurrentUser() user: AuthUser,
    @Body() dto: UpdateSchoolPreferencesDto,
  ) {
    return this.schoolAdminService.updatePreferences(user, dto);
  }
}
