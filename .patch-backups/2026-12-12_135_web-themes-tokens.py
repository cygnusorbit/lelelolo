"""Phase 29A: website themes (Grab, Sash) as tokens, plus the written web admin standard.
- packages/tokens/src/webThemes.ts: theme list, labels, values, parseWebTheme(), webThemeVars() (CSS variables for Phase 29B).
- packages/tokens/src/webThemes.test.ts: readability of text on each theme's page and card, parse rules, every theme gives every variable.
- packages/tokens/src/index.ts: re-exports the new file.
- docs: new docs/WEB_ADMIN_STANDARD.md, MASTER_PLAN section 18, STATUS Phase 29 entry.
Decisions (user, 2026-12-12): website admin only; each staff member saves their own; accent = Appearance brand colour; first themes Grab (current) and Sash."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("135_web-themes-tokens")
p.superseded_if('packages/tokens/src/webThemes.ts', 'WEB_COLOUR_KEYS', "146")

p.create("packages/tokens/src/webThemes.ts", r"""// Website admin themes (Phase 29). A theme changes how the website looks (page, cards, corners, shadow, font), never the
// accent: the brand colour and the rest of the palette always come from Appearance (applyPalette). The phone apps do not use these.
// Each staff member picks one on My settings > Theme; it is saved per person (table staff_ui_prefs, migration 0040, Phase 29C).
import type { Palette, PaletteKey, radius } from './index';

/** Same list as the check on staff_ui_prefs.web_theme (migration 0040): change both together. */
export const WEB_THEMES = ['grab', 'sash'] as const;
export type WebThemeKey = (typeof WEB_THEMES)[number];
export const DEFAULT_WEB_THEME: WebThemeKey = 'grab';

/** A colour is either one of the seven Appearance colours or a fixed value that belongs to the theme. */
export type ThemeColour = { readonly palette: PaletteKey } | { readonly hex: string };

export type WebTheme = {
  readonly label: string;
  readonly description: string;
  /** Behind everything. */
  readonly page: ThemeColour;
  /** Cards, the side menu and the top bar. */
  readonly card: ThemeColour;
  /** Card edge: a 1 px line in the palette border colour, or none. */
  readonly cardBorder: boolean;
  /** CSS box-shadow of a card, or 'none'. */
  readonly cardShadow: string;
  readonly cardRadius: keyof typeof radius;
  /** Buttons, fields, selects and tabs. */
  readonly controlRadius: keyof typeof radius;
  /** CSS font-family list. Thai always falls back to Noto Sans Thai, then the computer's own font. */
  readonly font: string;
};

const THAI_AND_SYSTEM = '"Noto Sans Thai", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

export const WEB_THEME_SPEC: Readonly<Record<WebThemeKey, WebTheme>> = {
  // The website as it is today (Grab standard boxes, MASTER_PLAN section 16).
  grab: {
    label: 'Grab', description: 'White page, light grey cards with a thin line, round corners. The current look.',
    page: { palette: 'background' }, card: { palette: 'surface' }, cardBorder: true, cardShadow: 'none',
    cardRadius: 'lg', controlRadius: 'md', font: `system-ui, -apple-system, "Segoe UI", Roboto, ${THAI_AND_SYSTEM}`,
  },
  // Measured from the Sash admin demo (react.spruko.com/sash-js, 2026-12-12): grey page #F0F0F5, white cards, no line,
  // soft shadow 0 4px 25px rgba(168,180,208,.1), 7 px corners (nearest token: sm 6), 5 px buttons (sm 6), IBM Plex Sans.
  sash: {
    label: 'Sash', description: 'Grey page, white cards with a soft shadow, small corners, IBM Plex Sans.',
    page: { hex: '#F0F0F5' }, card: { palette: 'background' }, cardBorder: false, cardShadow: '0 4px 25px rgba(168, 180, 208, 0.1)',
    cardRadius: 'sm', controlRadius: 'sm', font: `var(--lx-font-plex), "IBM Plex Sans", ${THAI_AND_SYSTEM}`,
  },
};

