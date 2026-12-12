import { describe, expect, it } from 'vitest';
import { contrastRatio, defaultPalette, radius } from './index';
import { DEFAULT_WEB_THEME, WEB_THEMES, WEB_THEME_SPEC, WEB_THEME_VARS, parseWebTheme, themeColour, webThemeVars } from './index';

describe('web themes', () => {
  it('the default is one of the themes', () => {
    expect(WEB_THEMES).toContain(DEFAULT_WEB_THEME);
  });
  it.each(WEB_THEMES)('%s: text and soft text stay readable (4.5:1) on the page and on cards with the default colours', (key) => {
    const t = WEB_THEME_SPEC[key];
    for (const back of [themeColour(t.page, defaultPalette), themeColour(t.card, defaultPalette)]) {
      expect(contrastRatio(defaultPalette.text, back), `text on ${back}`).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(defaultPalette.textMuted, back), `soft text on ${back}`).toBeGreaterThanOrEqual(4.5);
    }
  });
  it.each(WEB_THEMES)('%s: gives every variable, none empty', (key) => {
    const vars = webThemeVars(key, defaultPalette, radius);
    expect(Object.keys(vars).sort()).toEqual([...WEB_THEME_VARS].sort());
    for (const v of Object.values(vars)) expect(v.trim().length).toBeGreaterThan(0);
  });
  it('fixed theme colours are 6-digit hex', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) for (const c of [t.page, t.card]) if ('hex' in c) expect(c.hex).toMatch(/^#[0-9A-F]{6}$/);
  });
  it('the accent is never part of a theme (it always comes from Appearance)', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) for (const c of [t.page, t.card]) if ('palette' in c) expect(c.palette).not.toMatch(/^primary/);
  });
  it('a card is told apart from its page: a line, a shadow or a different colour', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) {
      const differs = themeColour(t.page, defaultPalette) !== themeColour(t.card, defaultPalette);
      expect(t.cardBorder || t.cardShadow !== 'none' || differs).toBe(true);
    }
  });
  it('parseWebTheme accepts only known names', () => {
    expect(parseWebTheme('sash')).toBe('sash');
    expect(parseWebTheme('grab')).toBe('grab');
    for (const bad of ['Sash', 'dark', '', null, undefined, 1, {}]) expect(parseWebTheme(bad)).toBeNull();
  });
  it('Sash follows the brand colours: changing the palette changes its card, not its page', () => {
    const p = { ...defaultPalette, background: '#FAFAFA' };
    const vars = webThemeVars('sash', p, radius);
    expect(vars['--lx-card']).toBe('#FAFAFA');
    expect(vars['--lx-page']).toBe('#F0F0F5');
  });
});
