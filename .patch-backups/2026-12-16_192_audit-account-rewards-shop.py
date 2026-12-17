"""Phase E audit part 2 (docs only): Grab Account, Favourites, Profile, Language, Calendars, Card details, Profile privacy, Rewards/Coins, shop list and shop page against our app."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("192_audit-account-rewards-shop")
A = ROOT / "docs/GRAB_AUDIT.md"
cur = p._current(A)
MARK = "## Phase E part 2: Account, Rewards, shop list and shop page (2026-12-16)"
if MARK not in cur:
    p._set(A, cur.rstrip("\n") + "\n\n" + MARK + """
Read: IMG_5776 and 5778 (shop list with filter chips and an offers sheet), 5779 and 5780 (shop page and "Here's what you can do" sheet), 5781 and 5782 (Account), 5783 (Favourites), 5784 (Language), 5785 (Calendars), 5786 (card Details), 5787 (Profile), 5788 (Profile privacy), 5789 (Subscriptions), 5790 (VIP), 5791 and 5792 (Coins: Catalogue and Ways to earn). IMG_5777 was not opened.
Plan lines followed: Interface rule ("The Account tab follows Grab too: profile card, Favourites, Saved places, Payment methods, Help Centre, Safety Centre, Settings"); Rewards tab. Code compared: `(tabs)/account.tsx`, `(tabs)/rewards.tsx`, `shop/`, `favourites.tsx`.

### Account tab

