"""Docs for Grab parity B: MASTER_PLAN section 19 and Names row, STATUS, TEST_CHECKLIST items 31-36, changelog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("185_home-feed-docs")
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "Same approval; to be built in Grab parity B |", "Same approval; built in Grab parity B (migration 0053) |", done_if="built in Grab parity B (migration 0053)")
p.replace_once(M, "- Not built yet (Grab parity B): the 2-column Vendor feed with offer tag, the Notification prompt card, the floating Request now button, badges on service pictures (needs a data source), the promo hero layout.\n",
"""- Near you (Grab parity B, IMG_5759): two columns of the closest Vendors, each a card with a photo, the name over two lines, stars and price, and the type with the distance.
- Notification prompt: a new Home widget (website: Home widgets, switched on by default, after Promos; migration 0053). A signed-in customer whose phone notifications are off sees a card with a Turn on button; it asks the phone for permission and saves the push token, or opens the app's page in the phone's Settings when the phone will not ask again.
- Floating Request now button: a round button at the bottom right above the tabs; the Home widget Request now switches it together with the two Shortcut cards.
- Not built yet: the offer tag on Vendor cards (no offer data on the search result yet), badges on service pictures (no data source), the promo hero layout.
""", done_if="- Near you (Grab parity B, IMG_5759)")

S = "docs/STATUS.md"
p.replace_once(S, "## Grab parity A (2026-12-16): customer Home header and shortcuts (patches 181-183)",
"""## Grab parity B (2026-12-16): Home feed, Notification prompt, floating button (patches 184-185, migration 0053)
- Done: Near you is two columns (photo, 2-line name, stars and price, type and distance); new Home widget Notification prompt (key `notification_prompt`, types, website Home widgets list, migration 0053 applied to TEST, db-test harness loads it); round Request now button floating bottom right (hidden when the Request now widget is off); `FloatingButton` in packages/ui; `useNotificationPrompt` in apps/customer PushRegistration.tsx; keys `home.notify.*`.
- Checked: typecheck customer, vendor, ui, web; tests types 211, i18n 12, tokens 46, db-tests account 13 and appearance 11.
- GAPS reported: the offer tag (Grab's orange tag) has no data on the search result; badges on service pictures have no data source; the promo hero layout is not done. Master and Franchise: the new widget appears in Home widgets, the floating button follows Request now (no switch of its own), the header buttons have no switch.
- Order note: on the Master's list the prompt and Request now share sort 20 and the key order decides (prompt first). Move them on Home widgets if you want another order.
- Not verified: anything on a real phone (permission prompt, Settings jump, token saved after Turn on, the 48 percent cards in Thai and at 130 percent text), an older list upgrading on a database that has franchise-own widget lists (the migration's insert ran on TEST: the Master's list got the row), Expo export (did not finish in 170 s on this machine).
- Next: Grab parity C (search page, All filters sheet, Show on map sheet).

## Grab parity A (2026-12-16): customer Home header and shortcuts (patches 181-183)""", done_if="## Grab parity B (2026-12-16)")

T = ROOT / "docs/TEST_CHECKLIST.md"
cur = p._current(T)
add = """31. [ ] Customer app, Home: Near you shows two columns of vendor cards (photo, name over up to two lines, stars and price, type with distance). Tapping a card opens the shop (a guest goes to Sign in). With no vendors the grey note shows.
32. [ ] Phone notifications off, signed in: a card "Turn on notifications and get timely updates" with a Turn on button shows on Home. Tap it: the phone asks; after Allow the card disappears and a push token is saved. If you had refused before, the button opens the app's page in the phone's Settings.
33. [ ] Notifications already on, or a guest: the card does not show.
34. [ ] Website, Home widgets (Customer app): Notification prompt is in the list and can be switched off and moved; after switching it off the card is gone from Home.
35. [ ] Home: a round Request now button floats at the bottom right above the tabs and stays while scrolling; it opens Request now (a guest goes to Sign in). Switching the Request now widget off on the website removes it and the two Shortcut cards.
36. [ ] Text size 130 percent and the app in Thai: the vendor cards stay two columns, names wrap to two lines and nothing is cut off.
"""
if "31. [ ] Customer app, Home: Near you" not in cur:
    p._set(T, cur.rstrip("\n") + "\n" + add)

R = ROOT / "readme.txt"
cur = p._current(R)
marker = "  == Unreleased (goes into the next major push) ==\n"
line = "  2026-12-16  Grab parity B (migration 0053), customer Home: Near you is two columns of vendor cards like Grab, a new Notification prompt card (Turn on) shows while phone notifications are off and can be switched on or off and moved on the website Home widgets, and a round Request now button floats above the tabs. Run migration 0053 on your Supabase project. Offer tags and the promo layout are not built yet.\n"
if "Grab parity B (migration 0053)" not in cur:
    if cur.count(marker) != 1:
        p.abort("readme.txt: Unreleased heading not found exactly once")
    p._set(R, cur.replace(marker, marker + line, 1))
p.apply()
