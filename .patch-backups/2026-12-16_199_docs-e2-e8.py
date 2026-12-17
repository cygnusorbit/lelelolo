"""Docs for Grab parity E2 to E8 and coin vouchers (patches 196-198)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("199_docs-e2-e8")
MP = "docs/MASTER_PLAN.md"
anchor = "| **History**, **Recent**, **Rebook** |"
src = (Path(__import__('os').environ['LELELOLO_ROOT']) / MP).read_text(encoding="utf-8")
line = next(l for l in src.splitlines() if l.startswith(anchor))
new_rows = """| **Latest updates**, **Offers**, **New chat** | Customer app Messages tab: the pinned thread of your notifications, the pinned thread of the Master's and Franchise's promos, and the round button that starts a chat by opening Look Around | Planned "Notification centre" and Interface rule (Messages tab, Layout follows Grab, IMG_5773 to 5775); approved 2026-12-16 ("Go"); built in Grab parity E2 and E3 |
| **General**, **Support**, **Booking ID**, **Share with others** | Customer app: the Account tab section titles; the short code of an order on its page (first 8 letters of the order id); the shop page sheet "Here's what you can do" | Interface rule (Account, order and shop page, Layout follows Grab, IMG_5771, 5778 to 5782); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Grab parity E4 to E6 |
| **Catalogue**, **Ways to earn**, **Vouchers** | Customer app Rewards tab: the list of vendor vouchers you can claim with coins; the cards for each active coin rule; the Vendor app screen where a vendor makes vouchers and redeems a customer's code | Release 1.5 "vendor vouchers priced in coins that the vendor scans in store" and Interface rule (Rewards, IMG_5791 and 5792); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Release 1.5 coin vouchers and Grab parity E8 |"""
p.replace_once(MP, line, line + "\n" + new_rows, done_if="**Latest updates**, **Offers**")
act = next(l for l in src.splitlines() if l.startswith("- Activity (Grab parity E1"))
p.replace_once(MP, act, act + """
- Messages (Grab parity E2 and E3, IMG_5773 to 5775): the Messages tab has a big title, two pinned threads (Latest updates opens your notifications, Offers opens the promos the Master and Franchise already send), then every vendor chat, and a round New chat button that opens Look Around (a chat starts from a Vendor). No new table: notices are the existing notifications and offers are the Home promos. Not built: a screen for the Master or Franchise to send a notice to all customers, and a delete (bin) on a notice.
- Order and shop page (Grab parity E4 and E5): the order page shows a Booking ID with a Share button; the shop page has Share and More chips, and More opens "Here's what you can do" (Share with others, Follow this shop). Not built: the chip row above the Look Around list, offer tags, the Most popular two-column items, and the route map on the order page.
- Account and Favourites (Grab parity E6 and E7, IMG_5781 to 5783): Account is grouped General, Support and More, and the Rewards row shows your coins. Favourites are grouped by service with a round arrow to Look Around. Not built: the Profile and level pills, big pictures on Favourites, saved payment cards (Release 2).
- Rewards (Release 1.5 vouchers and Grab parity E8, IMG_5791 and 5792): two toggles, Catalogue (vendor vouchers priced in coins, claimed with coins, shown as a QR and a code) and Ways to earn (one card per active customer coin rule). The Vendor makes vouchers and redeems the code on the Vouchers screen (migration 0054, 0055). Redeem is by typing the code; scanning with the camera is not built. Coins only, no money moves.""", done_if="Messages (Grab parity E2 and E3")

ST = "docs/STATUS.md"
st = (Path(__import__('os').environ['LELELOLO_ROOT']) / ST).read_text(encoding="utf-8")
head = "## Grab parity E1 (2026-12-16): Activity tab (patches 193-194)"
p.replace_once(ST, head, """## Grab parity E2 to E8 and coin vouchers (2026-12-16, patches 196-199)
- Done: Messages (pinned Latest updates and Offers, New chat), Offers page, order page Booking ID with Share, shop page Share and More sheet, Account regrouped (General, Support, More, coins on Rewards), Favourites grouped by service, Rewards with Catalogue and Ways to earn, coin vouchers (migrations 0054 and 0055, applied to TEST), vendor Vouchers screen, customer claim and QR code. Database tests for vouchers and Ways to earn pass (6), plus 4 type tests.
- Not verified: everything on a real phone; the Expo export; the vendor typing a real code on a device; Thai wording; the QR on a real screen.
- Not done: a screen for the Master or Franchise to send notices (Latest updates only shows existing notifications), delete on a notice, camera scan for redeem, the chip row above the Look Around list, offer tags, Most popular items, route map on the order page, Profile and level pills, saved payment cards.
- Names added to the plan on the user's instruction "Do E2 - E8, no questions": Latest updates, Offers, New chat, General, Support, Booking ID, Share with others, Catalogue, Ways to earn, Vouchers.

""" + head, done_if="## Grab parity E2 to E8")

TC = "docs/TEST_CHECKLIST.md"
tc = (Path(__import__('os').environ['LELELOLO_ROOT']) / TC).read_text(encoding="utf-8")
last = next(l for l in tc.splitlines() if l.startswith("51. [ ]"))
p.replace_once(TC, last, last + """
52. [ ] Messages: big title, then Latest updates and Offers rows, then your vendor chats; the round New chat button opens Look Around. Signed out shows the sign-in message.
53. [ ] Latest updates opens your notifications; Offers opens the promo cards, each with a button that opens the right place.
54. [ ] An order page shows "Booking ID: XXXXXXXX" and a Share button that opens the phone share sheet.
55. [ ] On a shop page, Share and More chips; More opens "Here's what you can do" with Share with others and a Follow this shop switch.
56. [ ] Account is grouped General, Support, More; Rewards shows your coins; Favourites are grouped by service.
57. [ ] Vendor app: Account, Vouchers. Make a voucher (price 10 coins). Customer app: Rewards, Catalogue, Claim. Coins drop by 10 and the voucher shows a QR and a 10 character code.
58. [ ] Vendor: type that code in Redeem; it says Redeemed. Typing it again says the voucher was already used. Another vendor typing it says the code was not found.
59. [ ] A customer with too few coins sees "You do not have enough coins yet" and loses nothing.
60. [ ] Rewards, Ways to earn lists the active coin rules with the coins and any limits.""", done_if="52. [ ] Messages")

RD = "readme.txt"
p.replace_once(RD, "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Grab parity E2 to E8 and coin vouchers (migrations 0054 and 0055), Messages, Account, Rewards like Grab: Messages has Latest updates, Offers and a New chat button; orders show a Booking ID; shops have Share and More; Account is grouped General, Support and More; Favourites are grouped by service; Rewards has Catalogue and Ways to earn; vendors make coin vouchers and redeem a customer's code, customers claim them with coins\n", done_if="Grab parity E2 to E8 and coin vouchers")
p.apply()
