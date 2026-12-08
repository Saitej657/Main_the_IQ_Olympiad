import { randomBytes } from 'node:crypto';
import { beforeAll, describe, expect, it } from 'vitest';

import {
  aadhaarBlindIndex,
  decryptField,
  encryptField,
  isEncrypted,
  maskAadhaar,
  maskEmail,
  maskPhone,
} from './field-encryption.js';

describe('field-encryption', () => {
  beforeAll(() => {
    process.env.FIELD_ENCRYPTION_KEY = randomBytes(32).toString('base64');
  });

  it('round-trips and never stores plaintext', () => {
    const encrypted = encryptField('123456789012');
    expect(isEncrypted(encrypted)).toBe(true);
    expect(encrypted).not.toContain('123456789012');
    expect(decryptField(encrypted)).toBe('123456789012');
  });

  it('uses a fresh IV per value', () => {
    expect(encryptField('9876543210')).not.toBe(encryptField('9876543210'));
  });

  it('does not double-encrypt and passes legacy plaintext through', () => {
    const encrypted = encryptField('a@b.com');
    expect(encryptField(encrypted)).toBe(encrypted);
    expect(decryptField('legacy-plaintext')).toBe('legacy-plaintext');
    expect(encryptField(undefined)).toBeUndefined();
  });

  it('rejects tampered ciphertext', () => {
    const encrypted = encryptField('123456789012');
    const tampered = encrypted.slice(0, -2) + (encrypted.endsWith('A') ? 'BB' : 'AA');
    expect(() => decryptField(tampered)).toThrow();
  });

  it('produces a stable blind index', () => {
    expect(aadhaarBlindIndex('123456789012')).toBe(
      aadhaarBlindIndex(' 123456789012 '),
    );
    expect(aadhaarBlindIndex('123456789012')).not.toBe(
      aadhaarBlindIndex('123456789013'),
    );
  });

  it('masks values', () => {
    expect(maskAadhaar('123456789012')).toBe('XXXXXXXX9012');
    expect(maskPhone('9876543210')).toBe('XXXXXX3210');
    expect(maskEmail('parent@example.com')).toBe('p****@example.com');
    expect(maskAadhaar(null)).toBeNull();
  });
});
