import { Module } from '@nestjs/common';
import { MongooseModule } from '@nestjs/mongoose';

import { School, SchoolSchema } from '../schools/schemas/school.schema.js';
import {
  StudentProfile,
  StudentProfileSchema,
} from '../students/schemas/student-profile.schema.js';
import { ConsentNotifier, LoggingConsentNotifier } from './consent-notifier.js';
import { ConsentsController } from './consents.controller.js';
import { ConsentsService } from './consents.service.js';
import {
  ParentalConsent,
  ParentalConsentSchema,
} from './schemas/parental-consent.schema.js';

@Module({
  imports: [
    MongooseModule.forFeature([
      { name: ParentalConsent.name, schema: ParentalConsentSchema },
      { name: StudentProfile.name, schema: StudentProfileSchema },
      { name: School.name, schema: SchoolSchema },
    ]),
  ],
  controllers: [ConsentsController],
  providers: [
    ConsentsService,
    // Swap for a real SMS/email implementation before going to production.
    { provide: ConsentNotifier, useClass: LoggingConsentNotifier },
  ],
  // The guard itself is registered globally in AuthModule (after JwtAuthGuard).
  exports: [ConsentsService],
})
export class ConsentsModule {}
