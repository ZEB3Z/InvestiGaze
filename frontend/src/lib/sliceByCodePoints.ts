/** Slice text using Unicode code-point offsets, matching the Python contract. */
export function sliceByCodePoints(value: string, start: number, end: number): string {
  const points = Array.from(value);
  if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end < start || end > points.length) {
    throw new RangeError('Code-point offsets are outside the supplied string.');
  }
  return points.slice(start, end).join('');
}
