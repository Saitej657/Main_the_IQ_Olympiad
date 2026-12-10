import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

export type SchoolAdminExamDocument = HydratedDocument<SchoolAdminExam>;

@Schema({
  timestamps: true,
  collection: 'school_admin_exams',
})
export class SchoolAdminExam {
  @Prop({ type: Types.ObjectId, required: true, index: true })
  schoolId: Types.ObjectId;

  @Prop({ required: true, trim: true, maxlength: 200 })
  examName: string;

  @Prop({ required: true, trim: true, uppercase: true, maxlength: 50 })
  examCode: string;

  @Prop({ trim: true, default: '' })
  subject: string;

  @Prop({ trim: true, default: '' })
  classes: string;

  @Prop({ trim: true, default: 'custom' })
  classSelectionType: string;

  @Prop({ type: [String], default: [] })
  selectedClasses: string[];

  @Prop({ trim: true, default: '' })
  examDate: string;

  @Prop({ trim: true, default: '' })
  duration: string;

  @Prop({ trim: true, default: '' })
  startTime: string;

  @Prop({ trim: true, default: '' })
  endTime: string;

  @Prop({ trim: true, default: '' })
  schedule: string;

  @Prop({ trim: true, default: '' })
  regStartDate: string;

  @Prop({ trim: true, default: '' })
  regEndDate: string;

  @Prop({ trim: true, default: '' })
  registrationEnds: string;

  @Prop({ trim: true, default: '' })
  maxParticipants: string;

  @Prop({ trim: true, default: '' })
  examFee: string;

  @Prop({ trim: true, default: '' })
  lateFee: string;

  @Prop({ trim: true, default: '' })
  instructions: string;

  @Prop({ trim: true, default: '' })
  examPattern: string;

  @Prop({ trim: true, default: 'Open' })
  status: string;
}

export const SchoolAdminExamSchema =
  SchemaFactory.createForClass(SchoolAdminExam);

SchoolAdminExamSchema.index({ schoolId: 1, createdAt: -1 });
