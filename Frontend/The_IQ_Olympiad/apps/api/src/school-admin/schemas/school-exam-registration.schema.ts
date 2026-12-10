import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

export type SchoolAdminExamRegistrationDocument =
  HydratedDocument<SchoolAdminExamRegistration>;

@Schema({
  timestamps: true,
  collection: 'school_admin_exam_registrations',
})
export class SchoolAdminExamRegistration {
  @Prop({ type: Types.ObjectId, required: true, index: true })
  schoolId: Types.ObjectId;

  @Prop({ type: Types.ObjectId })
  studentRecordId?: Types.ObjectId;

  @Prop({ trim: true, default: '' })
  studentId: string;

  @Prop({ required: true, trim: true })
  studentName: string;

  @Prop({ trim: true, default: '' })
  className: string;

  @Prop({ type: Types.ObjectId })
  examRecordId?: Types.ObjectId;

  @Prop({ required: true, trim: true })
  examName: string;

  @Prop({ trim: true, default: '' })
  schedule: string;

  @Prop({ trim: true, default: '' })
  registrationDate: string;

  @Prop({ trim: true, default: 'Registered' })
  status: string;
}

export const SchoolAdminExamRegistrationSchema = SchemaFactory.createForClass(
  SchoolAdminExamRegistration,
);

SchoolAdminExamRegistrationSchema.index({ schoolId: 1, createdAt: -1 });
