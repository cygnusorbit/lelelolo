// Single source of design tokens. Apps must import from here; never hard-code colours, spacing or fonts.
// Seven brand colours can be changed by an admin (website: Appearance). The apps put them in place with applyPalette() before the
// first screen draws (ThemeProvider in packages/ui), so every screen that reads `colors` below gets the admin's colours.

/** The colours an admin may change. The database stores the same seven (table app_appearance, migration 0019) and checks the same rules. */
export const PALETTE_KEYS = ['primary', 'primaryText', 'background', 'surface', 'border', 'text', 'textMuted'] as const;
export type PaletteKey = (typeof PALETTE_KEYS)[number];
export type Palette = Record<PaletteKey, string>;

/** Platform default: deep teal on white (the redesign of 2026-12-31). Same values as app.default_appearance() in migration 0116. */
export const defaultPalette: Readonly<Palette> = Object.freeze({
  primary: '#0B4F63',
  primaryText: '#FFFFFF',
  background: '#FFFFFF',
  surface: '#F4F7F8',
  border: '#D5DFE3',
  text: '#10262E',
  textMuted: '#52676F',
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
  /** A QR code is always dark on light, whatever the theme, or phone cameras cannot read it. */
  qrInk: '#000000',
  qrPaper: '#FFFFFF',
} as const;

// ===== Look: corners, shadow, spacing, button height, icons, the buttons on Home and three extra colours. An admin sets them on the website
// (Appearance: Boxes, Pictures and icons, Home sections); the apps put them in place with applyLook() before the first screen draws, like the colours.
// Same limits as table app_look (migration 0116): change both together. =====
export const SHADOWS = ['none', 'soft', 'strong'] as const;
export type ShadowStyle = (typeof SHADOWS)[number];
export const SPACES = ['compact', 'normal', 'roomy'] as const;
export type SpaceStyle = (typeof SPACES)[number];
export const SERVICE_ICON_STYLES = ['coloured', 'line'] as const;
export type ServiceIconStyle = (typeof SERVICE_ICON_STYLES)[number];
export const TAB_ICON_STYLES = ['line', 'filled'] as const;
export type TabIconStyle = (typeof TAB_ICON_STYLES)[number];
/** Lowest and highest value of each number an admin may set. */
export const LOOK_LIMITS = { cornerControl: [0, 28], cornerCard: [0, 28], buttonHeight: [44, 60], serviceIconSize: [28, 48] } as const;
export type Look = {
  /** null = the brand colour. */
  headerColor: string | null;
  offerColor: string;
  /** Colour of line icons in Services. null = the brand colour made readable. */
  lineIconColor: string | null;
  cornerControl: number;
  cornerCard: number;
  shadow: ShadowStyle;
  cardLines: boolean;
  buttonHeight: number;
  space: SpaceStyle;
  showScan: boolean;
  showRewards: boolean;
  showAccount: boolean;
  showFloating: boolean;
  serviceIcons: ServiceIconStyle;
  tabIcons: TabIconStyle;
  serviceIconSize: number;
  /** Pictures the admin uploaded (paths in the look-pictures bucket). null = the starting picture. */
  noPhotoPath: string | null;
  bellPath: string | null;
};
export const defaultLook: Readonly<Look> = Object.freeze({
  headerColor: null, offerColor: '#C2410C', lineIconColor: null, cornerControl: 4, cornerCard: 4, shadow: 'soft', cardLines: true, buttonHeight: 52, space: 'normal',
  showScan: true, showRewards: true, showAccount: true, showFloating: true, serviceIcons: 'coloured', tabIcons: 'line', serviceIconSize: 48, noPhotoPath: null, bellPath: null,
});

const LIGHT = '#FFFFFF';
const DARK = '#10262E';
/** Text that is readable on any colour: white when it reaches 4.5:1 there, otherwise the better of white and near-black. */
export const readableText = (back: string): string => (contrastRatio(LIGHT, back) >= 4.5 || contrastRatio(LIGHT, back) >= contrastRatio(DARK, back) ? LIGHT : DARK);
const lookColors = (p: Palette, look: Look) => {
  const header = look.headerColor ?? p.primary;
  return { header, onHeader: readableText(header), offer: look.offerColor, onOffer: readableText(look.offerColor), lineIcon: look.lineIconColor ?? inkFor(p.primary, p.background) };
};

export type Colors = Palette & ReturnType<typeof derivedColors> & ReturnType<typeof lookColors> & { readonly [K in keyof typeof fixedColors]: string };
let liveLook: Look = { ...defaultLook };
const live: Colors = { ...defaultPalette, ...derivedColors(defaultPalette), ...lookColors(defaultPalette, defaultLook), ...fixedColors };

/** Read-only for screens. Only applyPalette() changes it. */
export const colors: Readonly<Colors> = live;

/** Puts a checked palette in place (call before the first screen draws). Returns false and changes nothing when it is invalid. */
export const applyPalette = (raw: unknown): boolean => {
  const p = parsePalette(raw);
  if (!p) return false;
  Object.assign(live, p, derivedColors(p), lookColors(p, liveLook));
  return true;
};

/** The seven admin colours currently in use. */
export const currentPalette = (): Palette => ({
  primary: live.primary, primaryText: live.primaryText, background: live.background, surface: live.surface, border: live.border, text: live.text, textMuted: live.textMuted,
});

type SpaceName = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'xxl';
const SPACE_STEPS: Readonly<Record<SpaceStyle, Readonly<Record<SpaceName, number>>>> = {
  compact: { xs: 4, sm: 6, md: 10, lg: 12, xl: 18, xxl: 24 },
  normal: { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 },
  roomy: { xs: 6, sm: 10, md: 14, lg: 20, xl: 30, xxl: 40 },
};
/** The distances of a look, without putting them in place (the website preview). */
export const spacingFor = (space: SpaceStyle): Record<SpaceName, number> => ({ ...SPACE_STEPS[space] });
const liveSpacing: Record<SpaceName, number> = spacingFor(defaultLook.space);
/** Read-only for screens. Only applyLook() changes it. */
export const spacing: Readonly<Record<SpaceName, number>> = liveSpacing;

/** From this corner on, buttons, fields and avatars are drawn fully round. */
export const FULL_ROUND_FROM = 28;
const ROUND = 999;
/**
 * The corners of a look. `control` is for buttons, fields, chips and slide toggles; `lg` and `xl` for cards, sheets and heroes; `sm` and `md` for tags and pictures.
 * `pill` follows `control` (avatars, badges, chips). `round` is always a circle: only for a dot on the map, a slider's thumb and the SOS button.
 */
export const radiusFor = (look: Pick<Look, 'cornerControl' | 'cornerCard'>) => {
  const control = look.cornerControl >= FULL_ROUND_FROM ? ROUND : look.cornerControl;
  return { sm: Math.min(6, look.cornerCard), md: Math.min(12, look.cornerCard), lg: look.cornerCard, xl: Math.round(look.cornerCard * 1.5), control, pill: control, round: ROUND };
};
const liveRadius: ReturnType<typeof radiusFor> = radiusFor(defaultLook);
/** Read-only for screens. Only applyLook() changes it. */
export const radius: Readonly<ReturnType<typeof radiusFor>> = liveRadius;

const SHADOW_STEPS: Readonly<Record<ShadowStyle, { y: number; blur: number; opacity: number; elevation: number }>> = {
  none: { y: 0, blur: 0, opacity: 0, elevation: 0 },
  soft: { y: 2, blur: 8, opacity: 0.12, elevation: 2 },
  strong: { y: 6, blur: 16, opacity: 0.26, elevation: 8 },
};
/** The shadow of a card for the phone apps (spread it into a style that has a background colour). */
export const cardShadow = () => {
  const x = SHADOW_STEPS[liveLook.shadow];
  return { shadowColor: DARK, shadowOffset: { width: 0, height: x.y }, shadowOpacity: x.opacity, shadowRadius: x.blur, elevation: x.elevation };
};
/** The same shadow as a CSS box-shadow (the website preview). */
export const cssShadowFor = (shadow: ShadowStyle): string => {
  const x = SHADOW_STEPS[shadow];
  return x.opacity === 0 ? 'none' : `0 ${x.y}px ${x.blur * 2}px rgba(16, 38, 46, ${x.opacity})`;
};

const within = (v: unknown, [lo, hi]: readonly [number, number]): v is number => typeof v === 'number' && Number.isInteger(v) && v >= lo && v <= hi;
const oneOf = <T extends string>(list: readonly T[], v: unknown): T | null => list.find((x) => x === v) ?? null;
/** A checked Look, or null when anything is missing or out of range, so a broken value can never reach the screens. */
export const parseLook = (raw: unknown): Look | null => {
  if (typeof raw !== 'object' || raw === null) return null;
  const v = raw as Record<string, unknown>;
  const colour = (x: unknown): string | null | undefined => (x === null ? null : typeof x === 'string' ? normalizeHex(x) ?? undefined : undefined);
  const path = (x: unknown): string | null | undefined => (x === null || typeof x === 'string' ? x : undefined);
  const headerColor = colour(v['headerColor']);
  const offerColor = colour(v['offerColor']);
  const lineIconColor = colour(v['lineIconColor']);
  const noPhotoPath = path(v['noPhotoPath']);
  const bellPath = path(v['bellPath']);
  const { cornerControl, cornerCard, buttonHeight, serviceIconSize, cardLines, showScan, showRewards, showAccount, showFloating } = v;
  const shadow = oneOf(SHADOWS, v['shadow']);
  const space = oneOf(SPACES, v['space']);
  const serviceIcons = oneOf(SERVICE_ICON_STYLES, v['serviceIcons']);
  const tabIcons = oneOf(TAB_ICON_STYLES, v['tabIcons']);
  if (headerColor === undefined || !offerColor || lineIconColor === undefined || noPhotoPath === undefined || bellPath === undefined || !shadow || !space || !serviceIcons || !tabIcons) return null;
  if (!within(cornerControl, LOOK_LIMITS.cornerControl) || !within(cornerCard, LOOK_LIMITS.cornerCard) || !within(buttonHeight, LOOK_LIMITS.buttonHeight) || !within(serviceIconSize, LOOK_LIMITS.serviceIconSize)) return null;
  if (typeof cardLines !== 'boolean' || typeof showScan !== 'boolean' || typeof showRewards !== 'boolean' || typeof showAccount !== 'boolean' || typeof showFloating !== 'boolean') return null;
  return { headerColor, offerColor, lineIconColor, cornerControl, cornerCard, shadow, cardLines, buttonHeight, space, showScan, showRewards, showAccount, showFloating, serviceIcons, tabIcons, serviceIconSize, noPhotoPath, bellPath };
};

/** Puts a checked look in place (call before the first screen draws). Returns false and changes nothing when it is invalid. */
export const applyLook = (raw: unknown): boolean => {
  const look = parseLook(raw);
  if (!look) return false;
  liveLook = look;
  Object.assign(live, lookColors(live, look));
  Object.assign(liveSpacing, spacingFor(look.space));
  Object.assign(liveRadius, radiusFor(look));
  liveButton.height = look.buttonHeight;
  return true;
};
/** The look currently in use. */
export const currentLook = (): Readonly<Look> => liveLook;

// ===== Text: size, weight and font family. An admin sets all three (website: Appearance, Text); the apps put them in place with applyTypography()
// before the first screen draws (ThemeProvider in packages/ui), exactly like the colours. The website itself always uses the defaults. =====

/** The fonts an admin may choose. "system" is the phone's own font. Each other one is bundled in the apps (packages/ui/src/fontFiles.ts). Same list as app_typography in migration 0038. */
export const FONT_FAMILIES = ['system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter', 'outfit'] as const;
export type FontFamilyKey = (typeof FONT_FAMILIES)[number];
/** Names shown on the website. Prompt, Sarabun and Noto Sans Thai draw Thai and English; Inter and Outfit draw English only (Thai falls back to the phone's font). */
export const FONT_FAMILY_LABEL: Readonly<Record<FontFamilyKey, string>> = {
  system: 'Phone font (default)', prompt: 'Prompt (Thai and English)', sarabun: 'Sarabun (Thai and English)', noto_sans_thai: 'Noto Sans Thai (Thai and English)', inter: 'Inter (English only)', outfit: 'Outfit (English only)',
};
export const FONT_WEIGHT_STYLES = ['light', 'standard', 'bold'] as const;
export type FontWeightStyle = (typeof FONT_WEIGHT_STYLES)[number];
export const TEXT_SCALE_MIN = 85;
export const TEXT_SCALE_MAX = 130;
export type FontWeightValue = '400' | '500' | '600' | '700';
export type Typography = { textScalePct: number; weight: FontWeightStyle; family: FontFamilyKey };
export const defaultTypography: Readonly<Typography> = Object.freeze({ textScalePct: 100, weight: 'standard', family: 'system' });

/** The five text sizes, measured from the Grab screenshots (26 page title, 20 section title, 17 list title and row, 15 body, 12 caption). See docs/GRAB_STYLE_AUDIT.md. */
const BASE_FONT_SIZES = { caption: 12, body: 15, large: 17, title: 20, headline: 26 } as const;
/** Line height in px for each size at 100 percent (12/16, 15/20, 17/22, 20/26, 26/32). */
const BASE_LINE_HEIGHTS: Readonly<Record<keyof typeof BASE_FONT_SIZES, number>> = { caption: 16, body: 20, large: 22, title: 26, headline: 32 };
type WeightName = 'regular' | 'medium' | 'semibold' | 'bold';
/** What each weight name means in each style. "standard" is the original look. */
const WEIGHT_STEPS: Readonly<Record<FontWeightStyle, Readonly<Record<WeightName, FontWeightValue>>>> = {
  light: { regular: '400', medium: '400', semibold: '500', bold: '600' },
  standard: { regular: '400', medium: '500', semibold: '600', bold: '700' },
  bold: { regular: '500', medium: '600', semibold: '700', bold: '700' },
};

const liveSizes: { -readonly [K in keyof typeof BASE_FONT_SIZES]: number } = { ...BASE_FONT_SIZES };
const liveWeights: Record<WeightName, FontWeightValue> = { ...WEIGHT_STEPS.standard };
let liveTypography: Typography = { ...defaultTypography };

/** Read-only for screens. Only applyTypography() changes them. */
export const fontSizes: Readonly<typeof liveSizes> = liveSizes;
export const fontWeights: Readonly<typeof liveWeights> = liveWeights;

/** A checked Typography, or null when anything is missing or out of range. */
export const parseTypography = (raw: unknown): Typography | null => {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  const scale = r['textScalePct'];
  const weight = FONT_WEIGHT_STYLES.find((w) => w === r['weight']);
  const family = FONT_FAMILIES.find((f) => f === r['family']);
  if (typeof scale !== 'number' || !Number.isInteger(scale) || scale < TEXT_SCALE_MIN || scale > TEXT_SCALE_MAX || !weight || !family) return null;
  return { textScalePct: scale, weight, family };
};

/** Puts checked text settings in place (call before the first screen draws). Returns false and changes nothing when they are invalid. */
export const applyTypography = (raw: unknown): boolean => {
  const t = parseTypography(raw);
  if (!t) return false;
  for (const k of Object.keys(BASE_FONT_SIZES) as (keyof typeof BASE_FONT_SIZES)[]) liveSizes[k] = Math.round((BASE_FONT_SIZES[k] * t.textScalePct) / 100);
  Object.assign(liveWeights, WEIGHT_STEPS[t.weight]);
  liveTypography = t;
  return true;
};

/** The text settings currently in use. */
export const currentTypography = (): Typography => ({ ...liveTypography });

/** A length that grows with the text size, for boxes that hold text (a badge, a label column). At 100 percent it is unchanged. */
export const scaledToText = (px: number): number => Math.round((px * liveTypography.textScalePct) / 100);

/** The most the text may be enlarged in total, ours and the phone's own text-size setting together (so 130 percent plus a large phone setting cannot break screens). */
export const TOTAL_TEXT_CAP = 1.6;
/** The largest multiplier to allow for the phone's own text-size setting: 1.6 in total, never less than 1 (the phone's setting is never made smaller than normal). */
export const phoneTextMultiplierCap = (): number => Math.max(1, Math.round((TOTAL_TEXT_CAP * 10000) / liveTypography.textScalePct) / 100);

/** Font sizes for a given scale, without changing the ones in use (the website preview). */
export const scaledFontSizes = (scalePct: number): Record<keyof typeof BASE_FONT_SIZES, number> => ({
  caption: Math.round((BASE_FONT_SIZES.caption * scalePct) / 100), body: Math.round((BASE_FONT_SIZES.body * scalePct) / 100),
  large: Math.round((BASE_FONT_SIZES.large * scalePct) / 100), title: Math.round((BASE_FONT_SIZES.title * scalePct) / 100),
  headline: Math.round((BASE_FONT_SIZES.headline * scalePct) / 100),
});

const FONT_FILE_PREFIX: Readonly<Record<Exclude<FontFamilyKey, 'system'>, string>> = { prompt: 'Prompt', sarabun: 'Sarabun', noto_sans_thai: 'NotoSansThai', inter: 'Inter', outfit: 'Outfit' };
const FONT_FILE_SUFFIX: Readonly<Record<FontWeightValue, string>> = { '400': '400Regular', '500': '500Medium', '600': '600SemiBold', '700': '700Bold' };
/** The name a bundled font file is registered under for one weight (for example "Prompt_600SemiBold"), or null for the phone's own font. */
export const fontFaceName = (family: FontFamilyKey, weight: FontWeightValue): string | null =>
  family === 'system' ? null : `${FONT_FILE_PREFIX[family]}_${FONT_FILE_SUFFIX[weight]}`;
export const minHitArea = 44;
const liveButton = { height: defaultLook.buttonHeight };
export const sizes = {
  avatar: 96, pin: 44, toggleTrackWidth: 48, toggleTrackHeight: 28, toggleKnob: 22, sliderThumb: 24, sliderTrack: 4, labelColumn: 64, photo: 200, borderThin: 1, borderThick: 2,
  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, /** Height of a big button; an admin sets it (Appearance, Boxes). */ get button(): number { return liveButton.height; }, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200, orderCard: 280, queueNumber: 44,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
  pageForm: 420, pageNarrow: 560, pageWide: 760, pageDialog: 820,
} as const;

export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;

// Website admin themes (Phase 29): page, cards, corners, shadow and font of the website. The accent stays the palette above.
export * from './webThemes';
export type Tokens = typeof tokens;

// ===== Text roles. Every piece of text in the apps and on the website is one of these. A screen never picks a size, weight or colour by itself:
// it spreads a role (`style={{ ...textStyles.h2 }}`) or uses the matching component (packages/ui: H1, H2, H3, Body, Label, Caption). =====

export const TEXT_ROLES = ['h1', 'h2', 'h3', 'row', 'body', 'bodyMuted', 'label', 'caption', 'error', 'success', 'warning'] as const;
export type TextRole = (typeof TEXT_ROLES)[number];
export type TextStyle = { fontSize: number; fontWeight: FontWeightValue; color: string; fontFamily?: string };
type RoleSpec = { size: keyof typeof BASE_FONT_SIZES; weight: WeightName; color: 'text' | 'textMuted' | 'danger' | 'success' | 'warning' };

/** What each role is for. Sizes and weights come from the four size tokens and four weight names above, so the admin's text settings reach every role. */
export const TEXT_ROLE_SPEC: Readonly<Record<TextRole, RoleSpec>> = {
  h1: { size: 'headline', weight: 'bold', color: 'text' }, // screen title
  h2: { size: 'title', weight: 'bold', color: 'text' }, // section title
  h3: { size: 'large', weight: 'semibold', color: 'text' }, // card, list item, field or button title
  row: { size: 'large', weight: 'regular', color: 'text' }, // menu row and typed value
  body: { size: 'body', weight: 'regular', color: 'text' },
  bodyMuted: { size: 'body', weight: 'regular', color: 'textMuted' }, // helper and secondary text
  label: { size: 'caption', weight: 'semibold', color: 'text' }, // field labels, small headings, badges
  caption: { size: 'caption', weight: 'regular', color: 'textMuted' }, // hints, timestamps
  error: { size: 'body', weight: 'regular', color: 'danger' },
  success: { size: 'body', weight: 'regular', color: 'success' },
  warning: { size: 'body', weight: 'regular', color: 'warning' },
};

/** The style of one role for given text settings (used for the website preview). Colours are the ones in use. */
export const textStyleFor = (role: TextRole, t: Typography): TextStyle => {
  const spec = TEXT_ROLE_SPEC[role];
  const weight = WEIGHT_STEPS[t.weight][spec.weight];
  const face = fontFaceName(t.family, weight);
  const out: TextStyle = { fontSize: scaledFontSizes(t.textScalePct)[spec.size], fontWeight: weight, color: colors[spec.color] };
  // A bundled font file already carries its weight; asking for bold on top would draw it twice on Android.
  return face ? { ...out, fontWeight: '400', fontFamily: face } : out;
};

/** The style of one role right now (colours, size, weight and font family as the admin set them). */
export const textStyle = (role: TextRole): TextStyle => textStyleFor(role, liveTypography);

/** Only the font part of a role (size, weight, family), for places that take their colour from elsewhere, such as tab labels. */
export const fontOnly = (role: TextRole): Omit<TextStyle, 'color'> => {
  const { color: _color, ...font } = textStyle(role);
  return font;
};

/** The title style for navigation headers: bold in the chosen font, size and colour left to the navigator. */
export const navTitleStyle = (): { fontWeight: FontWeightValue; fontFamily?: string } => {
  const { fontWeight, fontFamily } = textStyle('h2');
  return fontFamily ? { fontWeight, fontFamily } : { fontWeight };
};

/** A role plus its line height, for phone screens only. The website must not use it: in a web page a number line height means a multiple of the text size. */
export type NativeTextStyle = TextStyle & { lineHeight: number };
export const nativeTextStyleFor = (role: TextRole, t: Typography): NativeTextStyle => ({
  ...textStyleFor(role, t), lineHeight: Math.round((BASE_LINE_HEIGHTS[TEXT_ROLE_SPEC[role].size] * t.textScalePct) / 100),
});
export const nativeTextStyle = (role: TextRole): NativeTextStyle => nativeTextStyleFor(role, liveTypography);

/** `{ ...textStyles.h2 }` inside a render gives the current style. Each read builds a fresh object, so changes to colours or text settings show on the next draw. */
export const textStyles: Readonly<Record<TextRole, TextStyle>> = Object.defineProperties({} as Record<TextRole, TextStyle>,
  Object.fromEntries(TEXT_ROLES.map((r) => [r, { enumerable: true, get: () => textStyle(r) }])));

/** The phone-screen version of textStyles: the same roles with a line height. `{ ...nativeText.h2 }` in apps/customer, apps/vendor and packages/ui. */
export const nativeText: Readonly<Record<TextRole, NativeTextStyle>> = Object.defineProperties({} as Record<TextRole, NativeTextStyle>,
  Object.fromEntries(TEXT_ROLES.map((r) => [r, { enumerable: true, get: () => nativeTextStyle(r) }])));
