import { createHmac } from 'node:crypto';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { Request } from 'express';

import { readJwtSubject, throttleKey } from './rate-limit.js';

const TEST_SECRET = 'test-jwt-secret-for-rate-limit';

function makeJwt(
  payload: Record<string, unknown>,
  secret: string = TEST_SECRET,
): string {
  const header = Buffer.from(
    JSON.stringify({ alg: 'HS256', typ: 'JWT' }),
  ).toString('base64url');
  const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
  const sig = createHmac('sha256', secret)
    .update(`${header}.${body}`)
    .digest('base64url');
  return `${header}.${body}.${sig}`;
}

describe('throttleKey / readJwtSubject', () => {
  const originalSecret = process.env.JWT_SECRET;

  beforeEach(() => {
    process.env.JWT_SECRET = TEST_SECRET;
  });

  afterEach(() => {
    if (originalSecret === undefined) {
      delete process.env.JWT_SECRET;
    } else {
      process.env.JWT_SECRET = originalSecret;
    }
  });

  it('reads subject from validly signed bearer JWT', () => {
    const token = makeJwt({ sub: 'student-123' });
    expect(readJwtSubject(token)).toBe('student-123');
  });

  it('rejects forged JWTs with wrong signature and falls back to IP', () => {
    const forged = makeJwt({ sub: 'attacker-1' }, 'wrong-secret');
    expect(readJwtSubject(forged)).toBeNull();

    const req = {
      headers: { authorization: `Bearer ${forged}` },
      ip: '198.51.100.5',
      socket: { remoteAddress: '198.51.100.5' },
    } as unknown as Request;
    expect(throttleKey(req)).toBe('ip:198.51.100.5');
  });

  it('rejects expired JWTs', () => {
    const expired = makeJwt({
      sub: 'student-old',
      exp: Math.floor(Date.now() / 1000) - 60,
    });
    expect(readJwtSubject(expired)).toBeNull();
  });

  it('keys authenticated traffic by user id', () => {
    const req = {
      headers: { authorization: `Bearer ${makeJwt({ sub: 'u-42' })}` },
      ip: '10.0.0.8',
      socket: { remoteAddress: '10.0.0.8' },
    } as unknown as Request;

    expect(throttleKey(req)).toBe('user:u-42');
  });

  it('falls back to IP for anonymous traffic', () => {
    const req = {
      headers: {},
      ip: '203.0.113.10',
      socket: { remoteAddress: '203.0.113.10' },
    } as unknown as Request;

    expect(throttleKey(req)).toBe('ip:203.0.113.10');
  });

  it('ignores malformed bearer tokens', () => {
    const req = {
      headers: { authorization: 'Bearer not-a-jwt' },
      ip: '127.0.0.1',
      socket: { remoteAddress: '127.0.0.1' },
    } as unknown as Request;

    expect(throttleKey(req)).toBe('ip:127.0.0.1');
  });
});
