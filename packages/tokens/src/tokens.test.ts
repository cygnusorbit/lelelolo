import { describe, expect, it } from 'vitest';
import { colors, minHitArea, sizes, spacing } from './index';

describe('tokens', () => {
  it('every colour is a 6-digit hex', () => {
    for (const [name, value] of Object.entries(colors)) {
      expect(value, name).toMatch(/^#[0-9A-F]{6}$/);
    }
  });
  it('spacing grows monotonically', () => {
    const v = Object.values(spacing);
    expect([...v].sort((a, b) => a - b)).toEqual(v);
  });
  it('touch target is at least 44', () => {
    expect(minHitArea).toBeGreaterThanOrEqual(44);
  });
  it('sizes are positive whole numbers and the pin meets the touch target', () => {
    for (const [name, v] of Object.entries(sizes)) {
      expect(Number.isInteger(v) && v > 0, name).toBe(true);
    }
    expect(sizes.pin).toBeGreaterThanOrEqual(minHitArea);
  });
});
