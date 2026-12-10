import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
} from '@nestjs/common';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import {
  CreateSuperAdminOlympiadDto,
  CreateSuperAdminSchoolDto,
  CreateSuperAdminStudentDto,
  UpdateSuperAdminOlympiadStatusDto,
  UpdateSuperAdminSchoolStatusDto,
  UpdateSuperAdminSettingsDto,
} from './dto/super-admin.dto.js';
import { SuperAdminService } from './super-admin.service.js';

@Roles(UserRole.SUPER_ADMIN)
@Controller('super-admin')
export class SuperAdminController {
  constructor(private readonly superAdminService: SuperAdminService) {}

  @Get('dashboard')
  getDashboard() {
    return this.superAdminService.getDashboard();
  }

  @Get('schools')
  listSchools() {
    return this.superAdminService.listSchools();
  }

  @Post('schools')
  createSchool(@Body() dto: CreateSuperAdminSchoolDto) {
    return this.superAdminService.createSchool(dto);
  }

  @Patch('schools/:id/status')
  updateSchoolStatus(
    @Param('id') id: string,
    @Body() dto: UpdateSuperAdminSchoolStatusDto,
  ) {
    return this.superAdminService.updateSchoolStatus(id, dto);
  }

  @Get('students')
  listStudents() {
    return this.superAdminService.listStudents();
  }

  @Post('students')
  createStudent(@Body() dto: CreateSuperAdminStudentDto) {
    return this.superAdminService.createStudent(dto);
  }

  @Get('olympiads')
  listOlympiads() {
    return this.superAdminService.listOlympiads();
  }

  @Post('olympiads')
  createOlympiad(@Body() dto: CreateSuperAdminOlympiadDto) {
    return this.superAdminService.createOlympiad(dto);
  }

  @Patch('olympiads/:id/status')
  updateOlympiadStatus(
    @Param('id') id: string,
    @Body() dto: UpdateSuperAdminOlympiadStatusDto,
  ) {
    return this.superAdminService.updateOlympiadStatus(id, dto);
  }

  @Get('settings')
  getSettings(@CurrentUser() user: AuthUser) {
    return this.superAdminService.getSettings(user);
  }

  @Get('results')
  getResults() {
    return this.superAdminService.getResults();
  }

  @Patch('settings')
  updateSettings(
    @CurrentUser() user: AuthUser,
    @Body() dto: UpdateSuperAdminSettingsDto,
  ) {
    return this.superAdminService.updateSettings(user, dto);
  }
}
