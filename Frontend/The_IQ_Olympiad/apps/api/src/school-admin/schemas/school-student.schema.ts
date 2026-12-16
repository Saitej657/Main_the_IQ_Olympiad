import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

export type SchoolAdminStudentDocument = HydratedDocument<SchoolAdminStudent>;

@Schema({
  timestamps: true,
  collection: 'school_admin_students',
})
export class SchoolAdminStudent {
  @Prop({ type: Types.ObjectId, required: true, index: true })
  schoolId: Types.ObjectId;

  @Prop({ required: true, trim: true, maxlength: 200 })
  studentName: string;

  @Prop({ trim: true, default: '' })
  gender: string;

  @Prop({ trim: true, default: '' })
  dob: string;

  @Prop({ trim: true, default: '' })
  admissionNo: string;

  @Prop({ trim: true, default: '' })
  rollNumber: string;

  @Prop({ trim: true, default: '' })
  bloodGroup: string;

  @Prop({ trim: true, default: '' })
  aadharNumber: string;

  @Prop({ trim: true, default: '' })
  phone: string;

  @Prop({ trim: true, lowercase: true, default: '' })
  email: string;

  @Prop({ trim: true, default: '' })
  className: string;

  @Prop({ trim: true, default: '' })
  section: string;

  @Prop({ trim: true, default: '' })
  academicYear: string;

  @Prop({ trim: true, default: '' })
  guardianName: string;

  @Prop({ trim: true, default: '' })
  relationship: string;

  @Prop({ trim: true, default: '' })
  guardianPhone: string;

  @Prop({ trim: true, lowercase: true, default: '' })
  guardianEmail: string;

  @Prop({ trim: true, default: '' })
  address: string;

  @Prop({ trim: true, default: '' })
  previousSchool: string;

  @Prop({ trim: true, default: '' })
  transportRequired: string;

  @Prop({ trim: true, default: '' })
  medicalCondition: string;

  @Prop({ trim: true, default: '' })
  hasDevice: string;

  @Prop({ type: [String], default: [] })
  deviceTypes: string[];

  @Prop({ trim: true, default: 'Active' })
  status: string;

  @Prop({ default: true })
  isRegistered: boolean;
}

export const SchoolAdminStudentSchema =
  SchemaFactory.createForClass(SchoolAdminStudent);

SchoolAdminStudentSchema.index({ schoolId: 1, createdAt: -1 });
