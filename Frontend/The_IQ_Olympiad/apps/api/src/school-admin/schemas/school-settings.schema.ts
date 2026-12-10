import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument, Types } from 'mongoose';

export type SchoolAdminSettingsDocument = HydratedDocument<SchoolAdminSettings>;

@Schema({ _id: false })
export class NotificationPreferenceItem {
  @Prop({ required: true })
  id: string;

  @Prop({ required: true })
  category: string;

  @Prop({ required: true })
  title: string;

  @Prop({ required: true })
  description: string;

  @Prop({ default: false })
  enabled: boolean;

  @Prop({ required: true })
  iconType: string;
}

const NotificationPreferenceItemSchema = SchemaFactory.createForClass(
  NotificationPreferenceItem,
);

@Schema({
  timestamps: true,
  collection: 'school_admin_settings',
})
export class SchoolAdminSettings {
  @Prop({ type: Types.ObjectId, required: true, unique: true })
  schoolId: Types.ObjectId;

  @Prop({ trim: true, default: '' })
  principalName: string;

  @Prop({ trim: true, default: '' })
  website: string;

  @Prop({ trim: true, default: '' })
  addressText: string;

  @Prop({ type: [NotificationPreferenceItemSchema], default: [] })
  notifications: NotificationPreferenceItem[];

  @Prop({ default: false })
  twoFactorEnabled: boolean;
}

export const SchoolAdminSettingsSchema =
  SchemaFactory.createForClass(SchoolAdminSettings);
