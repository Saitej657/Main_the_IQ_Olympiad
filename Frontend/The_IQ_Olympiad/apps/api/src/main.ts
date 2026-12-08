import { ValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import type { NestExpressApplication } from '@nestjs/platform-express';

import { AppModule } from './app.module.js';
import { HttpExceptionFilter } from './common/filters/http-exception.filter.js';
import { TransformInterceptor } from './common/interceptors/transform.interceptor.js';
import { assertFieldEncryptionConfigured } from './common/crypto/field-encryption.js';
import {
  createAuthRateLimiter,
  createConsentRateLimiter,
  createGlobalRateLimiter,
  createOtpRateLimiter,
} from './common/middleware/rate-limit.js';
import { getDiagramsRoot } from './common/utils/diagrams-path.js';
import { getUploadsRoot } from './students/profile-photo.storage.js';

async function bootstrap() {
  // Refuse to start without the key used to encrypt Aadhaar/guardian data.
  assertFieldEncryptionConfigured();

  const app = await NestFactory.create<NestExpressApplication>(AppModule);

  app.setGlobalPrefix('api');
  const isProduction = process.env.NODE_ENV === 'production';
  app.enableCors({
    origin: isProduction
      ? process.env.CORS_ORIGIN?.split(',').map((value) => value.trim()) ??
        false
      : true,
    credentials: true,
  });

  // Needed so rate limiting sees the real client IP behind a reverse proxy/LB.
  if (process.env.TRUST_PROXY) {
    const value = process.env.TRUST_PROXY;
    app.set(
      'trust proxy',
      /^\d+$/.test(value) ? Number(value) : value === 'true' ? true : value,
    );
  }

  // Rate limiting (order matters: specific limiters before the global one).
  app.use('/api/auth/otp', createOtpRateLimiter());
  app.use(
    [
      '/api/auth/login',
      '/api/auth/register',
      '/api/auth/password',
    ],
    createAuthRateLimiter(),
  );
  app.use('/api/consents', createConsentRateLimiter());
  app.use('/api', createGlobalRateLimiter());

  app.useStaticAssets(getUploadsRoot(), {
    prefix: '/uploads/',
    index: false,
    dotfiles: 'deny',
  });
  // Serve AI-generated exam diagrams on the same host/port as the API (LAN-safe).
  app.useStaticAssets(getDiagramsRoot(), {
    prefix: '/static/diagrams/',
    index: false,
    dotfiles: 'deny',
  });
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      transformOptions: { enableImplicitConversion: true },
    }),
  );
  app.useGlobalFilters(new HttpExceptionFilter());
  app.useGlobalInterceptors(new TransformInterceptor());

  await app.listen(process.env.PORT ?? 4000);
}

await bootstrap();
