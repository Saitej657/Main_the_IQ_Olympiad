import { describe, expect, it } from 'vitest';

import { nextRoundRobinSetIndex } from './paper-distribution.js';

describe('nextRoundRobinSetIndex', () => {
  it('cycles 1→2→…→N→1 for any set count', () => {
    expect(nextRoundRobinSetIndex(1, 6)).toBe(2);
    expect(nextRoundRobinSetIndex(5, 6)).toBe(6);
    expect(nextRoundRobinSetIndex(6, 6)).toBe(1);
    expect(nextRoundRobinSetIndex(8, 8)).toBe(1);
    expect(nextRoundRobinSetIndex(3, 10)).toBe(4);
  });
});
