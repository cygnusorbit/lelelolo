"""Phase 29C-29E docs: STATUS (what was done and checked, what is left), WEB_ADMIN_STANDARD (saving, Theme page, page check), MASTER_PLAN section 18 (where the setting is)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("143_phase29-docs")
p.superseded_if('docs/STATUS.md', '## Phase 29F', "146")
p.replace_once("docs/STATUS.md",
"""- Next: 29C migration 0040 `staff_ui_prefs` + `set_web_theme` (0039 is the translate cache), 29D My settings > Theme page, 29E check every page in both themes.""",
"""- 29C done: migration 0040 (on TEST): `staff_ui_prefs` (one row per person, owner reads only, no direct writes; anon has no access), `get_web_theme()` (null = never chose), `set_web_theme(theme)` (Master and franchise staff only), `reset_web_theme()`. 7 database tests (`packages/db-tests/src/webTheme.test.ts`); the harness now also loads 0039 and 0040.
- 29D done: My settings > Theme (`/settings/theme`, new menu group "My settings", new access area `staff` = Master and franchise staff). Theme cards with a small preview (radio group, arrow keys, thick brand-colour edge, no check mark); clicking previews on the page only, Save theme keeps it, Back to default forgets it; leaving without saving puts the saved theme back. `useSyncWebTheme` (lib/useWebTheme.ts, run by Shell) brings the saved theme to any browser after sign-in, once per person per tab; a person with no saved theme gets the default (a shared computer does not keep the previous person's theme).
- 29E done: every website page (34) checked in Grab and Sash at 1280 and 390 px wide: right theme in place, no sideways scrolling, no box left in the old look. Fixed: tabs that are not picked now use the theme's card colour. Left as they are on purpose: the phone previews on Appearance (colours and text) show the app.
- Found, not caused by themes, not fixed: the Master opening Franchise > Plan and billing gets two 400 answers from `my_franchise_billing` (console errors); at phone width the side menu sits above the page, so staff scroll past the whole menu to reach the content.""")
p.replace_once("docs/WEB_ADMIN_STANDARD.md",
"""## Page rules (all themes)""",
"""## Saving and the Theme page (Phase 29C, 29D)
- Page: My settings > Theme (`apps/web/src/app/settings/theme/page.tsx`, access area `staff`). Clicking a theme previews it on that
  page only (`applyWebTheme(key, false)`); Save theme calls `set_web_theme`; Back to default calls `reset_web_theme`.
- Database (migration 0040): `get_web_theme()` returns the saved name or null; only Master and franchise staff can save.
- `useSyncWebTheme` (`lib/useWebTheme.ts`, called by Shell) asks once per signed-in person per tab and puts their saved theme in place,
  or the default when they never chose one. If the database cannot be asked, the browser copy stays.
- Adding a theme: add it to `WEB_THEMES` and `WEB_THEME_SPEC` (packages/tokens) and to the check and function in a new migration
  (same list as 0040). The tests in packages/tokens, apps/web and packages/db-tests fail until all three agree.

## Page rules (all themes)""")
p.replace_once("docs/MASTER_PLAN.md",
"""- Full rules: docs/WEB_ADMIN_STANDARD.md.""",
"""- Where: My settings > Theme on the website (every staff member has it). Saved to the person's account, so it follows them to any browser.
- Full rules: docs/WEB_ADMIN_STANDARD.md.""")
p.apply()
