# Website admin standard (Master and franchise website, apps/web)

Last updated: 2026-12-12 (Phase 29A). The phone apps follow MASTER_PLAN section 16 (Grab); this file is only for the website.

## Themes
- Each staff member picks a theme on **Look and feel > Theme** and saves it to their own account (table `staff_ui_prefs`,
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
- Page: Look and feel > Theme (`apps/web/src/app/settings/theme/page.tsx`, access area `staff`). Clicking a theme previews it on that
  page only (`applyWebTheme(key, false)`); Save theme calls `set_web_theme`; Back to default calls `reset_web_theme`.
- Database (migration 0040): `get_web_theme()` returns the saved name or null; only Master and franchise staff can save.
- `useSyncWebTheme` (`lib/useWebTheme.ts`, called by Shell) asks once per signed-in person per tab and puts their saved theme in place,
  or the default when they never chose one. If the database cannot be asked, the browser copy stays.
- Adding a theme: add it to `WEB_THEMES` and `WEB_THEME_SPEC` (packages/tokens) and to the check and function in a new migration
  (same list as 0040). The tests in packages/tokens, apps/web and packages/db-tests fail until all three agree.

## Sash reference and colour settings (Phase 29F)
Measured on the Sash demo (react.spruko.com/sash-js, 2026-12-12, 1440 px wide). Sash is a paid template: we copy the measurements, not its code or icons.
| Part | Value |
|---|---|
| Page | #F0F0F5, text #282F53, 14 px IBM Plex Sans, line height 21 px |
| Side menu | 270 px wide, white, shadow `0 8px 24px rgba(168,180,208,.1)`; head 75 px with a 1 px #E9EDF4 line; group names 11 px, uppercase, 0.5 px spacing, #74829C; links 50 px tall, 15 px, padding 10/20, no tint, brand colour when open or hovered |
| Top bar | 75 px, white, 1 px #E9EDF4 line under it, fixed |
| Page header | title 20 px weight 500; breadcrumb 13 px at the right (soft text, "/" in 40% grey, last item brand colour); 24 px above and below |
| Card | white, no line, shadow `0 4px 25px rgba(168,180,208,.1)`, 7 px corners, card header 57 px with a 1 px #E9EDF4 line, title 16 px weight 500, body padding 25 px |
| Table | head cells 14 px weight 500 uppercase with a 1 px #E9EDF4 line; cells padding 16 px |
| Inputs | 40 px tall, 1 px #E9EDF4 line, 7 px corners, 14 px text #4D5875 |
| Status colours | success #09AD95, danger #E82646, warning #F7B731, info #05C3FB; soft badge backgrounds are the colour at 10% |
| Phone (under 992 px) | menu hidden off the left edge and slides in over the page; top bar 72 px with the menu button; page header stacks (title, then breadcrumb) |

Where the code keeps them: `WEB_THEME_SPEC.sash` in `packages/tokens/src/webThemes.ts` (colours and frame sizes), the CSS variables `--lx-*`
(`WEB_THEME_VARS`), the frame markup and its CSS in `apps/web/src/components/Shell.tsx` (Grab and Sash share it and differ only in the values).

Colour settings: all twelve colours of a theme (`WEB_COLOUR_KEYS`: page, cards, lines, text, soft text, side menu, menu links, top bar, success, danger,
warning, info) can be changed on Look and feel > Theme. Changes are saved per person and per theme (`staff_ui_prefs.web_colours`, migration 0041, functions
`get_web_look` and `set_web_look`) and shown at once as a preview. A colour that is not changed keeps the theme's own value, and "Reset" puts it back.
The brand colour is not one of them: it is set in Appearance. Hard-to-read text colours get a hint, not a block.
Components read colours only through `themeVar` (`apps/web/src/lib/webTheme.ts`). Pages that still read `colors.*` directly keep the palette colour until the page pass (29F-4).

## Page rules (all themes)
- One page = title (H1), then tabs if the page has more than one box (`Tabs`, one box per tab), then cards.
- Switches are always the Toggle-Slide `Switch`, never a check mark.
- Built in 29F: top bar, page header with breadcrumb, phone menu. Not built yet: stat cards, card header row, confirm dialog
  instead of `window.confirm`, toasts.
