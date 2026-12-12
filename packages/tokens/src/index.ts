// Single source of design tokens. Apps must import from here; never hard-code colours, spacing or fonts.
// Seven brand colours can be changed by an admin (website: Appearance). The apps put them in place with applyPalette() before the
// first screen draws (ThemeProvider in packages/ui), so every screen that reads `colors` below gets the admin's colours.

/** The colours an admin may change. The database stores the same seven (table app_appearance, migration 0019) and checks the same rules. */
export const PALETTE_KEYS = ['primary', 'primaryText', 'background', 'surface', 'border', 'text', 'textMuted'] as const;
export type PaletteKey = (typeof PALETTE_KEYS)[number];
export type Palette = Record<PaletteKey, string>;

/** Platform default: lelelolo blue on white, Grab-style layout. Same values as app.default_appearance() in migration 0019. */
export const defaultPalette: Readonly<Palette> = Object.freeze({
  primary: '#1494B8',
  primaryText: '#FFFFFF',
  background: '#FFFFFF',
  surface: '#F4F6F7',
  border: '#E1E6EA',
  text: '#1C2329',
  textMuted: '#5C6873',
});

/**
 * Minimum contrast per pair (WCAG 2.1): 4.5 for body text, 3 for large bold text and controls (buttons, switches).
 * Mirrored by app.palette_problem() in migration 0019: change both together.
 */
export const CONTRAST_RULES: ReadonlyArray<readonly [PaletteKey, PaletteKey, number]> = [
  ['text', 'background', 4.5],
  ['text', 'surface', 4.5],
  ['textMuted', 'background', 4.5],
  ['textMuted', 'surface', 4.5],
  ['primaryText', 'primary', 3],
  ['primary', 'background', 3],
];

const HEX = /^#[0-9A-F]{6}$/;
const SHORT_HEX = /^#[0-9A-F]{3}$/;

/** '#1494b8', ' #1494B8 ' and '#19B' become upper-case 6-digit hex; anything else is null. */
export const normalizeHex = (value: string): string | null => {
  const v = value.trim().toUpperCase();
  const full = SHORT_HEX.test(v) ? `#${v.slice(1, 2).repeat(2)}${v.slice(2, 3).repeat(2)}${v.slice(3, 4).repeat(2)}` : v;
  return HEX.test(full) ? full : null;
};

const channel = (hex: string, at: number): number => {
  const c = parseInt(hex.slice(at, at + 2), 16) / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
};
/** WCAG relative luminance of a 6-digit hex colour (0 black to 1 white). */
export const luminance = (hex: string): number => 0.2126 * channel(hex, 1) + 0.7152 * channel(hex, 3) + 0.0722 * channel(hex, 5);
/** WCAG contrast ratio, 1 to 21. */
export const contrastRatio = (a: string, b: string): number => {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
};

export type ContrastProblem = { fore: PaletteKey; back: PaletteKey; ratio: number; min: number };
/** Every rule in CONTRAST_RULES that the palette breaks (empty = fine). */
export const contrastProblems = (p: Palette): ContrastProblem[] =>
  CONTRAST_RULES.flatMap(([fore, back, min]) => {
    const ratio = contrastRatio(p[fore], p[back]);
    return ratio + 1e-9 < min ? [{ fore, back, ratio, min }] : [];
  });

/**
 * Reads a palette from storage or the server. Returns null unless all seven colours are valid hex and pass the contrast rules,
 * so a broken or unreadable value can never reach the screens.
 */
export const parsePalette = (raw: unknown): Palette | null => {
  if (typeof raw !== 'object' || raw === null) return null;
  const read = (key: PaletteKey): string | null => {
    const v: unknown = Reflect.get(raw, key);
    return typeof v === 'string' ? normalizeHex(v) : null;
  };
  const primary = read('primary');
  const primaryText = read('primaryText');
  const background = read('background');
  const surface = read('surface');
  const border = read('border');
  const text = read('text');
  const textMuted = read('textMuted');
  if (!primary || !primaryText || !background || !surface || !border || !text || !textMuted) return null;
  const palette: Palette = { primary, primaryText, background, surface, border, text, textMuted };
  return contrastProblems(palette).length === 0 ? palette : null;
};

