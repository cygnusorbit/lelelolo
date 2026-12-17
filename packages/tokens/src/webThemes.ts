// Website admin themes (Phase 29, 29F). A theme changes how the website looks (page, cards, lines, text, menu, top bar, status colours,
// corners, shadow, font, frame sizes), never the accent: the brand colour and the rest of the palette always come from Appearance
// (applyPalette). The phone apps do not use these. Each staff member picks one on Look and feel > Theme and may change every colour of it;
// both are saved per person (table staff_ui_prefs, migrations 0040 and 0041).
import { derivedColors, textStyles, type Palette, type PaletteKey, type radius } from './index';

/** Same list as the check on staff_ui_prefs.web_theme (migration 0040): change both together. */
export const WEB_THEMES = ['grab', 'sash'] as const;
export type WebThemeKey = (typeof WEB_THEMES)[number];
export const DEFAULT_WEB_THEME: WebThemeKey = 'grab';

/** A colour is either one of the seven Appearance colours or a fixed value that belongs to the theme. */
export type ThemeColour = { readonly palette: PaletteKey } | { readonly hex: string };

/** Every colour a person may change per theme. Same list as app.valid_web_colours() in migration 0041: change both together. */
export const WEB_COLOUR_KEYS = ['page', 'card', 'line', 'text', 'muted', 'menu', 'menuText', 'topBar', 'success', 'danger', 'warning', 'info'] as const;
export type WebColourKey = (typeof WEB_COLOUR_KEYS)[number];
export const WEB_COLOUR_LABELS: Readonly<Record<WebColourKey, { readonly name: string; readonly help: string }>> = {
  page: { name: 'Page', help: 'Behind everything.' },
  card: { name: 'Cards', help: 'Boxes on the page.' },
  line: { name: 'Lines', help: 'Edges of cards, tables, fields and the top bar.' },
  text: { name: 'Text', help: 'Titles and body text.' },
  muted: { name: 'Soft text', help: 'Helper text, captions and menu group names.' },
  menu: { name: 'Side menu', help: 'Background of the side menu.' },
  menuText: { name: 'Menu links', help: 'Links in the side menu.' },
  topBar: { name: 'Top bar', help: 'The bar above the page.' },
  success: { name: 'Success', help: 'Good news and confirmations.' },
  danger: { name: 'Danger', help: 'Errors and risky actions.' },
  warning: { name: 'Warning', help: 'Things to watch.' },
  info: { name: 'Info', help: 'Neutral highlights.' },
};
export type WebColours = Readonly<Record<WebColourKey, string>>;
/** The colours a person changed for one theme. A colour that is not here keeps the theme's own value. */
export type WebColourOverrides = Readonly<Partial<Record<WebColourKey, string>>>;
export type WebColourMap = Readonly<Partial<Record<WebThemeKey, WebColourOverrides>>>;

/** Sizes of the page frame (menu, top bar, content). Numbers are pixels. */
export type WebFrame = {
  readonly topBar: boolean;
  readonly menuWidth: number;
  /** Minimum height of one menu link; 0 = as tall as its text. */
  readonly menuItemHeight: number;
  /** Menu links use the control corner radius (true) or square corners (false). */
  readonly menuItemRounded: boolean;
  /** The open page's link gets a tinted background (true) or only the brand colour on its text (false). */
  readonly menuActiveFill: boolean;
  readonly contentPad: number;
  /** Page title size and weight; null = the app's own h1 style. */
  readonly titleSize: number | null;
  readonly titleWeight: number | null;
  /** Inside a card: padding around the content, the header row (title) padding and whether the header has a line under it. */
  readonly cardPad: number;
  readonly cardHeadPad: string;
  readonly cardHeadLine: boolean;
  /** Card title size and weight; null = the app's h2 style. */
  readonly cardTitleSize: number | null;
  readonly cardTitleWeight: number | null;
  /** Tables: header cells in capitals, and the padding of a cell. */
  readonly tableUpper: boolean;
  readonly cellPad: number;
};

export type WebTheme = {
  readonly label: string;
  readonly description: string;
  readonly colours: Readonly<Record<WebColourKey, ThemeColour>>;
  /** Card edge: a 1 px line in the line colour, or none. */
  readonly cardBorder: boolean;
  /** CSS box-shadow of a card, or 'none'. */
  readonly cardShadow: string;
  readonly cardRadius: keyof typeof radius;
  /** Buttons, fields, selects and tabs. */
  readonly controlRadius: keyof typeof radius;
  /** CSS font-family list. Thai always falls back to Noto Sans Thai, then the computer's own font. */
  readonly font: string;
  readonly frame: WebFrame;
};

