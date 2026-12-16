import {
  IsArray,
  IsEmail,
  IsIn,
  IsNotEmpty,
  IsOptional,
  IsString,
  MaxLength,
} from 'class-validator';

export class CreateSuperAdminSchoolDto {
  @IsString()
  @IsNotEmpty()
  @MaxLength(200)
  name: string;

  @IsOptional()
  @IsString()
  @MaxLength(20)
  code?: string;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  branch?: string;

  @IsOptional()
  @IsEmail()
  email?: string;

  @IsOptional()
  @IsString()
  @MaxLength(30)
  phone?: string;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  admin?: string;

  @IsOptional()
  @IsString()
  @MaxLength(200)
  location?: string;

  @IsOptional()
  @IsString()
  @MaxLength(100)
  city?: string;

  @IsOptional()
  @IsString()
  @MaxLength(100)
  state?: string;

  @IsOptional()
  @IsIn(['Active', 'Inactive', 'Pending', 'active', 'inactive', 'pending'])
  status?: string;
}

export class UpdateSuperAdminSchoolStatusDto {
  @IsIn(['Active', 'Inactive', 'Pending', 'active', 'inactive', 'pending'])
  status: string;
}

export class CreateSuperAdminStudentDto {
  @IsString()
  @IsNotEmpty()
  @MaxLength(120)
  name: string;

  @IsOptional()
  @IsString()
  @MaxLength(255)
  email?: string;

  @IsOptional()
  @IsString()
  @MaxLength(30)
  phone?: string;

  @IsOptional()
  @IsString()
  @MaxLength(200)
  schoolName?: string;

  @IsOptional()
  @IsString()
  @MaxLength(50)
  className?: string;

  @IsOptional()
  @IsString()
  @MaxLength(50)
  rollNo?: string;

  @IsOptional()
  @IsString()
  @MaxLength(20)
  aadharNumber?: string;

  @IsOptional()
  @IsString()
  @MaxLength(10)
  hasDevice?: string;

  @IsOptional()
  @IsArray()
  @IsString({ each: true })
  deviceTypes?: string[];

  @IsOptional()
  @IsString()
  @MaxLength(50)
  regId?: string;

  @IsOptional()
  @IsString()
  @MaxLength(120)
  olympiad?: string;

  @IsOptional()
  @IsIn(['Active', 'Inactive'])
  status?: 'Active' | 'Inactive';
}

export class CreateSuperAdminOlympiadDto {
  @IsString()
  @IsNotEmpty()
  @MaxLength(200)
  name: string;

  @IsOptional()
  @IsString()
  @MaxLength(500)
  subtitle?: string;

  @IsString()
  @IsNotEmpty()
  @MaxLength(40)
  code: string;

  @IsOptional()
  @IsString()
  classes?: string;

  @IsOptional()
  @IsString()
  category?: string;

  @IsOptional()
  @IsString()
  categoryColor?: string;

  @IsOptional()
  @IsIn(['Active', 'Upcoming', 'Completed'])
  status?: 'Active' | 'Upcoming' | 'Completed';

  @IsOptional()
  @IsString()
  avatarCode?: string;

  @IsOptional()
  @IsString()
  avatarBg?: string;

  @IsOptional()
  @IsString()
  startDate?: string;

  @IsOptional()
  @IsString()
  startTime?: string;

  @IsOptional()
  @IsString()
  regEndDate?: string;

  @IsOptional()
  @IsString()
  regEndTime?: string;
}

export class UpdateSuperAdminOlympiadStatusDto {
  @IsIn(['Active', 'Upcoming', 'Completed'])
  status: 'Active' | 'Upcoming' | 'Completed';
}

export class UpdateSuperAdminSettingsDto {
  @IsOptional()
  @IsString()
  @MaxLength(120)
  name?: string;

  @IsOptional()
  @IsString()
  @MaxLength(255)
  email?: string;

  @IsOptional()
  @IsString()
  @MaxLength(200)
  platformName?: string;

  @IsOptional()
  @IsString()
  @MaxLength(255)
  supportEmail?: string;

  @IsOptional()
  @IsString()
  @MaxLength(40)
  supportPhone?: string;

  @IsOptional()
  @IsString()
  logoIcon?: string;

  @IsOptional()
  @IsString()
  logoBgColor?: string;
}
