import { Type } from 'class-transformer';
import {
  ArrayMaxSize,
  ArrayMinSize,
  IsArray,
  IsBoolean,
  IsNotEmpty,
  IsOptional,
  IsString,
  MaxLength,
  ValidateNested,
} from 'class-validator';

export class CreateSchoolStudentDto {
  @IsString()
  @IsNotEmpty()
  @MaxLength(200)
  studentName: string;

  @IsOptional()
  @IsString()
  gender?: string;

  @IsOptional()
  @IsString()
  dob?: string;

  @IsOptional()
  @IsString()
  admissionNo?: string;

  @IsOptional()
  @IsString()
  rollNumber?: string;

  @IsOptional()
  @IsString()
  bloodGroup?: string;

  @IsOptional()
  @IsString()
  aadharNumber?: string;

  @IsOptional()
  @IsString()
  phone?: string;

  @IsOptional()
  @IsString()
  email?: string;

  @IsOptional()
  @IsString()
  className?: string;

  @IsOptional()
  @IsString()
  section?: string;

  @IsOptional()
  @IsString()
  academicYear?: string;

  @IsOptional()
  @IsString()
  guardianName?: string;

  @IsOptional()
  @IsString()
  relationship?: string;

  @IsOptional()
  @IsString()
  guardianPhone?: string;

  @IsOptional()
  @IsString()
  guardianEmail?: string;

  @IsOptional()
  @IsString()
  address?: string;

  @IsOptional()
  @IsString()
  previousSchool?: string;

  @IsOptional()
  @IsString()
  transportRequired?: string;

  @IsOptional()
  @IsString()
  medicalCondition?: string;

  @IsOptional()
  @IsString()
  hasDevice?: string;

  @IsOptional()
  @IsArray()
  @IsString({ each: true })
  deviceTypes?: string[];

  @IsOptional()
  @IsString()
  status?: string;

  @IsOptional()
  @IsBoolean()
  isRegistered?: boolean;
}

export class BulkCreateSchoolStudentsDto {
  @IsArray()
  @ArrayMinSize(1)
  @ArrayMaxSize(1000)
  @ValidateNested({ each: true })
  @Type(() => CreateSchoolStudentDto)
  students: CreateSchoolStudentDto[];
}

export class UpdateSchoolStudentDto {
  @IsOptional()
  @IsString()
  @MaxLength(200)
  studentName?: string;

  @IsOptional()
  @IsString()
  gender?: string;

  @IsOptional()
  @IsString()
  dob?: string;

  @IsOptional()
  @IsString()
  admissionNo?: string;

  @IsOptional()
  @IsString()
  rollNumber?: string;

  @IsOptional()
  @IsString()
  bloodGroup?: string;

  @IsOptional()
  @IsString()
  aadharNumber?: string;

  @IsOptional()
  @IsString()
  phone?: string;

  @IsOptional()
  @IsString()
  email?: string;

  @IsOptional()
  @IsString()
  className?: string;

  @IsOptional()
  @IsString()
  section?: string;

  @IsOptional()
  @IsString()
  academicYear?: string;

  @IsOptional()
  @IsString()
  guardianName?: string;

  @IsOptional()
  @IsString()
  relationship?: string;

  @IsOptional()
  @IsString()
  guardianPhone?: string;

  @IsOptional()
  @IsString()
  guardianEmail?: string;

  @IsOptional()
  @IsString()
  address?: string;

  @IsOptional()
  @IsString()
  previousSchool?: string;

  @IsOptional()
  @IsString()
  transportRequired?: string;

  @IsOptional()
  @IsString()
  medicalCondition?: string;

  @IsOptional()
  @IsString()
  hasDevice?: string;

  @IsOptional()
  @IsArray()
  @IsString({ each: true })
  deviceTypes?: string[];

  @IsOptional()
  @IsString()
  status?: string;

  @IsOptional()
  @IsBoolean()
  isRegistered?: boolean;
}

export class CreateSchoolExamDto {
  @IsString()
  @IsNotEmpty()
  @MaxLength(200)
  examName: string;

  @IsString()
  @IsNotEmpty()
  @MaxLength(50)
  examCode: string;

  @IsOptional()
  @IsString()
  subject?: string;

  @IsOptional()
  @IsString()
  classes?: string;

  @IsOptional()
  @IsString()
  classSelectionType?: string;

  @IsOptional()
  @IsArray()
  @IsString({ each: true })
  selectedClasses?: string[];

  @IsOptional()
  @IsString()
  examDate?: string;

  @IsOptional()
  @IsString()
  duration?: string;

  @IsOptional()
  @IsString()
  startTime?: string;

  @IsOptional()
  @IsString()
  endTime?: string;

  @IsOptional()
  @IsString()
  schedule?: string;

  @IsOptional()
  @IsString()
  regStartDate?: string;

  @IsOptional()
  @IsString()
  regEndDate?: string;

  @IsOptional()
  @IsString()
  registrationEnds?: string;

  @IsOptional()
  @IsString()
  maxParticipants?: string;

  @IsOptional()
  @IsString()
  examFee?: string;

  @IsOptional()
  @IsString()
  lateFee?: string;

  @IsOptional()
  @IsString()
  instructions?: string;

  @IsOptional()
  @IsString()
  examPattern?: string;

  @IsOptional()
  @IsString()
  status?: string;
}

export class CreateSchoolExamRegistrationDto {
  @IsOptional()
  @IsString()
  studentRecordId?: string;

  @IsOptional()
  @IsString()
  studentId?: string;

  @IsString()
  @IsNotEmpty()
  studentName: string;

  @IsOptional()
  @IsString()
  className?: string;

  @IsOptional()
  @IsString()
  examRecordId?: string;

  @IsString()
  @IsNotEmpty()
  examName: string;

  @IsOptional()
  @IsString()
  schedule?: string;

  @IsOptional()
  @IsString()
  registrationDate?: string;

  @IsOptional()
  @IsString()
  status?: string;
}

export class UpdateSchoolExamRegistrationStatusDto {
  @IsString()
  @IsNotEmpty()
  status: string;
}

export class NotificationPreferenceItemDto {
  @IsString()
  @IsNotEmpty()
  id: string;

  @IsString()
  @IsNotEmpty()
  category: string;

  @IsString()
  @IsNotEmpty()
  title: string;

  @IsString()
  @IsNotEmpty()
  description: string;

  @IsBoolean()
  enabled: boolean;

  @IsString()
  @IsNotEmpty()
  iconType: string;
}

export class UpdateSchoolProfileSettingsDto {
  @IsOptional()
  @IsString()
  schoolName?: string;

  @IsOptional()
  @IsString()
  schoolCode?: string;

  @IsOptional()
  @IsString()
  principalName?: string;

  @IsOptional()
  @IsString()
  address?: string;

  @IsOptional()
  @IsString()
  email?: string;

  @IsOptional()
  @IsString()
  phone?: string;

  @IsOptional()
  @IsString()
  website?: string;
}

export class UpdateSchoolPreferencesDto {
  @IsOptional()
  @IsArray()
  @ValidateNested({ each: true })
  @Type(() => NotificationPreferenceItemDto)
  notifications?: NotificationPreferenceItemDto[];

  @IsOptional()
  @IsBoolean()
  twoFactorEnabled?: boolean;
}
