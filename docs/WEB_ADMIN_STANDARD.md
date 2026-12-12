# Website admin standard (Master and franchise website, apps/web)

Last updated: 2026-12-12 (Phase 29A). The phone apps follow MASTER_PLAN section 16 (Grab); this file is only for the website.

## Themes
- Each staff member picks a theme on **My settings > Theme** and saves it to their own account (table `staff_ui_prefs`,
  migration 0039). A copy is kept in the browser (`lelelolo.web.theme`) so the page opens in the right theme with no flash.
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

## How code uses a theme (Phase 29B)
- Website components read CSS variables, never a theme directly: `--lx-page`, `--lx-card`, `--lx-card-border`, `--lx-card-shadow`,
  `--lx-card-radius`, `--lx-control-radius`, `--lx-font` (`WEB_THEME_VARS`). `webThemeVars()` makes the values.
- Shared pieces stay in `apps/web/src/components/ui.tsx` (Card, Button, Field, Select, Switch, Table, Tabs...). A page never sets its
  own colours, corners, shadows or fonts.
- Every theme must keep text and soft text at 4.5:1 on its page and cards (test in `webThemes.test.ts`).

## Page rules (all themes)
- One page = title (H1), then tabs if the page has more than one box (`Tabs`, one box per tab), then cards.
- Switches are always the Toggle-Slide `Switch`, never a check mark.
- Not built yet (later phase, after themes): top bar, page header with breadcrumb, stat cards, card header row, confirm dialog
  instead of `window.confirm`, toasts.
