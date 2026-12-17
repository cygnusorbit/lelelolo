"""Docs for Grab parity C1: MASTER_PLAN section 19, STATUS, TEST_CHECKLIST items 37-39, changelog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("188_filters-sheet-docs")
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "- Not built yet: the offer tag on Vendor cards",
"""- Look Around filters (Grab parity C1, IMG_5762 and IMG_5763): they open as a bottom sheet over the map with the groups in a list on the left (Categories, Radius, Show, Type, Price, Rating, Sort by) and the choices of the picked group on the right; Reset filters and Show results stay at the bottom. Same filters and same words as before. Choices stay slide toggles, chips and the radius slider (project rule 4), not Grab's round radio buttons.
- Not built yet: the offer tag on Vendor cards""", done_if="- Look Around filters (Grab parity C1")

S = "docs/STATUS.md"
p.replace_once(S, "## Grab parity B (2026-12-16): Home feed, Notification prompt, floating button (patches 184-185, migration 0053)",
"""## Grab parity C1 (2026-12-16): Look Around filters as a bottom sheet (patches 187-188)
- Done: `FilterPanel` (apps/customer) is now a sheet with a group list on the left; `look-around.tsx` opens its Modal transparent. No filter, word or data changed.
- Differences from Grab (rule 23): round radio buttons are not used (project rule 4, slide toggles); the sheet title is the existing word Filters, not "All filters"; Grab's groups Location, Services, Occasions do not exist here, ours are the seven existing filter groups.
- NOT built, waiting for the user's answers: the search page (back arrow, search field, popular services, popular searches) needs names, a text search (Look Around has none) and a source for popular searches; the Show on map sheet (Grab: All posts, Saved posts, Visited) would map to All vendors, Favourites, Ordered before and needs the names and a Favourites filter on the map.
- Not verified: the sheet on a real phone (height, safe area, scrim, tab list scroll, 130 percent text, Thai names in the 32 percent column).

## Grab parity B (2026-12-16): Home feed, Notification prompt, floating button (patches 184-185, migration 0053)""", done_if="## Grab parity C1 (2026-12-16)")

T = ROOT / "docs/TEST_CHECKLIST.md"
cur = p._current(T)
add = """37. [ ] Customer app, Look Around, Filters: a sheet slides up over the map (about 85 percent high) with the title Filters, a list of groups on the left and the choices of the picked group on the right. Tapping the dark area or Show results closes it.
38. [ ] Filters: the picked group has a soft brand background and a bar on its right edge; every group (Categories, Radius, Show, Type, Price, Rating, Sort by) shows its controls, and a change still changes the vendors on the map or grid. Reset filters clears them.
39. [ ] Text size 130 percent and the app in Thai: the group names wrap inside the left list and nothing is cut off; the buttons at the bottom stay above the home bar.
"""
if "37. [ ] Customer app, Look Around, Filters" not in cur:
    p._set(T, cur.rstrip("\n") + "\n" + add)

R = ROOT / "readme.txt"
cur = p._current(R)
marker = "  == Unreleased (goes into the next major push) ==\n"
line = "  2026-12-16  Grab parity C1, Look Around filters like Grab: they open as a sheet that slides up over the map, with the filter groups in a list on the left and the choices on the right. Same filters and words; the search page and the Show on map sheet need your answers first.\n"
if "Grab parity C1, Look Around filters like Grab" not in cur:
    if cur.count(marker) != 1:
        p.abort("readme.txt: Unreleased heading not found exactly once")
    p._set(R, cur.replace(marker, marker + line, 1))
p.apply()
