import { Logger } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { getConnectionToken } from '@nestjs/mongoose';
import type { Connection } from 'mongoose';

import { AppModule } from '../app.module.js';
import {
  aadhaarBlindIndex,
  assertFieldEncryptionConfigured,
  encryptField,
  isEncrypted,
} from '../common/crypto/field-encryption.js';

/**
 * One-off, idempotent migration: encrypts existing plaintext Aadhaar numbers
 * and guardian phone/email in `student_profiles`, and fills `aadharHash`.
 *
 * BACK UP THE DATABASE FIRST, then from apps/api:
 *   pnpm exec nest build && node dist/database/encrypt-student-pii.js
 */
async function run() {
  const logger = new Logger('EncryptStudentPii');
  assertFieldEncryptionConfigured();

  const app = await NestFactory.createApplicationContext(AppModule, {
    logger: ['error', 'warn', 'log'],
  });

  try {
    const connection = app.get<Connection>(getConnectionToken());
    const collection = connection.collection('student_profiles');

    let scanned = 0;
    let migrated = 0;

    for await (const doc of collection.find({})) {
      scanned += 1;
      const $set: Record<string, string> = {};

      const aadhar = doc.aadharNumber as string | undefined;
      if (aadhar && !isEncrypted(aadhar)) {
        $set.aadharNumber = encryptField(aadhar);
        $set.aadharHash = aadhaarBlindIndex(aadhar);
      } else if (aadhar && isEncrypted(aadhar) && !doc.aadharHash) {
        logger.warn(
          `Profile ${String(doc._id)} has encrypted Aadhaar but no hash; skipped.`,
        );
      }

      const guardian = doc.guardian as
        | { phone?: string; email?: string }
        | undefined;
      if (guardian?.phone && !isEncrypted(guardian.phone)) {
        $set['guardian.phone'] = encryptField(guardian.phone);
      }
      if (guardian?.email && !isEncrypted(guardian.email)) {
        $set['guardian.email'] = encryptField(guardian.email);
      }

      if (Object.keys($set).length > 0) {
        await collection.updateOne({ _id: doc._id }, { $set });
        migrated += 1;
      }
    }

    logger.log(`Scanned ${scanned} profiles, encrypted ${migrated}.`);
  } catch (error) {
    logger.error('Encryption migration failed', error);
    process.exitCode = 1;
  } finally {
    await app.close();
  }
}

await run();
