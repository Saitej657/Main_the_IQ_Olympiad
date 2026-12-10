import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

export type SchoolAdminActivityDocument = HydratedDocument<SchoolAdminActivity>;

@Schema({
  timestamps: true,
  collection: 'school_admin_activities',
})
export class SchoolAdminActivity {
  @Prop({ type: Types.ObjectId, required: true, index: true })
  schoolId: Types.ObjectId;

  @Prop({ required: true, trim: true })
  title: string;

  @Prop({ trim: true, default: '' })
  description: string;

  @Prop({ trim: true, default: 'update' })
  type: string;

  @Prop({ trim: true, default: 'check' })
  iconType: string;
}

export const SchoolAdminActivitySchema =
  SchemaFactory.createForClass(SchoolAdminActivity);

SchoolAdminActivitySchema.index({ schoolId: 1, createdAt: -1 });
