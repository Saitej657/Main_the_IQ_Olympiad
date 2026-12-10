import { createHmac, timingSafeEqual } from 'node:crypto';
import type { Request, Response } from 'express';
import { rateLimit, type Options, type Store } from 'express-rate-limit';

type RateLimitRequestHandler = ReturnType<typeof rateLimit>;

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
      retryable: true,
    });
  };
}

/**
 * Prefer authenticated user id so 2000+ students behind one school NAT
 * are not throttled as a single IP. Fall back to IP for anonymous traffic.
 */
export function throttleKey(req: Request): string {
  const auth = req.headers.authorization;
  if (typeof auth === 'string' && auth.startsWith('Bearer ')) {
    const token = auth.slice('Bearer '.length).trim();
    const userId = readJwtSubject(token);
    if (userId) {
      return `user:${userId}`;
    }
  }
  const ip = req.ip || req.socket.remoteAddress || 'unknown';
  return `ip:${ip}`;
}

/**
 * Verify HS256 JWT signature (when JWT_SECRET is configured) and return `sub`.
 * Rejects forged or expired tokens so attackers cannot bypass IP throttling
 * by sending random unsigned Bearer tokens.
 */
export function readJwtSubject(token: string): string | null {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) {
      return null;
    }

    const secret = process.env.JWT_SECRET?.trim();
    if (secret) {
      const headerJson = Buffer.from(parts[0], 'base64url').toString('utf8');
      const header = JSON.parse(headerJson) as { alg?: unknown };
      if (header.alg !== 'HS256') {
        return null;
      }
      const expectedSig = createHmac('sha256', secret)
        .update(`${parts[0]}.${parts[1]}`)
        .digest();
      const actualSig = Buffer.from(parts[2], 'base64url');
      if (
        expectedSig.length !== actualSig.length ||
        !timingSafeEqual(expectedSig, actualSig)
      ) {
        return null;
      }
    }

    const payloadJson = Buffer.from(parts[1], 'base64url').toString('utf8');
    const payload = JSON.parse(payloadJson) as { sub?: unknown; exp?: unknown };
    if (
      typeof payload.exp === 'number' &&
      Date.now() >= payload.exp * 1000
    ) {
      return null;
    }
    if (typeof payload.sub === 'string' && payload.sub.trim()) {
      return payload.sub.trim();
    }
    if (typeof payload.sub === 'number' && Number.isFinite(payload.sub)) {
      return String(payload.sub);
    }
    return null;
  } catch {
    return null;
  }
}

type StoreFactory = (scope: string) => Store | undefined;

let storeFactory: StoreFactory | undefined;
let redisInitAttempted = false;
let redisClient: { quit: () => Promise<'OK'> } | undefined;

/**
 * Optional Redis store factory for multi-instance Nest deploys.
 * Shares one ioredis client, but gives each limiter its own RedisStore
 * instance and key prefix (required by express-rate-limit v8 to avoid
 * ERR_ERL_STORE_REUSE and cross-limiter key collisions).
 * When REDIS_URL is unset, express-rate-limit uses in-memory stores.
 */
