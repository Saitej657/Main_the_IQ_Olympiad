import {
  createCipheriv,
  createDecipheriv,
  createHmac,
  hkdfSync,
  randomBytes,
} from 'node:crypto';

/**
 * Application-level field encryption for personal data (Aadhaar, guardian
 * contact details). AES-256-GCM with a random 96-bit IV per value.
 *
 * Stored format: `enc:v1:` + base64(iv[12] | authTag[16] | ciphertext)
 *
 * Config: FIELD_ENCRYPTION_KEY = 32 random bytes, base64 (or 64 hex chars).
 *   node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
 *
 * Losing this key makes the encrypted data unrecoverable; back it up in a
 * secrets manager, separate from the database backups.
 */

const PREFIX = 'enc:v1:';
const IV_LENGTH = 12;
const TAG_LENGTH = 16;

let cachedKeySource: string | undefined;
let cachedKey: Buffer | undefined;

function loadKey(): Buffer {
  const raw = process.env.FIELD_ENCRYPTION_KEY?.trim();
  if (!raw) {
    throw new Error(
      'FIELD_ENCRYPTION_KEY is not set. Generate one with: ' +
        `node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"`,
    );
  }
  if (cachedKey && cachedKeySource === raw) {
    return cachedKey;
  }

  const key = /^[0-9a-fA-F]{64}$/.test(raw)
    ? Buffer.from(raw, 'hex')
    : Buffer.from(raw, 'base64');
  if (key.length !== 32) {
    throw new Error('FIELD_ENCRYPTION_KEY must decode to exactly 32 bytes');
  }

  cachedKeySource = raw;
  cachedKey = key;
  return key;
}

/** Fail fast at startup if the key is missing or malformed. */
export function assertFieldEncryptionConfigured(): void {
  loadKey();
}

export function isEncrypted(value: unknown): value is string {
  return typeof value === 'string' && value.startsWith(PREFIX);
}

export function encryptField<T>(value: T): T {
  if (typeof value !== 'string' || value === '' || isEncrypted(value)) {
    return value;
  }

  const iv = randomBytes(IV_LENGTH);
  const cipher = createCipheriv('aes-256-gcm', loadKey(), iv);
  const encrypted = Buffer.concat([cipher.update(value, 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();

  return (PREFIX +
    Buffer.concat([iv, tag, encrypted]).toString('base64')) as unknown as T;
}

/**
 * Decrypts values written by `encryptField`. Values without the prefix are
 * returned unchanged so legacy plaintext rows keep working until migrated.
 */
export function decryptField<T>(value: T): T {
  if (!isEncrypted(value)) {
    return value;
  }

  const data = Buffer.from(value.slice(PREFIX.length), 'base64');
  const iv = data.subarray(0, IV_LENGTH);
  const tag = data.subarray(IV_LENGTH, IV_LENGTH + TAG_LENGTH);
  const encrypted = data.subarray(IV_LENGTH + TAG_LENGTH);

  const decipher = createDecipheriv('aes-256-gcm', loadKey(), iv);
  decipher.setAuthTag(tag);
  return Buffer.concat([
    decipher.update(encrypted),
    decipher.final(),
  ]).toString('utf8') as unknown as T;
}

/**
 * Deterministic keyed hash ("blind index") so Aadhaar uniqueness can be
 * enforced without storing or indexing the plaintext number.
 */
export function aadhaarBlindIndex(aadhaar: string): string {
  return blindIndex('aadhaar-blind-index', aadhaar);
}

/** Keyed HMAC, domain-separated by `purpose`, safe to store/compare. */
export function blindIndex(purpose: string, value: string): string {
  const indexKey = Buffer.from(
    hkdfSync('sha256', loadKey(), Buffer.alloc(0), purpose, 32),
  );
  return createHmac('sha256', indexKey).update(value.trim()).digest('hex');
}

/** `123456789012` -> `XXXXXXXX9012` */
export function maskAadhaar(aadhaar: string | null | undefined): string | null {
  if (!aadhaar) {
    return null;
  }
  return `${'X'.repeat(Math.max(aadhaar.length - 4, 0))}${aadhaar.slice(-4)}`;
}

/** `9876543210` -> `XXXXXX3210` */
export function maskPhone(phone: string | null | undefined): string | null {
  if (!phone) {
    return null;
  }
  return `${'X'.repeat(Math.max(phone.length - 4, 0))}${phone.slice(-4)}`;
}

/** `parent@example.com` -> `p****@example.com` */
export function maskEmail(email: string | null | undefined): string | null {
  if (!email) {
    return null;
  }
  const [local, domain] = email.split('@');
  if (!domain) {
    return '****';
  }
  return `${local.slice(0, 1)}****@${domain}`;
}
