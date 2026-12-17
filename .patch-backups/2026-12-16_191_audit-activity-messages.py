"""Phase E (audit only, no app change): Grab Activity, Activity History, trip detail, Messages, message detail, Finance, Foodie passport against our tabs.
Appends a section to docs/GRAB_AUDIT.md and a STATUS line. New names are PROPOSED only (rule 20); nothing is added to the Names table."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("191_audit-activity-messages")
A = ROOT / "docs/GRAB_AUDIT.md"
cur = p._current(A)
MARK = "## Phase E: Activity and Messages (2026-12-16)"
if MARK not in cur:
    p._set(A, cur.rstrip("\n") + "\n\n" + """## Phase E: Activity and Messages (2026-12-16)
Read: IMG_5770 (Activity), 5773 (Activity History), 5771 (trip detail), 5769 (empty detail, skipped), 5773/5774/5775 (Messages, message list, notification detail), 5767/5768 (Finance, Finance Settings), 5766 (Foodie passport).
Plan lines followed: Interface rule (bottom tabs customer Home, Activity, Messages, Rewards, Account; Layout follows Grab); section "Notification centre" (a planned item). Code compared: `apps/customer/app/(tabs)/activity.tsx`, `messages.tsx`, `OrderListItem`, `InboxList`. Not compared yet: `/orders/[id]` and `/chat/[id]` (read them before E1/E2).

### Activity tab

| # | Grab | Ours today | Gap | Recommendation |
|---|---|---|---|---|
| 1 | Big bold "Activity" title at the left, a soft pill button "History" (clock icon) at the right. No native header bar. | Native header bar with the tab title. | Layout | Title row like the Home header row; History pill opens the history page. |
| 2 | A sideways row of info cards: "You have 3,363 coins now / Use them to redeem exclusive items" and a link. | None. | Missing | Card with the customer's Coins and a link to the Rewards tab (Coins exists in the plan). |
| 3 | "Recent" section, rows: service picture, bold two-line title, grey date and time, price at the right (coins earned under it), blue "Rebook" link with an arrow. | Card per order (OrderListItem) titled by shop name; no price column, no Rebook, no coins earned. | Structure and function | Same row layout; Rebook opens the shop front with the same item. |
| 4 | Activity History page: back arrow, filter chips by service (Transport, Food, Mart ...; the selected one is dark), the same rows, older first loads. | One long list of all orders. | Missing | History page with Chips by Category; Activity shows only the latest rows. |
| 5 | Trip detail: date title, Booking ID with a copy button, a note card, a route map card, a payment card, Total with a chevron. | `/orders/[id]` (not read yet). | Not compared | Read first, then list the gaps. |
| 6 | Pull-down and grey empty state. | EmptyState component. | None | Keep. |

Our extra: "My requests" link (Request now). It stays; Grab has no equivalent. Put it as an info card in the sideways row.

### Messages tab

| # | Grab | Ours today | Gap | Recommendation |
|---|---|---|---|---|
| 1 | Big bold "Messages" title, no native header. | Native header bar. | Layout | Same title row as Activity. |
| 2 | Pinned system threads on top: "Latest updates" (bell), "Super deals" (verified badge), "Your opinion matters". Each has a date and a green unread count. | Only chats with Vendors. | Missing function | System threads fed by the Master (and Franchise for its area): Promos and notices. This is the planned Notification centre. Needs names. |
| 3 | Chat rows: round avatar, bold name, grey last line, date at the right. Ended chats are greyed ("This chat remains open for this ride"). | InboxList: bold unread. | Small | Add the grey style for closed chats once orders have a closed state. |
| 4 | Round dark button at the bottom right to start a new chat. | None. | Missing | Button opens Look Around (a chat starts from a Vendor). Needs a name. |
| 5 | Thread of cards (picture, text, green "Read more" pill, time, date separators) and the footer "Only Grab can send messages." | None. | Missing | Same, the footer says only the platform can send in system threads. |
| 6 | Notice detail: back arrow and a bin icon, big title, date and time, body, one green button at the bottom. | None. | Missing | Same, a delete (hide) action per notice. |

### Not in our plan (Grab only)
- Finance tab (GrabPay balance, Recommended for you, Recent transactions): the plan fixes Rewards in its place (Coins, wallet strip). Finance Settings maps to Account: Payment methods and "Log out of all devices" (the Emergency Switch) already exist.
- Foodie passport (streak and achievement badges, Posts), Moments tab: not in the plan. Needs a Master decision, not built.

## Names to approve (proposed, rule 20; not yet in the Names table)
- **History** (button on Activity, page title "Activity History"): Grab IMG_5770/5773; plan line: Interface rule (Activity tab).
- **Recent** (section title on Activity): same.
- **Rebook** (link on an order row): same.
- **Latest updates**, **Offers** for the two system threads (Grab: Latest updates, Super deals): plan line: Notification centre (planned item). Proposal: "Latest updates" for notices, "Offers" for Promos, so no Grab brand word is used.
- **New chat** (round button on Messages): Grab IMG_5773.

## Coverage check (Phase E)
| Role | Screen where the plan has this role work | Gap |
|---|---|---|
| Customer | Activity, Messages | Gaps above |
| Vendor | Vendor app Orders and Messages tabs | Not compared with Grab (no vendor screens in the set); rows get the same layout later |
| Master | Website: Promos, Home widgets | No screen to send a notice to the Notification centre: GAP |
| Franchise | Website: Promos for its area | Same GAP |
| Driver | Driver mode in the vendor app | Not touched |
| Affiliate / Reseller | Affiliate screens | Not touched |

## Proposed phases (waiting for your approval and names)
1. **E1 Activity**: title row with History, Coins card, Recent rows with price and Rebook, History page with Chips. Needs the names above and a read of `/orders/[id]`.
2. **E2 Messages**: title row, New chat button, grey closed chats.
3. **E3 Notification centre**: tables, a Master/Franchise screen to send notices, the two system threads, notice detail with delete. Needs a migration and a plan section.
4. **E4**: trip detail (`/orders/[id]`) to Grab's layout.
""" + "\n")
S = ROOT / "docs/STATUS.md"
s = p._current(S)
line = "- Phase E audit (2026-12-16, docs only): Activity and Messages against Grab IMG_5766 to 5775 is in docs/GRAB_AUDIT.md. Names History, Recent, Rebook, Latest updates, Offers and New chat are proposed and wait for approval; nothing is built.\n"
if line not in s:
    h = "## Grab parity C2 and C3"
    if s.count(h) != 1:
        p.abort("STATUS heading not found exactly once")
    p._set(S, s.replace(h, line + "\n" + h, 1))
p.apply()
