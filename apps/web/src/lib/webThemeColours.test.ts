import { describe, expect, it } from 'vitest';
import { WEB_THEMES, WEB_THEME_VARS } from '@lelelolo/tokens';
import { WEB_COLOURS_STORAGE_KEY, WEB_THEME_STORAGE_KEY, WEB_VARS_STORAGE_KEY, allThemeVars, themeBootScript } from './webTheme';

describe('website colours', () => {
  it('a colour change reaches the theme\'s variables, and only that theme\'s', () => {
    const all = allThemeVars({ sash: { page: '#112233', text: '#445566' } });
    expect(all.sash['--lx-page']).toBe('#112233');
    expect(all.sash['--lx-text']).toBe('#445566');
    expect(all.grab['--lx-page']).not.toBe('#112233');
    for (const k of WEB_THEMES) expect(Object.keys(all[k]).sort()).toEqual([...WEB_THEME_VARS].sort());
  });
  it('no changes give the theme\'s own values', () => {
    expect(allThemeVars({})).toEqual(allThemeVars());
  });
  it('the three storage keys are different', () => {
    expect(new Set([WEB_THEME_STORAGE_KEY, WEB_COLOURS_STORAGE_KEY, WEB_VARS_STORAGE_KEY]).size).toBe(3);
  });
  it('the boot script reads the ready-made variables only for the stored theme, stays ES5 and never throws', () => {
    const s = themeBootScript();
    expect(s).toContain(JSON.stringify(WEB_VARS_STORAGE_KEY));
    expect(s).toContain('w.theme===k');
    expect(s).not.toMatch(/=>|\blet\b|\bconst\b/);
    expect((s.match(/catch\(e\)/g) ?? []).length).toBeGreaterThanOrEqual(2);
  });
});