const THAI_AND_SYSTEM = '"Noto Sans Thai", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

export const WEB_THEME_SPEC: Readonly<Record<WebThemeKey, WebTheme>> = {
  // The website as it is today (Grab standard boxes, MASTER_PLAN section 16). Status colours are the app's fixed ones (packages/tokens index.ts).
  grab: {
    label: 'Grab', description: 'White page, light grey cards with a thin line, round corners. The current look.',
    colours: {
      page: { palette: 'background' }, card: { palette: 'surface' }, line: { palette: 'border' }, text: { palette: 'text' }, muted: { palette: 'textMuted' },
      menu: { palette: 'surface' }, menuText: { palette: 'textMuted' }, topBar: { palette: 'surface' },
      success: { hex: '#15803D' }, danger: { hex: '#B91C1C' }, warning: { hex: '#B45309' }, info: { hex: '#0369A1' },
    },
    cardBorder: true, cardShadow: 'none', cardRadius: 'lg', controlRadius: 'md', font: `system-ui, -apple-system, "Segoe UI", Roboto, ${THAI_AND_SYSTEM}`,
    frame: { topBar: false, menuWidth: 220, menuItemHeight: 0, menuItemRounded: true, menuActiveFill: true, contentPad: 24, titleSize: null, titleWeight: null,
      cardPad: 16, cardHeadPad: '16px 16px 0', cardHeadLine: false, cardTitleSize: null, cardTitleWeight: null, tableUpper: false, cellPad: 8 },
  },
  // Measured from the Sash admin demo (react.spruko.com/sash-js, 2026-12-12). Colours: page #F0F0F5, text #282F53, soft text #74829C,
  // lines #E9EDF4, success #09AD95, danger #E82646, warning #F7B731, info #05C3FB. Cards, menu and top bar are the Appearance background
  // colour (white by default). Card: no line, shadow 0 4px 25px rgba(168,180,208,.1), 7 px corners (nearest token: sm 6), 5 px buttons (sm 6).
  // Frame: menu 270 px wide, links 50 px tall with square corners and no tint, top bar 75 px, IBM Plex Sans.
  sash: {
    label: 'Sash', description: 'Grey page, white cards with a soft shadow, top bar, small corners, IBM Plex Sans.',
    colours: {
      page: { hex: '#F0F0F5' }, card: { palette: 'background' }, line: { hex: '#E9EDF4' }, text: { hex: '#282F53' }, muted: { hex: '#74829C' },
      menu: { palette: 'background' }, menuText: { hex: '#282F53' }, topBar: { palette: 'background' },
      success: { hex: '#09AD95' }, danger: { hex: '#E82646' }, warning: { hex: '#F7B731' }, info: { hex: '#05C3FB' },
    },
    cardBorder: false, cardShadow: '0 4px 25px rgba(168, 180, 208, 0.1)', cardRadius: 'sm', controlRadius: 'sm', font: `var(--lx-font-plex), "IBM Plex Sans", ${THAI_AND_SYSTEM}`,
    frame: { topBar: true, menuWidth: 270, menuItemHeight: 50, menuItemRounded: false, menuActiveFill: false, contentPad: 32, titleSize: 20, titleWeight: 500,
      cardPad: 25, cardHeadPad: '19px 24px', cardHeadLine: true, cardTitleSize: 16, cardTitleWeight: 500, tableUpper: true, cellPad: 16 },
  },
};

/** The top bar height of a theme that has one. */
export const TOP_BAR_HEIGHT = 75;

/** A saved or stored value back to a theme, or null when it is not a known theme (old browser copy, edited storage). */
export const parseWebTheme = (raw: unknown): WebThemeKey | null =>
  typeof raw === 'string' && (WEB_THEMES as readonly string[]).includes(raw) ? (raw as WebThemeKey) : null;

export const themeColour = (c: ThemeColour, p: Palette): string => ('palette' in c ? p[c.palette] : c.hex);

const HEX6 = /^#[0-9A-Fa-f]{6}$/;
/** One colour value: exactly #RRGGBB (any case), returned in capitals; anything else is null. */
export const parseWebColour = (raw: unknown): string | null => (typeof raw === 'string' && HEX6.test(raw) ? raw.toUpperCase() : null);

