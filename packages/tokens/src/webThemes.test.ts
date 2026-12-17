import { describe, expect, it } from 'vitest';
import { contrastRatio, defaultPalette, radius } from './index';
import {
  DEFAULT_WEB_THEME, WEB_COLOUR_KEYS, WEB_COLOUR_LABELS, WEB_THEMES, WEB_THEME_SPEC, WEB_THEME_VARS, parseWebColour, parseWebColours, parseWebTheme, themeColour, webColours, webThemeVars,
} from './index';

describe('web themes', () => {
  it('the default is one of the themes', () => {
    expect(WEB_THEMES).toContain(DEFAULT_WEB_THEME);
  });
  it.each(WEB_THEMES)('%s: text stays readable (4.5:1) and soft text at least 3:1 on the page and on cards with the default colours', (key) => {
    const c = webColours(key, defaultPalette);
    for (const back of [c.page, c.card]) {
      expect(contrastRatio(c.text, back), `text on ${back}`).toBeGreaterThanOrEqual(4.5);
      expect(contrastRatio(c.muted, back), `soft text on ${back}`).toBeGreaterThanOrEqual(3);
    }
  });
  it('Grab keeps the project rule for soft text (4.5:1); Sash copies the demo colour, which is lower', () => {
    const c = webColours('grab', defaultPalette);
    for (const back of [c.page, c.card]) expect(contrastRatio(c.muted, back)).toBeGreaterThanOrEqual(4.5);
  });
  it.each(WEB_THEMES)('%s: gives every variable, none empty', (key) => {
    const vars = webThemeVars(key, defaultPalette, radius);
    expect(Object.keys(vars).sort()).toEqual([...WEB_THEME_VARS].sort());
    for (const v of Object.values(vars)) expect(v.trim().length).toBeGreaterThan(0);
  });
  it('every colour has a name and help text, and every theme has every colour', () => {
    for (const k of WEB_COLOUR_KEYS) expect(WEB_COLOUR_LABELS[k].name.length).toBeGreaterThan(0);
    for (const t of Object.values(WEB_THEME_SPEC)) expect(Object.keys(t.colours).sort()).toEqual([...WEB_COLOUR_KEYS].sort());
  });
  it('fixed theme colours are 6-digit hex', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) for (const c of Object.values(t.colours)) if ('hex' in c) expect(c.hex).toMatch(/^#[0-9A-F]{6}$/);
  });
  it('the accent is never part of a theme (it always comes from Appearance)', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) for (const c of Object.values(t.colours)) if ('palette' in c) expect(c.palette).not.toMatch(/^primary/);
  });
  it('a card is told apart from its page: a line, a shadow or a different colour', () => {
    for (const t of Object.values(WEB_THEME_SPEC)) {
      const differs = themeColour(t.colours.page, defaultPalette) !== themeColour(t.colours.card, defaultPalette);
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
  it('Sash has the demo\'s frame: 270 px menu, 75 px top bar, 50 px links; Grab has no top bar', () => {
    const s = webThemeVars('sash', defaultPalette, radius);
    expect([s['--lx-menu-width'], s['--lx-topbar-height'], s['--lx-menu-item-height'], s['--lx-topbar-display']]).toEqual(['270px', '75px', '50px', 'flex']);
    const g = webThemeVars('grab', defaultPalette, radius);
    expect([g['--lx-topbar-display'], g['--lx-topbar-height']]).toEqual(['none', '0px']);
  });
  it('Sash cards have a header row with a line, 25 px padding, and capital table headings; Grab cards keep a plain look', () => {
    const s = webThemeVars('sash', defaultPalette, radius);
    expect([s['--lx-card-pad'], s['--lx-card-head-line'], s['--lx-card-title-size'], s['--lx-th-transform'], s['--lx-cell-pad']]).toEqual(['25px', '1px solid #E9EDF4', '16px', 'uppercase', '16px']);
    const g = webThemeVars('grab', defaultPalette, radius);
    expect([g['--lx-card-pad'], g['--lx-card-head-line'], g['--lx-th-transform'], g['--lx-cell-pad']]).toEqual(['16px', 'none', 'none', '8px']);
  });
});

describe('colour changes', () => {
  it('a change wins over the theme\'s own value, and only for that colour', () => {
    const base = webColours('sash', defaultPalette);
    const c = webColours('sash', defaultPalette, { page: '#112233' });
    expect(c.page).toBe('#112233');
    expect({ ...c, page: base.page }).toEqual(base);
    expect(webThemeVars('sash', defaultPalette, radius, { line: '#AABBCC' })['--lx-line']).toBe('#AABBCC');
  });
  it('a bad value is ignored, so the theme\'s own colour stays', () => {
    const base = webColours('grab', defaultPalette);
    expect(webColours('grab', defaultPalette, { page: 'red', card: '#12', line: '#GGGGGG' })).toEqual(base);
  });
  it('a card border uses the line colour', () => {
    expect(webThemeVars('grab', defaultPalette, radius, { line: '#AABBCC' })['--lx-card-border']).toBe('1px solid #AABBCC');
  });
  it('parseWebColour needs exactly #RRGGBB and gives capitals', () => {
    expect(parseWebColour('#6c5ffc')).toBe('#6C5FFC');
    for (const bad of ['6C5FFC', '#6C5FF', '#6C5FFCC', '#GGGGGG', '', null, 5, undefined]) expect(parseWebColour(bad)).toBeNull();
  });
  it('parseWebColours keeps only known themes, known colours and good values', () => {
    expect(parseWebColours({ sash: { page: '#aabbcc', nope: '#112233', text: 'blue' }, dark: { page: '#000000' }, grab: [] })).toEqual({ sash: { page: '#AABBCC' } });
    for (const bad of [null, undefined, 'x', 5, [], { sash: null }]) expect(parseWebColours(bad)).toEqual({});
  });
});
