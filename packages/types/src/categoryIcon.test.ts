import { describe, expect, it } from 'vitest';
import { FALLBACK_CATEGORY_ICON, guessCategoryIconName } from './categoryIcon';

describe('guessCategoryIconName', () => {
  it('picks an icon from words in the name', () => {
    expect(guessCategoryIconName('Plumbing')).toBe('water-outline');
    expect(guessCategoryIconName('Cleaning')).toBe('sparkles-outline');
    expect(guessCategoryIconName('Electrician')).toBe('flash-outline');
    expect(guessCategoryIconName('Dentist')).toBe('medkit-outline');
  });
  it('knows the ready-made list names', () => {
    expect(guessCategoryIconName('Air-con')).toBe('snow-outline');
    expect(guessCategoryIconName('Pest control')).toBe('bug-outline');
    expect(guessCategoryIconName('Physiotherapy')).toBe('fitness-outline');
    expect(guessCategoryIconName('Interior designer')).toBe('color-palette-outline');
    expect(guessCategoryIconName('Vet')).toBe('paw-outline');
  });
  it('falls back to the tools icon for an unknown name', () => {
    expect(guessCategoryIconName('Zzz')).toBe(FALLBACK_CATEGORY_ICON);
  });
});
