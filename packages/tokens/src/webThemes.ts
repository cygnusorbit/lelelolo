// Website admin themes (Phase 29). A theme changes how the website looks (page, cards, corners, shadow, font), never the
// accent: the brand colour and the rest of the palette always come from Appearance (applyPalette). The phone apps do not use these.
// Each staff member picks one on My settings > Theme; it is saved per person (table staff_ui_prefs, migration 0039, Phase 29C).
import type { Palette, PaletteKey, radius } from './index';

/** Same list as the check on staff_ui_prefs.web_theme (migration 0039): change both together. */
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
