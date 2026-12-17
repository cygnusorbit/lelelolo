import { describe, expect, it } from 'vitest';
import { DEFAULT_WEB_THEME, WEB_THEMES, WEB_THEME_VARS } from '@lelelolo/tokens';
import { WEB_THEME_STORAGE_KEY, allThemeVars, themeBootScript, themeVar } from './webTheme';

describe('website theme', () => {
  it('every component variable is a known theme variable', () => {
    for (const value of Object.values(themeVar)) {
      const name = /^var\((--lx-[a-z-]+)\)$/.exec(value)?.[1];
      expect(WEB_THEME_VARS as readonly string[]).toContain(name);
    }
  });
  it('every theme variable is used by components', () => {
    const used = Object.values(themeVar).join(' ');
    for (const name of WEB_THEME_VARS) expect(used).toContain(name);
  });
  it('every theme has values for every variable', () => {
    const all = allThemeVars();
    expect(Object.keys(all).sort()).toEqual([...WEB_THEMES].sort());
    for (const k of WEB_THEMES) expect(Object.keys(all[k]).sort()).toEqual([...WEB_THEME_VARS].sort());
  });
  it('the boot script carries every theme and the storage key, and never throws in a page without storage', () => {
    const s = themeBootScript();
    expect(s).toContain(JSON.stringify(WEB_THEME_STORAGE_KEY));
    for (const k of WEB_THEMES) expect(s).toContain(JSON.stringify(k));
    expect(s).toContain('catch(e)');
    expect(s).not.toMatch(/=>|\blet\b|\bconst\b/); // ES5 only
  });
  it('the default theme is valid', () => {
    expect(WEB_THEMES).toContain(DEFAULT_WEB_THEME);
  });
});
