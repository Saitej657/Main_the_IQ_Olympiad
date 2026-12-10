import { createHash } from 'node:crypto';

/**
 * Stable assignment / jumble helpers for multi-set paper pools.
 * Jumbling is free (CPU); LLM generation stays offline of the exam path.
 *
 * Production set assignment uses atomic round-robin via PaperPoolState
 * (1→2→…→N→1). Hash-based assignPaperSetIndex remains for tests / fallbacks.
 */

export function hashToUint32(...parts: string[]): number {
  const digest = createHash('sha256').update(parts.join('|')).digest();
  return digest.readUInt32BE(0);
}

/** Deterministic 0..n-1 index from student + pool (legacy / tests). */
export function assignPaperSetIndex(
  studentId: string,
  poolId: string,
  setCount: number,
): number {
  if (setCount <= 0) {
    throw new Error('setCount must be positive');
  }
  return hashToUint32(studentId, poolId, 'set') % setCount;
}

/**
 * Next round-robin set after assigning `assignedSetIndex` (1-based).
 * Works for any setCount >= 1 (6 today, 8+ later).
 */
export function nextRoundRobinSetIndex(
  assignedSetIndex: number,
  setCount: number,
): number {
  if (setCount <= 0) {
    throw new Error('setCount must be positive');
  }
  if (assignedSetIndex < 1 || assignedSetIndex > setCount) {
    throw new Error(
      `assignedSetIndex ${assignedSetIndex} out of range 1..${setCount}`,
    );
  }
  return assignedSetIndex >= setCount ? 1 : assignedSetIndex + 1;
}

export function buildJumbleSeed(
  studentId: string,
  poolId: string,
  examSessionId: string,
  aiPaperId: string,
): string {
  return createHash('sha256')
    .update([studentId, poolId, examSessionId, aiPaperId, 'jumble'].join('|'))
    .digest('hex')
    .slice(0, 32);
}

/** Mulberry32 PRNG — stable across Node versions for a given seed string. */
export function createSeededRng(seed: string): () => number {
  let state = hashToUint32(seed, 'rng');
  return () => {
    state |= 0;
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function seededShuffle<T>(items: T[], seed: string): T[] {
  const result = [...items];
  const random = createSeededRng(seed);
  for (let i = result.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}

export function jumbleQuestionIds(
  questionIds: string[],
  seed: string,
): string[] {
  return seededShuffle(questionIds, `${seed}:questions`);
}

export function jumbleOptionIds(optionIds: string[], seed: string): string[] {
  return seededShuffle(optionIds, `${seed}:options`);
}