| # | Grab | Ours today | Gap | Recommendation |
|---|---|---|---|---|
| 1 | Warm gradient top, a white profile card: avatar, name, a soft "Profile" pill, two outlined pills (Member's benefits, Track progress). | ProfileHeader plus Brand badge and Beta note. | Structure | Same card with a Profile pill that opens Edit profile. The two pills map to Coins and level (existing, Rewards). |
| 2 | A sideways row of payment cards (card, default tag, "Set up now" wallet card). | One row "Payment methods" that opens Edit profile. | Structure | Cards row once Payment methods has real saved methods (Stripe Connect is Release 2: not yet). |
| 3 | Two shortcut cards: Set up Grab for Family, View Grab for Business. | None. | Out of plan | Skip. |
| 4 | Section "For more value": Coins with the amount at the right, Subscriptions, Rewards, Challenges. | Rewards row, no Coins amount. | Small | Show the Coins amount on the Rewards row. Subscriptions and Challenges are not in the plan. |
| 5 | Section titles "General", "Support", "Opportunities"; plain rows with a chevron, no icons. | Three groups with icons and no section titles. | Layout | Add the section titles and drop the row icons, as Grab (rule: follow Grab). |
| 6 | General: Favourites, Dietary preferences, Settings, Safety settings, Language, Calendars, Saved Places. Support: Help Centre, Share feedback. | Favourites, Scan, Saved places, Place alerts, Payment, Rewards, My requests, Notifications, Affiliate, Help, Safety, Settings, Language. | Order and names | Regroup: General (Favourites, Saved places, Settings, Safety Centre, Language), Support (Help Centre, Share feedback), then our own group (Scan, Place alerts, My requests, Notifications, Affiliate). "Share feedback" and "Calendars" are not in the plan. |
| 7 | Language page: "App language" row (opens the phone's settings) and an AI Translate toggle with the list of what it translates and the warning line. | Built in Phase 28A and 28B. | None | Keep. |

### Profile page (IMG_5787, 5788)
Grab has a public profile: cover picture, name, likes, followers, followings, Edit profile, Favourite restaurants, Reviews with filter chips. Profile privacy has a Public profile toggle and "Manage what others can see". The plan has no public customer profile, followers or posts. Not built; needs a Master decision (social features).

### Favourites (IMG_5783)
Grab groups favourites by service with a round arrow at each title (restaurants, saved places, stores), cards with a big picture and a two-line name. Ours is one list. Gap: group by Category with the same section header (chevron button already built in SectionHeader).

### Rewards tab against Grab Coins (IMG_5791, 5792)
| # | Grab | Ours today | Gap |
|---|---|---|---|
| 1 | Header with the coin balance card ("3,363 (about B168)" and "88 expiring on 31 Dec"), a tickets button. | RewardsPanel (not read in detail). | Compare after reading `RewardsPanel`; the plan has Coins and a ledger. |
| 2 | Two dark/soft toggles at the top: Catalogue and Ways to earn. | One panel. | Add the two tabs (Names: "Catalogue" and "Ways to earn" are not in the Names table, proposed). |
| 3 | Category picture row (All, Travel, Food ...) and picture cards with the coin price. | None; no catalogue to redeem coins exists in the plan. | GAP: needs a plan decision (what can coins buy?). |
| 4 | Ways to earn: cards with the reward amount, the rule and a "Use" button. | Rewards engine rules exist (Master sets them) but the customer does not see them as cards. | Show active reward_rules as cards. |

### Shop list and shop page (IMG_5776 to 5780)
| # | Grab | Ours today | Gap |
|---|---|---|---|
| 1 | List page: back arrow, title, search icon; chip row (filter icon, Sort By, Promo, Delivery Fee ...); rows with a big rounded picture, name, stars with count, price band and category, delivery line, then offer pills. | Look Around grid and list (Phase C filters sheet). | Row layout of the list view differs; the chip row above the list is not built (filters are in the sheet only). |
| 2 | Offer pills under each row (B184 off, +4 more) and an offers sheet. | No offer data. | Needs the Promos link to Vendors (same gap as the Home offer tag). |
| 3 | Shop page: picture header with back, heart and a mode selector; a card with picture, name, area, rating, delivery; action chips (Group Order, Order for Later, Share); offer cards; "Most popular" two-column item cards with a Must try tag and a round plus button; a bottom progress bar for the next discount. | `shop/` (not read yet). | Read `shop/[id]` before E5; compare action chips and item cards. |
| 4 | "Here's what you can do" sheet: Share with others, Add to favourites. | Heart toggle. | Add Share. Uses the new BottomSheet. |

### Not in our plan (Grab only): Subscriptions (GrabUnlimited), VIP tiers, Challenges, Family, Business, Dietary preferences, Calendars sync, Moments, public profile.

## Names to approve, part 2 (proposed, not yet in the Names table)
- **Catalogue**, **Ways to earn** (Rewards tab toggles).
- **Share feedback** (Account, Support): only if the Master wants it; the plan has Help Centre.
- **Profile** (the pill on the profile card; the plan has "Edit profile"): proposal is to reuse "Edit profile".

## Coverage check, part 2
| Role | Screen | Gap |
|---|---|---|
| Customer | Account, Rewards, Favourites, shop page | Gaps above |
| Vendor | Shop page is what a customer sees of the Vendor; vendor Account not compared | Not audited |
| Master / Franchise | Website Rewards (rules), Promos | No way to define what Coins can buy (Catalogue): GAP |
| Driver, Affiliate / Reseller | Not touched | Not audited |

## Proposed order (updated)
E1 Activity, E2 Messages, E3 Notification centre, E4 order detail, E5 shop page and list rows, E6 Account regroup and profile card, E7 Favourites grouped, E8 Rewards tabs (Catalogue needs a plan decision first).
""")
S = ROOT / "docs/STATUS.md"
s = p._current(S)
line = "- Phase E audit part 2 (2026-12-16, docs only): Account, Favourites, Rewards/Coins, shop list and shop page against Grab IMG_5776 to 5792 is in docs/GRAB_AUDIT.md. Names Catalogue and Ways to earn are proposed; nothing is built. Open decision for the Master: what Coins can buy.\n"
if line not in s:
    h = "- Phase E audit (2026-12-16, docs only)"
    if s.count(h) != 1:
        p.abort("STATUS Phase E line not found exactly once")
    p._set(S, s.replace(h, line + h, 1))
p.apply()
