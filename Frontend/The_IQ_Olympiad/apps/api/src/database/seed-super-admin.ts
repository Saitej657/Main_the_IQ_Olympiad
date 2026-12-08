import { Logger } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';

import { AppModule } from '../app.module.js';
import { UserRole } from '../common/enums/user-role.enum.js';
import { UsersService } from '../users/users.service.js';

/**
 * Bootstrap a local SUPER_ADMIN for AI generate/import.
 *
 * From apps/api:
 *   pnpm exec nest build && node dist/database/seed-super-admin.js
 *
 * Env overrides: SUPER_ADMIN_EMAIL, SUPER_ADMIN_PASSWORD, SUPER_ADMIN_NAME
 */
async function run() {
  const logger = new Logger('SuperAdminSeed');
  const app = await NestFactory.createApplicationContext(AppModule, {
    logger: ['error', 'warn', 'log'],
  });

  try {
    const usersService = app.get(UsersService);
    const email = (
      process.env.SUPER_ADMIN_EMAIL || 'admin@iqolympiad.local'
    )
      .trim()
      .toLowerCase();
    const password = process.env.SUPER_ADMIN_PASSWORD || 'Admin123!';
    const name = process.env.SUPER_ADMIN_NAME || 'Super Admin';

    const existing = await usersService.findByEmail(email);
    if (existing) {
      logger.log(`User already exists: ${email} (roles: ${existing.roles.join(', ')})`);
      if (!existing.roles.includes(UserRole.SUPER_ADMIN)) {
        logger.warn(
          'Existing user is not SUPER_ADMIN. Create a different email or update roles in MongoDB.',
        );
      }
      return;
    }

    await usersService.create({
      email,
      password,
      name,
      roles: [UserRole.SUPER_ADMIN],
    });
    logger.log(`Created SUPER_ADMIN ${email} / ${password}`);
  } catch (error) {
    logger.error('SUPER_ADMIN seed failed', error);
    process.exitCode = 1;
  } finally {
    await app.close();
  }
}

await run();