async function resolveStoreFactory(): Promise<StoreFactory> {
  if (redisInitAttempted) {
    return storeFactory ?? (() => undefined);
  }
  redisInitAttempted = true;

  const redisUrl = process.env.REDIS_URL?.trim();
  if (!redisUrl) {
    storeFactory = () => undefined;
    return storeFactory;
  }

  try {
    // Dynamic import + loose cast: ioredis ESM/CJS shapes differ by bundler.
    const ioredisMod = (await import('ioredis')) as unknown as {
      default?: RedisConstructor | { default?: RedisConstructor; Redis?: RedisConstructor };
      Redis?: RedisConstructor;
    };
    const RedisCtor: RedisConstructor | undefined =
      (typeof ioredisMod.default === 'function'
        ? ioredisMod.default
        : ioredisMod.default?.default ?? ioredisMod.default?.Redis) ??
      ioredisMod.Redis;
    if (!RedisCtor) {
      throw new Error('ioredis Redis constructor not found');
    }

    const { RedisStore } = await import('rate-limit-redis');
    const client = new RedisCtor(redisUrl, {
      maxRetriesPerRequest: 1,
      enableReadyCheck: true,
      lazyConnect: true,
      retryStrategy: () => null,
    });
    client.on?.('error', () => {});
    try {
      await client.connect();
      await client.ping();
    } catch (connectErr) {
      client.disconnect?.();
      throw connectErr;
    }
    redisClient = client;
    storeFactory = (scope: string) =>
      new RedisStore({
        sendCommand: ((...args: string[]) => client.call(...args)) as never,
        prefix: `iq:rl:${scope}:`,
      }) as unknown as Store;
    console.log('[rate-limit] Using Redis store for distributed throttling');
    return storeFactory;
  } catch (error) {
    console.warn(
      '[rate-limit] REDIS_URL set but Redis store init failed; falling back to memory:',
      error instanceof Error ? error.message : error,
    );
    storeFactory = () => undefined;
    return storeFactory;
  }
}

type RedisLike = {
  call: (...args: string[]) => Promise<unknown>;
  connect: () => Promise<unknown>;
  ping: () => Promise<unknown>;
  quit: () => Promise<'OK'>;
  disconnect?: () => void;
  on?: (event: string, listener: (...args: unknown[]) => void) => unknown;
};

type RedisConstructor = new (url: string, opts?: object) => RedisLike;

function buildLimiter(
  options: Pick<Options, 'windowMs' | 'limit' | 'handler'> & {
    skipSuccessfulRequests?: boolean;
    store?: Store;
  },
): RateLimitRequestHandler {
  return rateLimit({
    windowMs: options.windowMs,
    limit: options.limit,
    standardHeaders: 'draft-7',
    legacyHeaders: false,
    keyGenerator: throttleKey,
    // express-rate-limit validates custom keyGenerators; we intentionally
    // key by user when present (required for school NAT / 2000+ students).
    validate: {
      keyGeneratorIpFallback: false,
    },
    skipSuccessfulRequests: options.skipSuccessfulRequests,
    store: options.store,
    handler: options.handler,
  });
}

export type ThrottleBundle = {
  global: RateLimitRequestHandler;
  auth: RateLimitRequestHandler;
  otp: RateLimitRequestHandler;
  consent: RateLimitRequestHandler;
  examLoad: RateLimitRequestHandler;
  examAnswers: RateLimitRequestHandler;
  examSubmit: RateLimitRequestHandler;
  aiAdmin: RateLimitRequestHandler;
};

/**
 * Build all limiters once at boot.
 *
 * Defaults are sized for ~2000 concurrent examinees:
 * - Authenticated traffic is keyed by user id (school NAT safe)
 * - Exam autosave can be frequent without blocking the cohort
 * - Auth/OTP stay strict against brute force
 */