/** Stored colour changes (from the account or the browser) back to a clean map: unknown themes, unknown colours and bad values are dropped. */
export const parseWebColours = (raw: unknown): WebColourMap => {
  const out: Partial<Record<WebThemeKey, Partial<Record<WebColourKey, string>>>> = {};
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) return out;
  for (const theme of WEB_THEMES) {
    const one = (raw as Record<string, unknown>)[theme];
    if (typeof one !== 'object' || one === null || Array.isArray(one)) continue;
    const clean: Partial<Record<WebColourKey, string>> = {};
    for (const k of WEB_COLOUR_KEYS) {
      const hex = parseWebColour((one as Record<string, unknown>)[k]);
      if (hex) clean[k] = hex;
    }
    if (Object.keys(clean).length > 0) out[theme] = clean;
  }
  return out;
};

/** The colours of a theme with the website palette, then the person's changes on top. */
export const webColours = (key: WebThemeKey, p: Palette, overrides?: WebColourOverrides): WebColours => {
  const spec = WEB_THEME_SPEC[key].colours;
  const out = {} as Record<WebColourKey, string>;
  for (const k of WEB_COLOUR_KEYS) out[k] = parseWebColour(overrides?.[k]) ?? themeColour(spec[k], p);
  return out;
};

/** The CSS variables names the website reads (Phase 29B sets them on <html>). */
export const WEB_THEME_VARS = [
  '--lx-page', '--lx-card', '--lx-card-border', '--lx-card-shadow', '--lx-card-radius', '--lx-control-radius', '--lx-font',
  '--lx-line', '--lx-text', '--lx-muted', '--lx-menu', '--lx-menu-text', '--lx-topbar', '--lx-success', '--lx-danger', '--lx-warning', '--lx-info',
  '--lx-menu-width', '--lx-topbar-display', '--lx-topbar-height', '--lx-menu-item-height', '--lx-menu-item-radius', '--lx-menu-active-bg', '--lx-menu-head-line', '--lx-content-pad', '--lx-title-size', '--lx-title-weight',
  '--lx-card-pad', '--lx-card-head-pad', '--lx-card-head-line', '--lx-card-title-size', '--lx-card-title-weight', '--lx-th-transform', '--lx-th-colour', '--lx-cell-pad',
] as const;
export type WebThemeVar = (typeof WEB_THEME_VARS)[number];

/** Every variable for one theme with the current palette and radius tokens, and the person's colour changes for that theme. */
export const webThemeVars = (key: WebThemeKey, p: Palette, r: typeof radius, overrides?: WebColourOverrides): Record<WebThemeVar, string> => {
  const t = WEB_THEME_SPEC[key];
  const c = webColours(key, p, overrides);
  const f = t.frame;
  return {
    '--lx-page': c.page,
    '--lx-card': c.card,
    '--lx-card-border': t.cardBorder ? `1px solid ${c.line}` : '0 solid transparent',
    '--lx-card-shadow': t.cardShadow,
    '--lx-card-radius': `${r[t.cardRadius]}px`,
    '--lx-control-radius': `${r[t.controlRadius]}px`,
    '--lx-font': t.font,
    '--lx-line': c.line, '--lx-text': c.text, '--lx-muted': c.muted, '--lx-menu': c.menu, '--lx-menu-text': c.menuText, '--lx-topbar': c.topBar,
    '--lx-success': c.success, '--lx-danger': c.danger, '--lx-warning': c.warning, '--lx-info': c.info,
    '--lx-menu-width': `${f.menuWidth}px`,
    '--lx-topbar-display': f.topBar ? 'flex' : 'none',
    '--lx-topbar-height': f.topBar ? `${TOP_BAR_HEIGHT}px` : '0px',
    '--lx-menu-item-height': `${f.menuItemHeight}px`,
    '--lx-menu-item-radius': f.menuItemRounded ? `${r[t.controlRadius]}px` : '0px',
    '--lx-menu-active-bg': f.menuActiveFill ? derivedColors(p).primarySoft : 'transparent',
    '--lx-menu-head-line': f.topBar ? `1px solid ${c.line}` : 'none',
    '--lx-content-pad': `${f.contentPad}px`,
    '--lx-title-size': `${f.titleSize ?? textStyles.h1.fontSize}px`,
    '--lx-title-weight': String(f.titleWeight ?? textStyles.h1.fontWeight),
    '--lx-card-pad': `${f.cardPad}px`,
    '--lx-card-head-pad': f.cardHeadPad,
    '--lx-card-head-line': f.cardHeadLine ? `1px solid ${c.line}` : 'none',
    '--lx-card-title-size': `${f.cardTitleSize ?? textStyles.h2.fontSize}px`,
    '--lx-card-title-weight': String(f.cardTitleWeight ?? textStyles.h2.fontWeight),
    '--lx-th-transform': f.tableUpper ? 'uppercase' : 'none',
    '--lx-th-colour': f.tableUpper ? c.text : c.muted,
    '--lx-cell-pad': `${f.cellPad}px`,
  };
};