const toHexByte = (n: number): string => Math.round(Math.min(255, Math.max(0, n))).toString(16).padStart(2, '0').toUpperCase();
const byte = (hex: string, at: number): number => parseInt(hex.slice(at, at + 2), 16);
/** Mixes two hex colours: t = 0 gives a, t = 1 gives b. */
export const mixHex = (a: string, b: string, t: number): string =>
  `#${[1, 3, 5].map((at) => toHexByte(byte(a, at) + (byte(b, at) - byte(a, at)) * t)).join('')}`;

const INK_STEP = 0.08;
const INK_MAX_STEPS = 24;
/** The primary colour made darker (or lighter on a dark background) until small text in it is readable on the background (4.5:1). */
export const inkFor = (primary: string, background: string): string => {
  const toward = luminance(background) > 0.5 ? '#000000' : '#FFFFFF';
  let c = primary;
  for (let i = 0; i < INK_MAX_STEPS && contrastRatio(c, background) < 4.5; i += 1) c = mixHex(c, toward, INK_STEP);
  return c;
};

const SOFT_MIX = 0.88;
/** Colours worked out from the palette: a light tint of the primary (tiles, banners) and a darker primary for small text and chat bubbles. */
export const derivedColors = (p: Palette) => {
  const primaryInk = inkFor(p.primary, p.background);
  // Text on primaryInk: the admin's "text on brand colour" when it is readable there, otherwise the background colour (always 4.5:1, see inkFor).
  const onPrimaryInk = contrastRatio(p.primaryText, primaryInk) >= 4.5 ? p.primaryText : p.background;
  return { primarySoft: mixHex(p.primary, p.background, SOFT_MIX), primaryInk, onPrimaryInk };
};

const fixedColors = {
  success: '#15803D',
  warning: '#B45309',
  danger: '#B91C1C',
  onDanger: '#FFFFFF',
  sponsored: '#7C3AED',
  toggleOff: '#B8C0C7',
  toggleKnob: '#FFFFFF',
} as const;

export type Colors = Palette & ReturnType<typeof derivedColors> & { readonly [K in keyof typeof fixedColors]: string };
const live: Colors = { ...defaultPalette, ...derivedColors(defaultPalette), ...fixedColors };

/** Read-only for screens. Only applyPalette() changes it. */
export const colors: Readonly<Colors> = live;

/** Puts a checked palette in place (call before the first screen draws). Returns false and changes nothing when it is invalid. */
export const applyPalette = (raw: unknown): boolean => {
  const p = parsePalette(raw);
  if (!p) return false;
  Object.assign(live, p, derivedColors(p));
  return true;
};

/** The seven admin colours currently in use. */
export const currentPalette = (): Palette => ({
  primary: live.primary, primaryText: live.primaryText, background: live.background, surface: live.surface, border: live.border, text: live.text, textMuted: live.textMuted,
});

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;
export const radius = { sm: 6, md: 12, lg: 20, xl: 28, pill: 999 } as const;
export const fontSizes = { caption: 12, body: 15, title: 18, headline: 24 } as const;
export const fontWeights = { regular: '400', medium: '500', semibold: '600', bold: '700' } as const;
export const minHitArea = 44;
export const sizes = {
  avatar: 96, pin: 44, toggleTrackWidth: 48, toggleTrackHeight: 28, toggleKnob: 22, sliderThumb: 24, sliderTrack: 4, labelColumn: 64, photo: 200, borderThin: 1, borderThick: 2,
  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, tileColumn: 76, railCard: 220, badge: 20, searchBar: 48, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, sosButton: 128,
} as const;

export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;
export type Tokens = typeof tokens;
