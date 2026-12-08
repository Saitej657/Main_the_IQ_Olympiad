import type { Request, Response } from 'express';
import { rateLimit } from 'express-rate-limit';

function envInt(name: string, fallback: number): number {
  const parsed = Number.parseInt(process.env[name] ?? '', 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

function limitExceeded(message: string) {
  return (_req: Request, res: Response) => {
    res.status(429).json({
      statusCode: 429,
      error: 'Too Many Requests',
      message,
    });
  };
}

/**
 * General limiter applied to every `/api` route.
 * Defaults are generous because many students may share one school/NAT IP.
 */
export function createGlobalRateLimiter() {
  return rateLimit({
    windowMs: envInt('RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('RATE_LIMIT_MAX', 1000),
    standardHeaders: 'draft-7',
    legacyHeaders: false,
    handler: limitExceeded('Too many requests, please try again later.'),
  });
}

/**
 * Stricter limiter for credential endpoints (login/register/password) to
 * slow down brute-force attempts. Successful logins don't count.
 */
export function createAuthRateLimiter() {
  return rateLimit({
    windowMs: envInt('AUTH_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('AUTH_RATE_LIMIT_MAX', 50),
    standardHeaders: 'draft-7',
    legacyHeaders: false,
    skipSuccessfulRequests: true,
    handler: limitExceeded(
      'Too many authentication attempts, please try again later.',
    ),
  });
}

/** Public guardian consent links (token-authenticated, no account). */
export function createConsentRateLimiter() {
  return rateLimit({
    windowMs: envInt('CONSENT_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('CONSENT_RATE_LIMIT_MAX', 60),
    standardHeaders: 'draft-7',
    legacyHeaders: false,
    handler: limitExceeded('Too many requests, please try again later.'),
  });
}

/** Strictest limiter for OTP send/verify to prevent SMS/email abuse. */
export function createOtpRateLimiter() {
  return rateLimit({
    windowMs: envInt('OTP_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('OTP_RATE_LIMIT_MAX', 20),
    standardHeaders: 'draft-7',
    legacyHeaders: false,
    handler: limitExceeded('Too many OTP requests, please try again later.'),
  });
}
