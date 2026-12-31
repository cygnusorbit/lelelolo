import { afterEach, describe, expect, it } from 'vitest';
import { applyLook, applyPalette, cardShadow, colors, contrastRatio, cssShadowFor, currentLook, defaultLook, defaultPalette, LOOK_LIMITS, parseLook, radius, radiusFor, readableText, sizes, spacing } from './index';

afterEach(() => { applyLook(defaultLook); applyPalette(defaultPalette); });

describe('look', () => {
  it('starts with small square corners on every button, field and card', () => {
    expect({ ...radius }).toEqual({ sm: 4, md: 4, lg: 4, xl: 6, control: 4, pill: 4, round: 999 });
    expect(sizes.button).toBe(52);
  });
  it('zero is fully sharp, 28 is fully round, and a circle stays a circle', () => {
    expect(radiusFor({ cornerControl: 0, cornerCard: 0 })).toEqual({ sm: 0, md: 0, lg: 0, xl: 0, control: 0, pill: 0, round: 999 });
    expect(radiusFor({ cornerControl: 28, cornerCard: 28 })).toMatchObject({ control: 999, pill: 999, lg: 28 });
  });
  it('spacing, button height and shadow follow the look', () => {
    applyLook({ ...defaultLook, space: 'compact', buttonHeight: 44, shadow: 'none' });
    expect([spacing.lg, sizes.button, cardShadow().shadowOpacity, cssShadowFor('none')]).toEqual([12, 44, 0, 'none']);
    applyLook({ ...defaultLook, space: 'roomy', shadow: 'strong' });
    expect([spacing.lg, cardShadow().elevation]).toEqual([20, 8]);
  });
  it('the header follows the brand colour until it gets its own, and its text is always readable', () => {
    applyPalette({ ...defaultPalette, primary: '#0B5FA5' });
    expect(colors.header).toBe('#0B5FA5');
    applyLook({ ...defaultLook, headerColor: '#ffe28a' });
    expect(colors.header).toBe('#FFE28A');
    applyPalette(defaultPalette);
    expect(colors.header).toBe('#FFE28A');
    for (const c of ['#FFE28A', '#000000', '#FFFFFF', defaultLook.offerColor, '#808080', '#B81494']) expect(contrastRatio(readableText(c), c), c).toBeGreaterThanOrEqual(3.9);
    expect(contrastRatio(colors.onOffer, colors.offer)).toBeGreaterThanOrEqual(4);
  });
  it('refuses anything missing, unknown or out of range and keeps the old look', () => {
    for (const bad of [null, {}, { ...defaultLook, shadow: 'huge' }, { ...defaultLook, space: undefined }, { ...defaultLook, offerColor: 'red' }, { ...defaultLook, headerColor: 5 }, { ...defaultLook, cornerCard: 4.5 }, { ...defaultLook, showScan: 'yes' }, { ...defaultLook, bellPath: 1 }]) expect(applyLook(bad)).toBe(false);
    for (const k of ['cornerControl', 'cornerCard', 'buttonHeight', 'serviceIconSize'] as const) {
      const [lo, hi] = LOOK_LIMITS[k];
      expect([parseLook({ ...defaultLook, [k]: lo - 1 }), parseLook({ ...defaultLook, [k]: hi + 1 })]).toEqual([null, null]);
      expect(parseLook({ ...defaultLook, [k]: lo })).not.toBeNull();
      expect(parseLook({ ...defaultLook, [k]: hi })).not.toBeNull();
    }
    expect(currentLook()).toEqual(defaultLook);
  });
});
