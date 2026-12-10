import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument } from 'mongoose';

export type SuperAdminOlympiadDocument = HydratedDocument<SuperAdminOlympiad>;

@Schema({
  timestamps: true,
  collection: 'super_admin_olympiads',
})
export class SuperAdminOlympiad {
  @Prop({ required: true, trim: true, maxlength: 200 })
  name: string;

  @Prop({ trim: true, maxlength: 500, default: '' })
  subtitle: string;

  @Prop({ required: true, uppercase: true, trim: true, maxlength: 40 })
  code: string;

  @Prop({ trim: true, default: '1 - 12' })
  classes: string;

  @Prop({ trim: true, default: 'General' })
  category: string;

  @Prop({ trim: true, default: 'bg-purple-100/70 text-purple-600' })
  categoryColor: string;

  @Prop({
    type: String,
    enum: ['Active', 'Upcoming', 'Completed'],
    default: 'Active',
  })
  status: 'Active' | 'Upcoming' | 'Completed';

  @Prop({ type: Number, default: 0 })
  registrations: number;

  @Prop({ trim: true, default: 'OL' })
  avatarCode: string;

  @Prop({ trim: true, default: 'bg-[#3B1EAE] text-white' })
  avatarBg: string;

  @Prop({ trim: true })
  startDate?: string;

  @Prop({ trim: true })
  startTime?: string;

  @Prop({ trim: true })
  regEndDate?: string;

  @Prop({ trim: true })
  regEndTime?: string;

  @Prop({ trim: true })
  completedDate?: string;

  @Prop({ trim: true })
  completedTime?: string;
}

export const SuperAdminOlympiadSchema =
  SchemaFactory.createForClass(SuperAdminOlympiad);