export async function createThrottleBundle(): Promise<ThrottleBundle> {
  const createStore = await resolveStoreFactory();

  return {
    // General API traffic: ~5 req/s sustained per student.
    global: buildLimiter({
      windowMs: envInt('RATE_LIMIT_WINDOW_MS', 60 * 1000),
      limit: envInt('RATE_LIMIT_MAX', 300),
      handler: limitExceeded('Too many requests, please slow down and retry.'),
      store: createStore('global'),
    }),

    // Login/register brute-force shield (failed attempts only).
    auth: buildLimiter({
      windowMs: envInt('AUTH_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
      limit: envInt('AUTH_RATE_LIMIT_MAX', 40),
      skipSuccessfulRequests: true,
      handler: limitExceeded(
        'Too many authentication attempts, please try again later.',
      ),
      store: createStore('auth'),
    }),

    // OTP send/verify abuse shield.
    otp: buildLimiter({
      windowMs: envInt('OTP_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
      limit: envInt('OTP_RATE_LIMIT_MAX', 15),
      handler: limitExceeded('Too many OTP requests, please try again later.'),
      store: createStore('otp'),
    }),

    // Public guardian consent links.
    consent: buildLimiter({
      windowMs: envInt('CONSENT_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
      limit: envInt('CONSENT_RATE_LIMIT_MAX', 60),
      handler: limitExceeded('Too many consent requests, please try again later.'),
      store: createStore('consent'),
    }),

    // Start exam / fetch live|demo paper.
    examLoad: buildLimiter({
      windowMs: envInt('EXAM_LOAD_RATE_LIMIT_WINDOW_MS', 5 * 60 * 1000),
      limit: envInt('EXAM_LOAD_RATE_LIMIT_MAX', 60),
      handler: limitExceeded(
        'Too many exam load requests. Wait a moment and try again.',
      ),
      store: createStore('exam-load'),
    }),

    // Autosave / answer patches during live exam.
    examAnswers: buildLimiter({
      windowMs: envInt('EXAM_ANSWERS_RATE_LIMIT_WINDOW_MS', 60 * 1000),
      limit: envInt('EXAM_ANSWERS_RATE_LIMIT_MAX', 180),
      handler: limitExceeded(
        'Answer saving is too frequent. Wait a second and continue.',
      ),
      store: createStore('exam-answers'),
    }),

    // Final submit (live + demo + mock).
    examSubmit: buildLimiter({
      windowMs: envInt('EXAM_SUBMIT_RATE_LIMIT_WINDOW_MS', 10 * 60 * 1000),
      limit: envInt('EXAM_SUBMIT_RATE_LIMIT_MAX', 20),
      handler: limitExceeded(
        'Too many submit attempts. Please wait before trying again.',
      ),
      store: createStore('exam-submit'),
    }),

    // AI generate/import/distribute (admin).
    aiAdmin: buildLimiter({
      windowMs: envInt('AI_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
      limit: envInt('AI_RATE_LIMIT_MAX', 30),
      handler: limitExceeded(
        'Too many AI engine requests. Please wait and try again.',
      ),
      store: createStore('ai-admin'),
    }),
  };
}

/** Best-effort Redis disconnect for graceful shutdown. */
export async function closeThrottleResources(): Promise<void> {
  if (redisClient) {
    try {
      await redisClient.quit();
    } catch {
      // ignore shutdown races
    }
    redisClient = undefined;
  }
  storeFactory = undefined;
  redisInitAttempted = false;
}

/** @deprecated Prefer createThrottleBundle() — kept for older imports/tests. */
export function createGlobalRateLimiter() {
  return buildLimiter({
    windowMs: envInt('RATE_LIMIT_WINDOW_MS', 60 * 1000),
    limit: envInt('RATE_LIMIT_MAX', 300),
    handler: limitExceeded('Too many requests, please try again later.'),
  });
}

/** @deprecated Prefer createThrottleBundle() */
export function createAuthRateLimiter() {
  return buildLimiter({
    windowMs: envInt('AUTH_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('AUTH_RATE_LIMIT_MAX', 40),
    skipSuccessfulRequests: true,
    handler: limitExceeded(
      'Too many authentication attempts, please try again later.',
    ),
  });
}

/** @deprecated Prefer createThrottleBundle() */
export function createConsentRateLimiter() {
  return buildLimiter({
    windowMs: envInt('CONSENT_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('CONSENT_RATE_LIMIT_MAX', 60),
    handler: limitExceeded('Too many requests, please try again later.'),
  });
}

/** @deprecated Prefer createThrottleBundle() */
export function createOtpRateLimiter() {
  return buildLimiter({
    windowMs: envInt('OTP_RATE_LIMIT_WINDOW_MS', 15 * 60 * 1000),
    limit: envInt('OTP_RATE_LIMIT_MAX', 15),
    handler: limitExceeded('Too many OTP requests, please try again later.'),
  });
}
