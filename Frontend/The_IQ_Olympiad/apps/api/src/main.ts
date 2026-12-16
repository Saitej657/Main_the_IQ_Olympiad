import { Logger, ValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import type { NestExpressApplication } from '@nestjs/platform-express';
import { DocumentBuilder, SwaggerModule } from '@nestjs/swagger';
import compression from 'compression';
import type { NextFunction, Request, Response } from 'express';
import helmet from 'helmet';

import { AppModule } from './app.module.js';
import { HttpExceptionFilter } from './common/filters/http-exception.filter.js';
import { TransformInterceptor } from './common/interceptors/transform.interceptor.js';
import { assertFieldEncryptionConfigured } from './common/crypto/field-encryption.js';
import {
  closeThrottleResources,
  createThrottleBundle,
} from './common/middleware/rate-limit.js';
import { getDiagramsRoot } from './common/utils/diagrams-path.js';
import { getUploadsRoot } from './students/profile-photo.storage.js';

async function bootstrap() {
  // Refuse to start without the key used to encrypt Aadhaar/guardian data.
  assertFieldEncryptionConfigured();

  const app = await NestFactory.create<NestExpressApplication>(AppModule);

  // Security headers (allow cross-origin loading of diagrams/profile photos).
  app.use(
    helmet({
      crossOriginResourcePolicy: { policy: 'cross-origin' },
    }),
  );
  // Gzip/deflate compression for 50-question paper payloads across 2000+ users.
  app.use(compression());

  app.setGlobalPrefix('api');
  const isProduction = process.env.NODE_ENV === 'production';

  if (!isProduction) {
    const httpLogger = new Logger('HTTP');
    app.use((req: Request, res: Response, next: NextFunction) => {
      const start = Date.now();
      res.on('finish', () => {
        const ms = Date.now() - start;
        httpLogger.log(
          `${req.method} ${req.originalUrl} ${res.statusCode} ${ms}ms (${req.ip})`,
        );
      });
      next();
    });
  }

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

  // Throttling for 2000+ concurrent examinees.
  // Order matters: path-specific limiters before the global one.
  const throttle = await createThrottleBundle();
  app.use('/api/auth/otp', throttle.otp);
  app.use(
    ['/api/auth/login', '/api/auth/register', '/api/auth/password'],
    throttle.auth,
  );
  app.use('/api/consents', throttle.consent);

  // Exam load / autosave / submit (exact path match so subpaths like
  // /live/answers, /demo/submit, and /demo/results never hit examLoad).
  app.use('/api/questions', (req: Request, res: Response, next: NextFunction) => {
    if (req.method === 'GET' && /^\/(live|demo)\/?$/.test(req.path)) {
      return throttle.examLoad(req, res, next);
    }
    if (req.method === 'PATCH' && /^\/live\/answers\/?$/.test(req.path)) {
      return throttle.examAnswers(req, res, next);
    }
    if (req.method === 'POST' && /^\/demo\/submit\/?$/.test(req.path)) {
      return throttle.examSubmit(req, res, next);
    }
    return next();
  });
  app.use('/api/exams', (req: Request, res: Response, next: NextFunction) => {
    // POST /api/exams/:examId/attempts — create attempt
    if (req.method === 'POST' && /\/[^/]+\/attempts\/?$/.test(req.path)) {
      return throttle.examLoad(req, res, next);
    }
    return next();
  });
  app.use(
    '/api/mock-tests',
    (req: Request, res: Response, next: NextFunction) => {
      if (req.method === 'POST' && /\/[^/]+\/attempts\/?$/.test(req.path)) {
        return throttle.examLoad(req, res, next);
      }
      return next();
    },
  );
  app.use(
    ['/api/exam-attempts', '/api/mock-test-attempts'],
    (req: Request, res: Response, next: NextFunction) => {
      if (req.method === 'PATCH' && /\/start\/?$/.test(req.path)) {
        return throttle.examLoad(req, res, next);
      }
      if (req.method === 'PATCH' && /\/answers\/?$/.test(req.path)) {
        return throttle.examAnswers(req, res, next);
      }
      if (req.method === 'PATCH' && /\/submit\/?$/.test(req.path)) {
        return throttle.examSubmit(req, res, next);
      }
      return next();
    },
  );
  // AI admin actions (generate / import / distribute)
  app.use(
    [
      '/api/ai/generate-paper',
      '/api/ai/generate-and-import',
      '/api/ai/distribute',
      '/api/ai/distribute-pool',
      '/api/ai/import',
    ],
    throttle.aiAdmin,
  );

  app.use('/api', throttle.global);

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

  const swaggerConfig = new DocumentBuilder()
    .setTitle('The IQ Olympiad API')
    .setDescription('API documentation for The IQ Olympiad backend')
    .setVersion('1.0')
    .addBearerAuth()
    .build();
  const swaggerDocument = SwaggerModule.createDocument(app, swaggerConfig);
  SwaggerModule.setup('api/docs', app, swaggerDocument, {
    swaggerOptions: { persistAuthorization: true },
  });

  const server = await app.listen(process.env.PORT ?? 4000, '0.0.0.0');

  const shutdown = async () => {
    await closeThrottleResources();
    await app.close();
    server.close();
  };
  process.once('SIGINT', () => {
    void shutdown();
  });
  process.once('SIGTERM', () => {
    void shutdown();
  });
}

await bootstrap();
