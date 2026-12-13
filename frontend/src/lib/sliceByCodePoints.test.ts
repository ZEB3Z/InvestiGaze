import { describe, expect, it } from 'vitest';
import { sliceByCodePoints } from './sliceByCodePoints';

describe('sliceByCodePoints', () => {
  it('uses Unicode code points rather than UTF-16 code units', () => {
    expect(sliceByCodePoints('A😀B', 1, 2)).toBe('😀');
    expect(sliceByCodePoints('A😀B', 2, 3)).toBe('B');
  });

  it('allows an empty range at the end', () => {
    expect(sliceByCodePoints('claim', 5, 5)).toBe('');
  });

  it('rejects invalid offsets', () => {
    expect(() => sliceByCodePoints('abc', 0, 4)).toThrow(RangeError);
    expect(() => sliceByCodePoints('abc', 2, 1)).toThrow(RangeError);
    expect(() => sliceByCodePoints('abc', 1.5, 2)).toThrow(RangeError);
  });
});