/** A saved or stored value back to a theme, or null when it is not a known theme (old browser copy, edited storage). */
export const parseWebTheme = (raw: unknown): WebThemeKey | null =>
  typeof raw === 'string' && (WEB_THEMES as readonly string[]).includes(raw) ? (raw as WebThemeKey) : null;

export const themeColour = (c: ThemeColour, p: Palette): string => ('palette' in c ? p[c.palette] : c.hex);

/** The CSS variables names the website reads (Phase 29B sets them on <html>). */
export const WEB_THEME_VARS = ['--lx-page', '--lx-card', '--lx-card-border', '--lx-card-shadow', '--lx-card-radius', '--lx-control-radius', '--lx-font'] as const;
export type WebThemeVar = (typeof WEB_THEME_VARS)[number];

/** Every variable for one theme with the current palette and radius tokens. */
export const webThemeVars = (key: WebThemeKey, p: Palette, r: typeof radius): Record<WebThemeVar, string> => {
  const t = WEB_THEME_SPEC[key];
  return {
    '--lx-page': themeColour(t.page, p),
    '--lx-card': themeColour(t.card, p),
    '--lx-card-border': t.cardBorder ? `1px solid ${p.border}` : '0 solid transparent',
    '--lx-card-shadow': t.cardShadow,
    '--lx-card-radius': `${r[t.cardRadius]}px`,
    '--lx-control-radius': `${r[t.controlRadius]}px`,
    '--lx-font': t.font,
  };
};
""")

p.create("packages/tokens/src/webThemes.test.ts", r"""import { describe, expect, it } from 'vitest';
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
""")

p.replace_once("packages/tokens/src/index.ts",
"""export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;""",
"""export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;

// Website admin themes (Phase 29): page, cards, corners, shadow and font of the website. The accent stays the palette above.
export * from './webThemes';""", done_if="export * from './webThemes';")

p.create("docs/WEB_ADMIN_STANDARD.md", r"""# Website admin standard (Master and franchise website, apps/web)

Last updated: 2026-12-12 (Phase 29A). The phone apps follow MASTER_PLAN section 16 (Grab); this file is only for the website.

## Themes
- Each staff member picks a theme on **My settings > Theme** and saves it to their own account (table `staff_ui_prefs`,
  migration 0040). A copy is kept in the browser (`lelelolo.web.theme`) so the page opens in the right theme with no flash.
- A theme changes the page background, cards, corners, shadow and font. It never changes the accent: the brand colour and the other
  six Appearance colours always come from Appearance.
- Themes live in `packages/tokens/src/webThemes.ts` (`WEB_THEME_SPEC`). The database accepts the same names (keep both lists equal).

| | Grab (default, the current look) | Sash |
|---|---|---|
| Page | Appearance Background | fixed grey `#F0F0F5` |
| Cards, side menu | Appearance Cards colour, 1 px line, no shadow | Appearance Background (white), no line, soft shadow |
| Card corners | `radius.lg` 16 | `radius.sm` 6 (Sash uses 7) |
| Buttons, fields, tabs corners | `radius.md` 12 | `radius.sm` 6 (Sash uses 5) |
| Font | the computer's own font | IBM Plex Sans |
| Accent | Appearance brand colour | Appearance brand colour |

Source for Sash: the Sash React admin demo, Dashboard 01, measured in the browser on 2026-12-12.

## How code uses a theme (Phase 29B, done)
- Website components read CSS variables, never a theme directly: `--lx-page`, `--lx-card`, `--lx-card-border`, `--lx-card-shadow`,
  `--lx-card-radius`, `--lx-control-radius`, `--lx-font` (`WEB_THEME_VARS`). `webThemeVars()` makes the values.
