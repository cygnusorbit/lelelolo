"""Docs for Grab parity E1 (Activity tab): Names rows (approved 2026-12-16), MASTER_PLAN section 19, STATUS, TEST_CHECKLIST 46-51, changelog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("194_activity-e1-docs")
M = "docs/MASTER_PLAN.md"
row = "| **History**, **Recent**, **Rebook** | Customer app Activity tab: the button (and its page, titled Activity History) that lists every order; the section of the latest orders; the link on a finished order that opens the shop's order screen again | Interface rule (Activity tab, Layout follows Grab, IMG_5770 and 5773); proposed 2026-12-16 and approved the same day (\"Go\"); built in Grab parity E1 |\n"
p.replace_once(M, "| **Show on map**, **All vendors**, **Ordered before** |", row + "| **Show on map**, **All vendors**, **Ordered before** |", done_if="| **History**, **Recent**, **Rebook** |")
p.replace_once(M, "- Not built yet: the offer tag on Vendor cards",
"""- Activity (Grab parity E1, IMG_5770 and 5773): the Activity tab has a big title with a History button, a sideways row of cards (Coins with a link to Rewards, My requests), and Recent: the five latest orders (open ones first) with the shop's service picture, name, date, status and price; a finished order has a Rebook link that opens the shop's order screen. History opens Activity History: every order with a Chip per service the person has ordered from. Not built: coins earned on a row (no per-order coin data), a route or item summary instead of the shop name.
- Not built yet: the offer tag on Vendor cards""", done_if="- Activity (Grab parity E1")

S = "docs/STATUS.md"
st = p._current(ROOT / S)
block = """## Grab parity E1 (2026-12-16): Activity tab (patches 193-194)
- Done: `ActivityRow` and `PillButton` (packages/ui), `useActivityRows` (shared by both screens), the Activity tab (title, History, Coins and My requests cards, Recent with Rebook), `activity-history.tsx` with Chips. The Activity tab now has no native header. Names History, Recent, Rebook approved and in the Names table. Latest updates, Offers and New chat are approved too and go in the table when E2 and E3 build them.
- Not verified: everything on a real phone (the sideways cards, 130 percent text, Thai, Rebook opening the right shop, Chips on History); the Expo export.
- Not done: coins earned per order, order detail to Grab's trip layout (E4), Messages (E2).

"""
if "## Grab parity E1" not in st:
    h = "- Phase E audit part 2 (2026-12-16, docs only)"
    if st.count(h) != 1:
        p.abort("STATUS anchor not found exactly once")
    p._set(ROOT / S, st.replace(h, block + h, 1))

T = ROOT / "docs/TEST_CHECKLIST.md"
cur = p._current(T)
add = """46. [ ] Customer app, Activity tab: a big "Activity" title (no grey header bar) with a History button at the right; signed in only.
47. [ ] Activity: a sideways row of two cards: "You have N coins now" (opens Rewards) and My requests (opens Requests).
48. [ ] Activity: under Recent, up to five orders (open ones first), each with the service picture, shop name, date, status and price; tapping the row opens the order.
49. [ ] A finished or cancelled order shows a Rebook link; tapping it opens that shop's order screen. An open order has no Rebook.
50. [ ] History opens Activity History with every order; Chips (All and each service ordered from) filter the list; with only one service there are no Chips.
51. [ ] Signed out, Activity shows the sign-in message and no History button. In Thai the words read: ประวัติ, ล่าสุด, จองอีกครั้ง.
"""
if "46. [ ] Customer app, Activity tab" not in cur:
    p._set(T, cur.rstrip("\n") + "\n" + add)

R = ROOT / "readme.txt"
rc = p._current(R)
marker = "  == Unreleased (goes into the next major push) ==\n"
line = "  2026-12-16  Grab parity E1, Activity like Grab: the Activity tab now has a big title with a History button, cards for your coins and your requests, and a Recent list with the shop picture, date, price and a Rebook link on finished orders. History opens a page with every order and a Chip for each service.\n"
if "Grab parity E1, Activity like Grab" not in rc:
    if rc.count(marker) != 1:
        p.abort("readme Unreleased heading not found exactly once")
    p._set(R, rc.replace(marker, marker + line, 1))
p.apply()
