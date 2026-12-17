"""Phase 29B docs: record 29B as done, and move the theme migration to 0040 (0039 is the AI Translate cache from Phase 28B)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("137_web-theme-29b-docs")
p.superseded_if('packages/tokens/src/webThemes.ts', 'WEB_COLOUR_KEYS', "146")
p.replace_once("packages/tokens/src/webThemes.ts",
    "it is saved per person (table staff_ui_prefs, migration 0039, Phase 29",
    "it is saved per person (table staff_ui_prefs, migration 0040, Phase 29")
p.replace_once("packages/tokens/src/webThemes.ts",
    "/** Same list as the check on staff_ui_prefs.web_theme (migration 0039): change both together. */",
    "/** Same list as the check on staff_ui_prefs.web_theme (migration 0040): change both together. */")
p.replace_once("docs/WEB_ADMIN_STANDARD.md",
    "  migration 0039). A copy is kept in the browser",
    "  migration 0040). A copy is kept in the browser")
p.replace_once("docs/WEB_ADMIN_STANDARD.md",
    "## How code uses a theme (Phase 29B)",
    "## How code uses a theme (Phase 29B, done)")
p.replace_once("docs/WEB_ADMIN_STANDARD.md",
    "- Every theme must keep text and soft text at 4.5:1 on its page and cards (test in `webThemes.test.ts`).",
    "- Every theme must keep text and soft text at 4.5:1 on its page and cards (test in `webThemes.test.ts`).\n"
    "- `apps/web/src/lib/webTheme.ts`: `themeVar` (what components use), `applyWebTheme()` (switch now, no reload), `storedWebTheme()`,\n"
    "  `themeBootScript()` (in `<head>` of `app/layout.tsx`, sets the saved theme before the first paint). IBM Plex Sans is self-hosted\n"
    "  by `next/font` (CSS variable `--lx-font-plex`).\n"
    "- To try a theme before the Theme page exists: in the browser console `localStorage.setItem('lelelolo.web.theme','sash')`, then reload.\n"
    "- Not themed on purpose: the phone previews on Appearance (they show the app) and the public shop page banner.")
p.replace_once("docs/STATUS.md",
    "- Next: 29B website reads CSS variables (ui.tsx, Shell.tsx, layout.tsx; IBM Plex Sans via next/font), 29C migration 0039 `staff_ui_prefs` + `set_web_theme`, 29D My settings > Theme page, 29E check every page in both themes.",
    "- 29B done: the website reads its look from CSS variables (`apps/web/src/lib/webTheme.ts`; ui.tsx, Shell.tsx, layout.tsx and four other components). "
    "The saved theme is set in `<head>` before the first paint (browser key `lelelolo.web.theme`); IBM Plex Sans via next/font. "
    "Checked in the browser: Grab looks as before, Sash shows grey page, white cards with shadow, 6 px corners, Plex font, no console errors. No database change.\n"
    "- Next: 29C migration 0040 `staff_ui_prefs` + `set_web_theme` (0039 is the translate cache), 29D My settings > Theme page, 29E check every page in both themes.",
    done_if="- 29B done:")
p.apply()
