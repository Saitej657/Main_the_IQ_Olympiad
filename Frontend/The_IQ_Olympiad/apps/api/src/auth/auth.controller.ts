import { Body, Controller, Get, Post } from '@nestjs/common';

import {
  CurrentUser,
  type AuthUser,
} from '../common/decorators/current-user.decorator.js';
import { Public } from '../common/decorators/public.decorator.js';
import { Roles } from '../common/decorators/roles.decorator.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { AuthService } from './auth.service.js';
import {
  ChangePasswordDto,
  LoginPasswordDto,
  RegisterSchoolDto,
  RegisterStudentDto,
  RegisterSuperAdminDto,
  SendOtpDto,
  StudentLoginDto,
  VerifyOtpDto,
} from './dto/auth.dto.js';

@Controller('auth')
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @Public()
  @Post('register/student')
  registerStudent(@Body() dto: RegisterStudentDto) {
    return this.authService.registerStudent(dto);
  }

  @Public()
  @Post('register/school')
  registerSchool(@Body() dto: RegisterSchoolDto) {
    return this.authService.registerSchool(dto);
  }

  @Public()
  @Get('super-admin/status')
  getSuperAdminStatus() {
    return this.authService.getSuperAdminStatus();
  }

  @Public()
  @Post('register/super-admin')
  registerSuperAdmin(@Body() dto: RegisterSuperAdminDto) {
    return this.authService.registerSuperAdmin(dto);
  }

  @Public()
  @Post('login')
  login(@Body() dto: LoginPasswordDto) {
    return this.authService.loginWithPassword(dto);
  }

  @Public()
  @Post('login/super-admin')
  loginSuperAdmin(@Body() dto: LoginPasswordDto) {
    return this.authService.loginSuperAdmin(dto);
  }

  @Public()
  @Post('login/student')
  loginStudent(@Body() dto: StudentLoginDto) {
    return this.authService.loginStudent(dto);
  }

  @Roles(UserRole.SUPER_ADMIN)
  @Post('register/super-admin/invite')
  inviteSuperAdmin(@Body() dto: RegisterSuperAdminDto) {
    return this.authService.inviteSuperAdmin(dto);
  }

  @Public()
  @Post('otp/send')
  sendOtp(@Body() dto: SendOtpDto) {
    return this.authService.sendOtp(dto);
  }

  @Public()
  @Post('otp/verify')
  verifyOtp(@Body() dto: VerifyOtpDto) {
    return this.authService.verifyOtp(dto);
  }

  @Get('me')
  me(@CurrentUser() user: AuthUser) {
    return this.authService.getMe(user.userId);
  }

  @Post('password/change')
  changePassword(
    @CurrentUser() user: AuthUser,
    @Body() dto: ChangePasswordDto,
  ) {
    return this.authService.changePassword(user.userId, dto);
  }
}