- Shared pieces stay in `apps/web/src/components/ui.tsx` (Card, Button, Field, Select, Switch, Table, Tabs...). A page never sets its
  own colours, corners, shadows or fonts.
- Every theme must keep text and soft text at 4.5:1 on its page and cards (test in `webThemes.test.ts`).
- `apps/web/src/lib/webTheme.ts`: `themeVar` (what components use), `applyWebTheme()` (switch now, no reload), `storedWebTheme()`,
  `themeBootScript()` (in `<head>` of `app/layout.tsx`, sets the saved theme before the first paint). IBM Plex Sans is self-hosted
  by `next/font` (CSS variable `--lx-font-plex`).
- To try a theme before the Theme page exists: in the browser console `localStorage.setItem('lelelolo.web.theme','sash')`, then reload.
- Not themed on purpose: the phone previews on Appearance (they show the app) and the public shop page banner.

## Saving and the Theme page (Phase 29C, 29D)
- Page: My settings > Theme (`apps/web/src/app/settings/theme/page.tsx`, access area `staff`). Clicking a theme previews it on that
  page only (`applyWebTheme(key, false)`); Save theme calls `set_web_theme`; Back to default calls `reset_web_theme`.
- Database (migration 0040): `get_web_theme()` returns the saved name or null; only Master and franchise staff can save.
- `useSyncWebTheme` (`lib/useWebTheme.ts`, called by Shell) asks once per signed-in person per tab and puts their saved theme in place,
  or the default when they never chose one. If the database cannot be asked, the browser copy stays.
- Adding a theme: add it to `WEB_THEMES` and `WEB_THEME_SPEC` (packages/tokens) and to the check and function in a new migration
  (same list as 0040). The tests in packages/tokens, apps/web and packages/db-tests fail until all three agree.

## Page rules (all themes)
- One page = title (H1), then tabs if the page has more than one box (`Tabs`, one box per tab), then cards.
- Switches are always the Toggle-Slide `Switch`, never a check mark.
- Not built yet (later phase, after themes): top bar, page header with breadcrumb, stat cards, card header row, confirm dialog
  instead of `window.confirm`, toasts.
""")

p.replace_once("docs/MASTER_PLAN.md",
"""## 17. Language (follows Grab, 2026-12-12)""",
"""## 18. Website admin themes (2026-12-12)
- The website (Master and franchise) has themes; each staff member picks one and it is saved to their own account. First themes: Grab (current look, default) and Sash (grey page, white cards with a soft shadow, small corners, IBM Plex Sans).
- A theme never changes the accent: the brand colour always comes from Appearance. Themes do not affect the phone apps.
- Full rules: docs/WEB_ADMIN_STANDARD.md.

## 17. Language (follows Grab, 2026-12-12)""", done_if="## 18. Website admin themes")

p.replace_once("docs/STATUS.md",
"""## Phase 28A (2026-12-12): language like Grab""",
"""## Phase 29 (2026-12-12): website themes (Grab, Sash), saved per staff member
- Decisions (user): website admin only; each staff member saves their own; accent stays the Appearance brand colour; themes Grab (default) and Sash (font IBM Plex Sans).
- 29A done: theme tokens in packages/tokens `webThemes.ts` (`WEB_THEMES`, `WEB_THEME_SPEC`, `parseWebTheme`, `webThemeVars`) with tests; docs/WEB_ADMIN_STANDARD.md; MASTER_PLAN section 18. No database change, nothing on screen yet.
- Next: 29B website reads CSS variables (ui.tsx, Shell.tsx, layout.tsx; IBM Plex Sans via next/font), 29C migration 0039 `staff_ui_prefs` + `set_web_theme`, 29D My settings > Theme page, 29E check every page in both themes.
- Also on 2026-12-12: Appearance (Master and franchise) shows Colours and Text on their own tabs (shared `Tabs` in apps/web `ui.tsx`).

## Phase 28A (2026-12-12): language like Grab""", done_if="## Phase 29 (2026-12-12)")

p.apply()
