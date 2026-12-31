import { describe, expect, it } from 'vitest';
import { applyPalette, colors, contrastProblems, contrastRatio, currentPalette, defaultPalette, derivedColors, inkFor, mixHex, normalizeHex, parsePalette } from './index';

describe('palette', () => {
  it('the default passes every contrast rule', () => {
    expect(contrastProblems({ ...defaultPalette })).toEqual([]);
  });
  it('contrast matches known WCAG values', () => {
    expect(contrastRatio('#000000', '#FFFFFF')).toBeCloseTo(21, 5);
    expect(contrastRatio('#FFFFFF', '#FFFFFF')).toBeCloseTo(1, 5);
    expect(contrastRatio('#1494B8', '#FFFFFF')).toBeCloseTo(3.52, 2);
  });
  it('cleans hex input and refuses anything else', () => {
    expect(normalizeHex(' #1494b8 ')).toBe('#1494B8');
    expect(normalizeHex('#1ab')).toBe('#11AABB');
    expect(normalizeHex('1494B8')).toBeNull();
    expect(normalizeHex('#1494B')).toBeNull();
    expect(normalizeHex('red')).toBeNull();
  });
  it('parsePalette refuses missing, broken and unreadable colours', () => {
    expect(parsePalette(null)).toBeNull();
    expect(parsePalette({ ...defaultPalette, text: undefined })).toBeNull();
    expect(parsePalette({ ...defaultPalette, primary: 'blue' })).toBeNull();
    expect(parsePalette({ ...defaultPalette, text: '#FFFFFF' })).toBeNull();
    expect(parsePalette({ ...defaultPalette, primary: '#e6f7fb' })).toBeNull();
    expect(parsePalette({ ...defaultPalette, primary: '#0b5fa5' })).toEqual({ ...defaultPalette, primary: '#0B5FA5' });
  });
  it('the darker ink for small text is readable on the background', () => {
    expect(contrastRatio(inkFor('#1494B8', '#FFFFFF'), '#FFFFFF')).toBeGreaterThanOrEqual(4.5);
    expect(inkFor('#0B5FA5', '#FFFFFF')).toBe('#0B5FA5');
    expect(contrastRatio(inkFor('#1494B8', '#111111'), '#111111')).toBeGreaterThanOrEqual(4.5);
    expect(mixHex('#000000', '#FFFFFF', 0.5)).toBe('#808080');
  });
  it('text on the darker ink is always readable, even when the admin pairs the brand colour with dark text', () => {
    const dark = { ...defaultPalette, primary: '#1494B8', primaryText: '#000000' };
    expect(contrastProblems(dark)).toEqual([]);
    const d = derivedColors(dark);
    expect(contrastRatio(d.onPrimaryInk, d.primaryInk)).toBeGreaterThanOrEqual(4.5);
    expect(derivedColors({ ...defaultPalette }).onPrimaryInk).toBe('#FFFFFF');
  });
  it('applyPalette changes the shared colours only for a valid palette, and keeps derived colours in step', () => {
    expect(applyPalette({ ...defaultPalette, text: '#FFFFFF' })).toBe(false);
    expect(colors.primary).toBe(defaultPalette.primary);
    expect(applyPalette({ ...defaultPalette, primary: '#0B5FA5' })).toBe(true);
    expect(colors.primary).toBe('#0B5FA5');
    expect(colors.primaryInk).toBe('#0B5FA5');
    expect(currentPalette().primary).toBe('#0B5FA5');
    expect(applyPalette({ ...defaultPalette })).toBe(true);
    expect(colors.primary).toBe(defaultPalette.primary);
    expect(colors.danger).toBe('#B91C1C');
  });
});
