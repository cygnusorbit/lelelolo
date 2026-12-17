import {
  DEFAULT_WEB_THEME, WEB_THEMES, currentPalette, parseWebColours, parseWebTheme, radius, webThemeVars,
  type WebColourMap, type WebColourOverrides, type WebThemeKey, type WebThemeVar,
} from '@lelelolo/tokens';

/** Browser copy of the person's theme so the page opens in it before the account answers (the saved choice lives in staff_ui_prefs, Phase 29C). */
export const WEB_THEME_STORAGE_KEY = 'lelelolo.web.theme';
/** Browser copy of the person's colour changes (a map theme -> colour -> #RRGGBB) and of the ready-made variables of the stored theme, which the head script reads. */
export const WEB_COLOURS_STORAGE_KEY = 'lelelolo.web.colours';
export const WEB_VARS_STORAGE_KEY = 'lelelolo.web.vars';

/** What components put in their styles. Every name is one of WEB_THEME_VARS (packages/tokens), so a theme can never miss one. */
const v = (name: WebThemeVar) => `var(${name})`;
export const themeVar = {
  page: v('--lx-page'), card: v('--lx-card'), cardBorder: v('--lx-card-border'), cardShadow: v('--lx-card-shadow'),
  cardRadius: v('--lx-card-radius'), controlRadius: v('--lx-control-radius'), font: v('--lx-font'),
  line: v('--lx-line'), text: v('--lx-text'), muted: v('--lx-muted'), menu: v('--lx-menu'), menuText: v('--lx-menu-text'), topBar: v('--lx-topbar'),
  success: v('--lx-success'), danger: v('--lx-danger'), warning: v('--lx-warning'), info: v('--lx-info'),
  menuWidth: v('--lx-menu-width'), topBarDisplay: v('--lx-topbar-display'), topBarHeight: v('--lx-topbar-height'), menuItemHeight: v('--lx-menu-item-height'),
  menuItemRadius: v('--lx-menu-item-radius'), menuActiveBg: v('--lx-menu-active-bg'), menuHeadLine: v('--lx-menu-head-line'), contentPad: v('--lx-content-pad'), titleSize: v('--lx-title-size'), titleWeight: v('--lx-title-weight'),
  cardPad: v('--lx-card-pad'), cardHeadPad: v('--lx-card-head-pad'), cardHeadLine: v('--lx-card-head-line'), cardTitleSize: v('--lx-card-title-size'),
  cardTitleWeight: v('--lx-card-title-weight'), thTransform: v('--lx-th-transform'), thColour: v('--lx-th-colour'), cellPad: v('--lx-cell-pad'),
} as const;

/** Variables of every theme with the website's palette (the website always uses the default palette; see Appearance) and the person's colour changes. */
export const allThemeVars = (colours: WebColourMap = {}): Record<WebThemeKey, Record<WebThemeVar, string>> =>
  Object.fromEntries(WEB_THEMES.map((k) => [k, webThemeVars(k, currentPalette(), radius, colours[k])])) as Record<WebThemeKey, Record<WebThemeVar, string>>;

/** The colour changes remembered in this browser (nothing: no changes). */
export const storedWebColours = (): WebColourMap => {
  try { return parseWebColours(JSON.parse(window.localStorage.getItem(WEB_COLOURS_STORAGE_KEY) ?? 'null')); } catch { return {}; }
};

/** The theme remembered in this browser, or the default. */
export const storedWebTheme = (): WebThemeKey => {
  try { return parseWebTheme(window.localStorage.getItem(WEB_THEME_STORAGE_KEY)) ?? DEFAULT_WEB_THEME; } catch { return DEFAULT_WEB_THEME; }
};

/**
 * Puts a theme in place now (no reload). remember: also keep it in this browser (false for a preview that is not saved yet).
 * colours: the person's changes for this theme; left out = the ones remembered in this browser.
 */
export const applyWebTheme = (key: WebThemeKey, remember = true, colours?: WebColourOverrides): void => {
  const root = document.documentElement;
  const map: WebColourMap = colours === undefined ? storedWebColours() : { [key]: colours };
  const vars = allThemeVars(map)[key];
  for (const [name, value] of Object.entries(vars)) root.style.setProperty(name, value);
  root.dataset.webTheme = key;
  if (!remember) return;
  try {
    window.localStorage.setItem(WEB_THEME_STORAGE_KEY, key);
    if (colours !== undefined) {
      const kept = { ...storedWebColours(), [key]: colours };
      window.localStorage.setItem(WEB_COLOURS_STORAGE_KEY, JSON.stringify(kept));
    }
    window.localStorage.setItem(WEB_VARS_STORAGE_KEY, JSON.stringify({ theme: key, vars }));
  } catch { /* storage blocked: the theme still applies for this visit */ }
};

/** Forget the person's colour changes in this browser (after "Back to default" or a different person signs in). */
export const forgetStoredWebColours = (): void => {
  try { window.localStorage.removeItem(WEB_COLOURS_STORAGE_KEY); window.localStorage.removeItem(WEB_VARS_STORAGE_KEY); } catch { /* nothing to forget */ }
};

/** Runs in <head> before the page draws. Plain ES5 on purpose (old Safari, Edge). An unknown or missing value keeps the default on <html>.
 *  The ready-made variables are used only when they belong to the stored theme. */
export const themeBootScript = (): string =>
  `(function(){try{var t=${JSON.stringify(allThemeVars())};var s=window.localStorage;var k=s.getItem(${JSON.stringify(WEB_THEME_STORAGE_KEY)});` +
  `if(!k||!Object.prototype.hasOwnProperty.call(t,k))return;var r=document.documentElement;var n;for(n in t[k]){r.style.setProperty(n,t[k][n]);}` +
  `try{var w=JSON.parse(s.getItem(${JSON.stringify(WEB_VARS_STORAGE_KEY)}));if(w&&w.theme===k&&w.vars){for(n in t[k]){if(typeof w.vars[n]==='string'){r.style.setProperty(n,w.vars[n]);}}}}catch(e){}` +
  `r.setAttribute('data-web-theme',k);}catch(e){}})();`;
