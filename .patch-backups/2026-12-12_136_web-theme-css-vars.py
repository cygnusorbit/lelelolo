"""Phase 29B: the website reads its look from CSS variables set by the chosen theme (Grab default, Sash).
- apps/web/src/lib/webTheme.ts (new): variable names for components (themeVar), browser copy key, applyWebTheme(), and the
  tiny head script that puts the saved theme in place before the first paint (no flash of the default look).
- app/layout.tsx: default theme variables on <html>, the head script, IBM Plex Sans via next/font (variable --lx-font-plex),
  page background and font from the theme (removes the font list hard-coded here).
- components/ui.tsx: Card (colour, line, shadow, corners), Button/Field/Area/Select/Tabs (corners, font) read the variables.
- components/Shell.tsx: side menu as a theme card (colour, line or shadow), menu links use the control corners.
- Same pattern elsewhere (rule 9): TerritoryMap frame, WidgetEditor rows, AppearanceEditor colour picker and hex field, invite code box.
Skipped on purpose: the phone previews in AppearanceEditor and TextEditor (they show the APP, which has no website theme) and the
public shop page banner (shop owner's own look)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("136_web-theme-css-vars")
p.superseded_if('apps/web/src/lib/webTheme.ts', 'WEB_COLOURS_STORAGE_KEY', "146")
W = "apps/web/src/"

p.create(W + "lib/webTheme.ts", r"""import {
  DEFAULT_WEB_THEME, WEB_THEMES, currentPalette, parseWebTheme, radius, webThemeVars,
  type WebThemeKey, type WebThemeVar,
} from '@lelelolo/tokens';

/** Browser copy of the person's theme so the page opens in it before the account answers (the saved choice lives in staff_ui_prefs, Phase 29C). */
export const WEB_THEME_STORAGE_KEY = 'lelelolo.web.theme';

/** What components put in their styles. Every name is one of WEB_THEME_VARS (packages/tokens), so a theme can never miss one. */
const v = (name: WebThemeVar) => `var(${name})`;
export const themeVar = {
  page: v('--lx-page'), card: v('--lx-card'), cardBorder: v('--lx-card-border'), cardShadow: v('--lx-card-shadow'),
  cardRadius: v('--lx-card-radius'), controlRadius: v('--lx-control-radius'), font: v('--lx-font'),
} as const;

/** Variables of every theme with the website's palette (the website always uses the default palette; see Appearance). */
export const allThemeVars = (): Record<WebThemeKey, Record<WebThemeVar, string>> =>
  Object.fromEntries(WEB_THEMES.map((k) => [k, webThemeVars(k, currentPalette(), radius)])) as Record<WebThemeKey, Record<WebThemeVar, string>>;

/** Puts a theme in place now (no reload). remember: also keep it in this browser (false for a preview that is not saved yet). */
export const applyWebTheme = (key: WebThemeKey, remember = true): void => {
  const root = document.documentElement;
  for (const [name, value] of Object.entries(allThemeVars()[key])) root.style.setProperty(name, value);
  root.dataset.webTheme = key;
  if (!remember) return;
  try { window.localStorage.setItem(WEB_THEME_STORAGE_KEY, key); } catch { /* storage blocked: the theme still applies for this visit */ }
};

/** The theme remembered in this browser, or the default. */
export const storedWebTheme = (): WebThemeKey => {
  try { return parseWebTheme(window.localStorage.getItem(WEB_THEME_STORAGE_KEY)) ?? DEFAULT_WEB_THEME; } catch { return DEFAULT_WEB_THEME; }
};

/** Runs in <head> before the page draws. Plain ES5 on purpose (old Safari, Edge). An unknown or missing value keeps the default on <html>. */
export const themeBootScript = (): string =>
  `(function(){try{var t=${JSON.stringify(allThemeVars())};var k=window.localStorage.getItem(${JSON.stringify(WEB_THEME_STORAGE_KEY)});` +
  `if(!k||!Object.prototype.hasOwnProperty.call(t,k))return;var r=document.documentElement;for(var n in t[k]){r.style.setProperty(n,t[k][n]);}r.setAttribute('data-web-theme',k);}catch(e){}})();`;
