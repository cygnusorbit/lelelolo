"""Docs for Grab parity C2 and C3: Names rows (approved 2026-12-16), MASTER_PLAN section 19, STATUS, TEST_CHECKLIST items 40-49, changelog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("190_search-map-docs")
M = "docs/MASTER_PLAN.md"
rows = (
    "| **Search** | Customer app: the page the Home search field opens (back arrow, search field, Services, Popular searches). Typing and pressing search opens Look Around on the vendors whose name or service matches | Interface rule (Layout follows Grab, IMG_5761); proposed and approved 2026-12-16 |\n"
    "| **Services**, **Popular searches** | The two section titles on the Search page | Same approval |\n"
    "| **Show on map**, **All vendors**, **Ordered before** | Look Around: the sheet that picks which vendors the map and list show (All vendors, Favourites, Ordered before); Favourites is the existing name | Interface rule (IMG_5764); same approval |\n"
)
p.replace_once(M, "\n\n**Website menu names that already exist and stay as they are**", "\n" + rows.rstrip("\n") + "\n\n**Website menu names that already exist and stay as they are**", done_if="| **Show on map**, **All vendors**")
p.replace_once(M, "- Not built yet: the offer tag on Vendor cards",
"""- Search (Grab parity C2, IMG_5761): the Home search field opens a Search page: back arrow, a grey search field, Services as a sideways row, Popular searches as chips. Typing and pressing search opens Look Around on the vendors whose name or service contains the text (shown as a chip that clears it). Popular searches are the services with the most vendors near the person; searches are not recorded.
- Show on map (Grab parity C3, IMG_5764): Look Around has a third button that opens a sheet with three cards: All vendors, Favourites, Ordered before. The map and the list then show only those vendors (a guest is sent to Sign in for the last two).
- Not built yet: the offer tag on Vendor cards""", done_if="- Search (Grab parity C2")

S = "docs/STATUS.md"
p.replace_once(S, "## Grab parity C1 (2026-12-16): Look Around filters as a bottom sheet (patches 187-188)",
"""## Grab parity C2 and C3 (2026-12-16): Search page and Show on map sheet (patches 189-190)
- Done, approved by the user with the names: `apps/customer/app/search.tsx` (Search); text search in packages/discovery (`query`, `categoriesMatching`, `matchesQuery`, 9 new tests in `query.test.ts`); `vendorIds` filter; `useLookAround` options (query, categories, vendorIds); `useMapScope` (Favourites and Ordered before); `ShowOnMapSheet`; a shared `BottomSheet` in packages/ui now used by the filters sheet and the Show on map sheet; `ServiceTile` takes a width; keys `search.*` and `m.*`; Look Around reads the route parameter q.
- Popular searches are the services with the most vendors near the person. The demand log cannot be used: it is readable only by the Master (most_wanted) and records unmet demand. Searches are not recorded (privacy); a later phase could log search words with the same no-person rule if wanted.
- Text search looks at the vendor's name as stored and at service names; it does not look at the AI Translate version or at descriptions or item titles.
- Not verified: everything on a real phone (keyboard and autofocus on Search, the sheet, back from Look Around to Search, 130 percent text, Thai); Favourites and Ordered before with real data (they follow the lists the Favourites and Orders screens read); the Expo export.
- Not done: Grab's Search shows results inside the same page and recent searches; here a search opens Look Around.

## Grab parity C1 (2026-12-16): Look Around filters as a bottom sheet (patches 187-188)""", done_if="## Grab parity C2 and C3 (2026-12-16)")
p.replace_once(S, "- NOT built, waiting for the user's answers: the search page (back arrow, search field, popular services, popular searches) needs names, a text search (Look Around has none) and a source for popular searches; the Show on map sheet (Grab: All posts, Saved posts, Visited) would map to All vendors, Favourites, Ordered before and needs the names and a Favourites filter on the map.\n",
               "- The search page and the Show on map sheet were waiting for the user's answers; they were approved and built next (C2 and C3 above).\n", done_if="were waiting for the user's answers")

T = ROOT / "docs/TEST_CHECKLIST.md"
cur = p._current(T)
add = """40. [ ] Customer app, Home: tapping the search field opens the Search page with the keyboard up, a back arrow, a grey field, the title Services with a sideways row of service pictures and, below, Popular searches chips (hidden when no vendor is near you).
41. [ ] Search: typing part of a vendor's name or of a service name (also Thai) and pressing search opens Look Around with only those vendors, and a chip with the text above the map; tapping the chip clears the search. A word nobody has shows an empty map and list.
42. [ ] Search: tapping a service or a popular search opens Look Around on that service. The back arrow returns to Home.
43. [ ] Look Around: a third button (All vendors) opens a sheet called Show on map with three cards: All vendors, Favourites, Ordered before; the picked one has a thick border. Picking another changes the vendors on the map and the list and the button's word.
44. [ ] Show on map: Favourites shows only the shops you follow; Ordered before shows only shops you ordered from; with none, the map is empty. A guest tapping either is sent to Sign in.
45. [ ] The Filters sheet and the Show on map sheet look the same style (rounded top, dark area above, bold title); tapping the dark area closes either.
"""
if "40. [ ] Customer app, Home: tapping the search field" not in cur:
    p._set(T, cur.rstrip("\n") + "\n" + add)

R = ROOT / "readme.txt"
cur = p._current(R)
marker = "  == Unreleased (goes into the next major push) ==\n"
line = "  2026-12-16  Grab parity C2 and C3, search like Grab: the Home search field now opens a Search page (back arrow, search field, Services row, Popular searches); typing a vendor or service name opens Look Around on the matches. Look Around gets a Show on map sheet with All vendors, Favourites and Ordered before, in the same sheet style as the filters.\n"
if "Grab parity C2 and C3, search like Grab" not in cur:
    if cur.count(marker) != 1:
        p.abort("readme.txt: Unreleased heading not found exactly once")
    p._set(R, cur.replace(marker, marker + line, 1))
p.apply()
