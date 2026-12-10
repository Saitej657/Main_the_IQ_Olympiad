import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { HydratedDocument } from 'mongoose';

export type SuperAdminSettingsDocument = HydratedDocument<SuperAdminSettings>;

@Schema({
  timestamps: true,
  collection: 'super_admin_settings',
})
export class SuperAdminSettings {
  @Prop({ required: true, unique: true, default: 'default' })
  key: string;

  @Prop({ trim: true, default: 'The IQ Olympiad' })
  platformName: string;

  @Prop({ trim: true, default: '' })
  supportEmail: string;

  @Prop({ trim: true, default: '' })
  supportPhone: string;

  @Prop({ trim: true, default: 'GraduationCap' })
  logoIcon: string;

  @Prop({ trim: true, default: '#6332ec' })
  logoBgColor: string;
}

export const SuperAdminSettingsSchema =
  SchemaFactory.createForClass(SuperAdminSettings);
