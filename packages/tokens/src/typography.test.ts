import { afterEach, describe, expect, it } from 'vitest';
import { applyPalette, applyTypography, colors, fontOnly, navTitleStyle, phoneTextMultiplierCap, scaledToText, textStyleFor, TOTAL_TEXT_CAP, currentTypography, defaultPalette, defaultTypography, fontFaceName, fontSizes, fontWeights, parseTypography, scaledFontSizes, textStyle, textStyles, TEXT_ROLES } from './index';

afterEach(() => { applyTypography(defaultTypography); applyPalette(defaultPalette); });

describe('text roles', () => {
  it('every role has a size, weight and colour from the tokens', () => {
    for (const r of TEXT_ROLES) {
      const s = textStyle(r);
      expect(Object.values(fontSizes)).toContain(s.fontSize);
      expect(['400', '500', '600', '700']).toContain(s.fontWeight);
      expect(s.color).toMatch(/^#[0-9A-F]{6}$/i);
    }
  });
  it('headings are bold and shrink in order', () => {
    expect(textStyles.h1.fontSize).toBeGreaterThan(textStyles.h2.fontSize);
    expect(textStyles.h2.fontSize).toBeGreaterThan(textStyles.h3.fontSize - 1);
    expect(textStyles.h1.fontWeight).toBe('700');
    expect(textStyles.h3.fontWeight).toBe('600');
    expect(textStyles.body.fontWeight).toBe('400');
  });
  it('status roles use the status colours and muted roles the muted colour', () => {
    expect(textStyles.error.color).toBe(colors.danger);
    expect(textStyles.success.color).toBe(colors.success);
    expect(textStyles.warning.color).toBe(colors.warning);
    expect(textStyles.bodyMuted.color).toBe(colors.textMuted);
    expect(textStyles.caption.color).toBe(colors.textMuted);
  });
  it('spreading a role reads the current colours and text settings', () => {
    applyPalette({ ...defaultPalette, text: '#111111' });
    expect({ ...textStyles.body }.color).toBe('#111111');
    expect(applyTypography({ textScalePct: 120, weight: 'bold', family: 'system' })).toBe(true);
    expect({ ...textStyles.h2 }.fontSize).toBe(Math.round(18 * 1.2));
    expect({ ...textStyles.body }.fontWeight).toBe('500');
    expect(fontWeights.regular).toBe('500');
  });
});

describe('text settings', () => {
  it('refuses anything out of range or unknown and keeps the old values', () => {
    expect(parseTypography({ textScalePct: 50, weight: 'standard', family: 'system' })).toBeNull();
    expect(parseTypography({ textScalePct: 140, weight: 'standard', family: 'system' })).toBeNull();
    expect(parseTypography({ textScalePct: 100.5, weight: 'standard', family: 'system' })).toBeNull();
    expect(parseTypography({ textScalePct: 100, weight: 'heavy', family: 'system' })).toBeNull();
    expect(parseTypography({ textScalePct: 100, weight: 'standard', family: 'comic' })).toBeNull();
    expect(parseTypography(null)).toBeNull();
    expect(applyTypography({ textScalePct: 10, weight: 'standard', family: 'system' })).toBe(false);
    expect(currentTypography()).toEqual(defaultTypography);
  });
  it('the default leaves the original sizes and weights', () => {
    expect({ ...fontSizes }).toEqual({ caption: 12, body: 15, title: 18, headline: 24 });
    expect({ ...fontWeights }).toEqual({ regular: '400', medium: '500', semibold: '600', bold: '700' });
  });
  it('light and bold shift the four weights', () => {
    applyTypography({ textScalePct: 100, weight: 'light', family: 'system' });
    expect({ ...fontWeights }).toEqual({ regular: '400', medium: '400', semibold: '500', bold: '600' });
    applyTypography({ textScalePct: 100, weight: 'bold', family: 'system' });
    expect({ ...fontWeights }).toEqual({ regular: '500', medium: '600', semibold: '700', bold: '700' });
  });
  it('a bundled font names its file per weight and drops the bold request', () => {
    expect(fontFaceName('system', '400')).toBeNull();
    expect(fontFaceName('prompt', '600')).toBe('Prompt_600SemiBold');
    expect(fontFaceName('noto_sans_thai', '700')).toBe('NotoSansThai_700Bold');
    applyTypography({ textScalePct: 100, weight: 'standard', family: 'sarabun' });
    expect(textStyle('h2')).toMatchObject({ fontFamily: 'Sarabun_700Bold', fontWeight: '400' });
  });
  it('the preview scale does not change what is in use', () => {
    expect(scaledFontSizes(130)).toEqual({ caption: 16, body: 20, title: 23, headline: 31 });
    expect(fontSizes.body).toBe(15);
  });
});

describe('text settings for a preview, and font-only helpers', () => {
  it('textStyleFor gives the style of any settings without touching the ones in use', () => {
    const s = textStyleFor('h2', { textScalePct: 130, weight: 'light', family: 'prompt' });
    expect(s).toMatchObject({ fontSize: 23, fontFamily: 'Prompt_600SemiBold', fontWeight: '400' });
    expect(textStyle('h2').fontSize).toBe(18);
  });
  it('fontOnly leaves the colour out, navTitleStyle carries weight and family only', () => {
    expect('color' in fontOnly('label')).toBe(false);
    expect(navTitleStyle()).toEqual({ fontWeight: '700' });
    applyTypography({ textScalePct: 100, weight: 'standard', family: 'inter' });
    expect(navTitleStyle()).toEqual({ fontWeight: '400', fontFamily: 'Inter_700Bold' });
  });
});

describe('text that grows with the setting', () => {
  it('boxes that hold text grow with the size and are unchanged at 100 percent', () => {
    expect(scaledToText(64)).toBe(64);
    applyTypography({ textScalePct: 130, weight: 'standard', family: 'system' });
    expect(scaledToText(64)).toBe(83);
    expect(scaledToText(20)).toBe(26);
  });
  it('the phone text-size allowance shrinks as ours grows, never below 1', () => {
    expect(phoneTextMultiplierCap()).toBe(1.6);
    applyTypography({ textScalePct: 130, weight: 'standard', family: 'system' });
    expect(phoneTextMultiplierCap()).toBe(1.23);
    applyTypography({ textScalePct: 85, weight: 'standard', family: 'system' });
    expect(phoneTextMultiplierCap()).toBe(1.88);
    expect(TOTAL_TEXT_CAP).toBeGreaterThan(1.3);
  });
});
