"""Docs for the Home header and shortcuts (Grab parity A): MASTER_PLAN section 19, STATUS, TEST_CHECKLIST items 25-30, changelog.
"Phase 29" is already used by the website themes, so this work is called Grab parity A (and B, C) in the docs; the Names table rows from patch 181 are corrected too."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("183_home-grab-docs")
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "same approval; built in Phase 29A |\n| **Notification prompt**", "same approval; built in Grab parity A |\n| **Notification prompt**", done_if="built in Grab parity A |\n| **Notification")
p.replace_once(M, "Same approval; to be built in Phase 29B |", "Same approval; to be built in Grab parity B |", done_if="to be built in Grab parity B")
p.replace_once(M, "Same approval; built in Phase 29A |\n", "Same approval; built in Grab parity A |\n", done_if="Same approval; built in Grab parity A |\n")

p.replace_once(M, "- Choices (sort, price, day, time) are 36-tall pill chips; menu rows are 52 tall with 16 regular text.\n",
"""- Choices (sort, price, day, time) are 36-tall pill chips; menu rows are 52 tall with 16 regular text.

## 19. Customer app Home follows Grab (Grab parity A, 2026-12-16)
Followed: Interface rule ("Layout and navigation follow Grab ... a home screen made of widgets"); Grab screenshot IMG_5757. Audit: docs/GRAB_AUDIT.md.
- Header: a slim brand-colour bar with four parts in one row: Scan button, the search field, Rewards button (the coins), Account button (the profile picture). No greeting. The white area starts straight under the bar (no overlap, no round corners). The vendor app Home keeps its greeting and rounded sheet.
- Services: two rows of five that swipe sideways, one dot per page. A big picture with no box, the name in 14 regular. Every category, then All. No section title.
- Shortcut cards: the Home widget Request now (website: Home widgets) now shows two cards side by side, Request now and Look Around. The wallet strip stays its own widget.
- A section title that has a link (Nearby, Recent orders, vendor Home) shows Grab's small round arrow button right after the title instead of "See all" text, in both apps.
- Not built yet (Grab parity B): the 2-column Vendor feed with offer tag, the Notification prompt card, the floating Request now button, badges on service pictures (needs a data source), the promo hero layout.
""", done_if="## 19. Customer app Home follows Grab")

S = "docs/STATUS.md"
p.replace_once(S, "## Phase 28B (2026-12-12): AI Translate, plus chips and list rows at Grab sizes",
"""## Grab parity A (2026-12-16): customer Home header and shortcuts (patches 181-183)
- Done: names approved and added (patch 181); Home header row, flat edge, 5x2 swipeable service grid with dots, Shortcut cards, round arrow beside section titles (patch 182). Plan: MASTER_PLAN section 19. Audit: docs/GRAB_AUDIT.md.
- Changed shared code: `HomeHeader` (greeting optional), `HomeSheet` (`flat`), `SectionHeader` (arrow button, also in the vendor app and Team screens), `ServiceTile`, `TileGrid` (pager), new `HeaderButton`, `ShortcutCard`; token `sizes.serviceIcon` 40; key `home.lookAround.line`.
- Differences from the audit recommendation (rule 23): the wallet strip stays a widget (the plan names it) and the Rewards button only opens Rewards; the Request now widget switch now controls both Shortcut cards (no database change, no new website switch).
- Not verified: anything on a real phone (swipe, dots, header on a small screen, large text at 130 percent), Thai labels in the 5-column grid.
- Left over: `apps/customer/src/home/greeting.ts` and the keys `home.greeting.*`, `home.services`, `home.requestNow.body` are no longer used (nothing deleted yet). The "Phase 29" label was already taken by website themes, so these phases are Grab parity A, B, C.
- Next: Grab parity B (feed, Notification prompt, floating button), then C (search page, All filters sheet, Show on map sheet).

## Phase 28B (2026-12-12): AI Translate, plus chips and list rows at Grab sizes""", done_if="## Grab parity A (2026-12-16)")

T = ROOT / "docs/TEST_CHECKLIST.md"
cur = p._current(T)
add = """25. [ ] Customer app, Home: the top bar has four parts in one row: Scan, the search field, a gift button (Rewards), a person button (Account). No greeting. The white area starts straight under the bar.
26. [ ] Home: Scan opens the camera screen, the gift button opens Rewards, the person button opens Account, the search field opens Look Around.
27. [ ] Home: services show as big pictures with no box, 14 regular names, five in a row, two rows. With more than 10 categories you can swipe sideways and one dot per page shows; with 10 or fewer no dots.
28. [ ] Home: two cards side by side, Request now and Look Around; each opens its screen (Request now asks a guest to sign in). The website Home widgets switch Request now turns both off.
29. [ ] Home: Nearby and Recent orders show a small round arrow after the title (no "See all" text); it opens Look Around and Activity. The vendor app Home keeps its greeting, and its "See all" is also the round arrow.
30. [ ] Text size 130 percent and the app in Thai: service names wrap (up to 3 lines) and nothing is cut off; the header buttons stay 40 round.
"""
if "25. [ ] Customer app, Home: the top bar" not in cur:
    p._set(T, cur.rstrip("\n") + "\n" + add)

R = ROOT / "readme.txt"
cur = p._current(R)
marker = "  == Unreleased (goes into the next major push) ==\n"
line = "  2026-12-16  Grab parity A, customer Home like Grab: a slim top bar with Scan, search, Rewards and Account buttons and no greeting, the white area straight under it, services as big pictures five in a row (two rows, swipe for more, dots), two cards side by side for Request now and Look Around, and a small round arrow after section titles instead of See all (also in the vendor app). Feed, notification card and floating button follow in Grab parity B.\n"
if "Grab parity A, customer Home like Grab" not in cur:
    if cur.count(marker) != 1:
        p.abort("readme.txt: Unreleased heading not found exactly once")
    p._set(R, cur.replace(marker, marker + line, 1))
p.apply()