""")

p.create(W + "lib/webTheme.test.ts", r"""import { describe, expect, it } from 'vitest';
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
""")

# ---------- layout ----------
p.replace_once(W + "app/layout.tsx",
"""import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { colors } from '@lelelolo/tokens';
import { BetaBanner } from '../components/BetaBanner';
""",
"""import type { CSSProperties } from 'react';
import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { IBM_Plex_Sans } from 'next/font/google';
import { DEFAULT_WEB_THEME, colors } from '@lelelolo/tokens';
import { BetaBanner } from '../components/BetaBanner';
import { allThemeVars, themeBootScript, themeVar } from '../lib/webTheme';

/** Sash theme font. Self-hosted by Next at build time (no request to Google from the browser); Thai falls back to Noto Sans Thai. */
const plex = IBM_Plex_Sans({ subsets: ['latin'], weight: ['400', '500', '600', '700'], display: 'swap', variable: '--lx-font-plex' });
""")
p.replace_once(W + "app/layout.tsx",
"""    <html lang="en">
      <body style={{ margin: 0, background: colors.background, color: colors.text, fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif' }}><BetaBanner />{children}</body>
    </html>""",
"""    // The head script may switch <html> to the person's saved theme before React starts, so its style can differ from the server's.
    <html lang="en" className={plex.variable} data-web-theme={DEFAULT_WEB_THEME} style={allThemeVars()[DEFAULT_WEB_THEME] as CSSProperties} suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeBootScript() }} /></head>
      <body style={{ margin: 0, background: themeVar.page, color: colors.text, fontFamily: themeVar.font }}><BetaBanner />{children}</body>
    </html>""")

# ---------- ui.tsx ----------
U = W + "components/ui.tsx"
p.replace_once(U,
"""import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
""",
"""import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { themeVar } from '../lib/webTheme';
""", done_if="import { themeVar } from '../lib/webTheme';")
p.replace_once(U,
"""  <section style={{ background: colors.surface, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: radius.lg, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</section>""",
"""  <section style={{ background: themeVar.card, border: themeVar.cardBorder, boxShadow: themeVar.cardShadow, borderRadius: themeVar.cardRadius, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</section>""")
p.replace_once(U,
"""      minHeight: minHitArea, padding: `0 ${spacing.lg}px`, borderRadius: radius.md, ...textStyles.h3, cursor:""",
"""      minHeight: minHitArea, padding: `0 ${spacing.lg}px`, borderRadius: themeVar.controlRadius, ...textStyles.h3, fontFamily: 'inherit', cursor:""")
p.replace_once(U,
"""const inputStyle: CSSProperties = { minHeight: minHitArea, padding: `0 ${spacing.md}px`, borderRadius: radius.md, border: `${sizes.borderThin}px solid ${colors.border}`, ...textStyles.body, background:""",
"""const inputStyle: CSSProperties = { minHeight: minHitArea, padding: `0 ${spacing.md}px`, borderRadius: themeVar.controlRadius, border: `${sizes.borderThin}px solid ${colors.border}`, ...textStyles.body, fontFamily: 'inherit', background:""")
p.replace_once(U,
"""<textarea style={{ ...inputStyle, padding: spacing.md, fontFamily: 'inherit' }}""",
"""<textarea style={{ ...inputStyle, padding: spacing.md }}""")
p.replace_once(U,
"""                minHeight: Math.max(sizes.chip, minHitArea), padding: `0 ${spacing.lg}px`, borderRadius: radius.pill, cursor: 'pointer', fontFamily: 'inherit',""",
"""                minHeight: Math.max(sizes.chip, minHitArea), padding: `0 ${spacing.lg}px`, borderRadius: themeVar.controlRadius, cursor: 'pointer', fontFamily: 'inherit',""")

# ---------- Shell ----------
S = W + "components/Shell.tsx"
p.replace_once(S,
"""import { useSession } from '../lib/useSession';
""",
"""import { useSession } from '../lib/useSession';
import { themeVar } from '../lib/webTheme';
""", done_if="import { themeVar } from '../lib/webTheme';")
p.replace_once(S,
"""                    style={{ padding: `${spacing.sm}px ${spacing.md}px ${spacing.sm}px ${spacing.lg}px`, borderRadius: radius.md, background:""",
"""                    style={{ padding: `${spacing.sm}px ${spacing.md}px ${spacing.sm}px ${spacing.lg}px`, borderRadius: themeVar.controlRadius, background:""")
p.replace_once(S,
"""      <nav aria-label="Main" style={{ width: 220, flexShrink: 0, padding: spacing.lg, borderRight: `${sizes.borderThin}px solid ${colors.border}`, background: colors.surface, display:""",
"""      <nav aria-label="Main" style={{ width: 220, flexShrink: 0, padding: spacing.lg, borderRight: themeVar.cardBorder, boxShadow: themeVar.cardShadow, background: themeVar.card, display:""")

# ---------- same pattern elsewhere ----------
p.replace_once(W + "components/TerritoryMap.tsx",
"""style={{ height, width: '100%', borderRadius: radius.md, border:""",
"""style={{ height, width: '100%', borderRadius: themeVar.controlRadius, border:""")
p.replace_once(W + "components/WidgetEditor.tsx",
"""padding: spacing.md, background: colors.background, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: radius.md }}>""",
"""padding: spacing.md, background: colors.background, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: themeVar.controlRadius }}>""")
p.replace_once(W + "components/AppearanceEditor.tsx",
"""border: `${sizes.borderThin}px solid ${siteColors.border}`, borderRadius: radius.md, background: siteColors.background, cursor: 'pointer' }}""",
"""border: `${sizes.borderThin}px solid ${siteColors.border}`, borderRadius: themeVar.controlRadius, background: siteColors.background, cursor: 'pointer' }}""")
p.replace_once(W + "components/AppearanceEditor.tsx",
"""style={{ minHeight: sizes.searchBar - spacing.sm, padding: `0 ${spacing.md}px`, borderRadius: radius.md, border:""",
"""style={{ minHeight: sizes.searchBar - spacing.sm, padding: `0 ${spacing.md}px`, borderRadius: themeVar.controlRadius, border:""")
p.replace_once(W + "app/a/[code]/page.tsx",
"""background: colors.background, borderRadius: radius.md, padding: spacing.md, textAlign: 'center' }}""",
"""background: colors.background, borderRadius: themeVar.controlRadius, padding: spacing.md, textAlign: 'center' }}""")

# imports for the files above (themeVar in, radius out where no longer used)
p.replace_once(W + "components/TerritoryMap.tsx",
"""import { openRing, type LatLng } from '@lelelolo/types';
""",
"""import { openRing, type LatLng } from '@lelelolo/types';
import { themeVar } from '../lib/webTheme';
""")
p.replace_once(W + "components/WidgetEditor.tsx",
"""import { radius, sizes, spacing, colors, textStyles } from '@lelelolo/tokens';
import type { HomeApp } from '@lelelolo/types';
""",
"""import { sizes, spacing, colors, textStyles } from '@lelelolo/tokens';
import type { HomeApp } from '@lelelolo/types';
import { themeVar } from '../lib/webTheme';
""")
p.replace_once(W + "components/AppearanceEditor.tsx",
"""import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, H2, Muted, Notice, Row, Stack } from './ui';""",
"""import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { themeVar } from '../lib/webTheme';
import { Button, Card, H2, Muted, Notice, Row, Stack } from './ui';""")
p.replace_once(W + "app/a/[code]/page.tsx",
"""import { colors, radius, spacing, textStyles } from '@lelelolo/tokens';
import { getClient } from '../../../lib/supabase';
""",
"""import { colors, spacing, textStyles } from '@lelelolo/tokens';
import { getClient } from '../../../lib/supabase';
import { themeVar } from '../../../lib/webTheme';
""")
p.replace_once(W + "components/Shell.tsx",
"""import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { canOpen""",
"""import { colors, minHitArea, spacing, textStyles } from '@lelelolo/tokens';
import { canOpen""")

p.apply()
