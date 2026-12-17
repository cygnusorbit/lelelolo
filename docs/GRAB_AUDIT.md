# Grab audit (2026-12-16): Home first

Source: Grab screenshots in ~/Downloads/Grab (36 files, 390x844 pt at 3x). Home was read in full (IMG_5757 to IMG_5759). The search page, All filters sheet and Show on map sheet (IMG_5761, 5762, 5764) were read for the next round. The other screenshots are not audited yet.
Plan lines followed: MASTER_PLAN "Interface rule" (Layout and navigation follow Grab: bottom tabs customer Home, Activity, Messages, Rewards, Account; a home screen made of widgets that admins switch on and order, including a wallet strip and a promo carousel; the Account tab follows Grab). Names: only words from the Names table.

## Status (2026-12-16)
Names approved ("use your proposals") and added to the Names table. Grab parity A built: rows 1, 2, 3, 4, 6 below (header, flat edge, service grid, Shortcut cards, round arrow). Rows 5, 7, 8, 9 are Grab parity B; rows 10 and 11 are not gaps. The wallet strip stays a widget (the plan names it). The phase label "29" was already used by website themes, so phases are called Grab parity A, B, C.

## Customer app, Home tab: Grab against ours

| # | Grab Home (top to bottom) | Ours today | Gap | Recommendation |
|---|---|---|---|---|
| 1 | Dark brand-colour header: round scan button, white search pill (placeholder text), coins button, profile avatar. No greeting. | Brand-colour header with a two-line greeting (h1) and the search pill under it. No scan, coins or profile button. | Structure | Header row: Scan button, search pill, coins button, profile button (Name card, Scan are names in the table). Remove the greeting. |
| 2 | Header ends flat; the white page starts under it. | White sheet with radius 24 overlapping the header (HomeSheet). | Layout | Flat edge, no overlap. |
| 3 | Service grid: 5 columns, 2 rows, swipes sideways with page dots. Big picture icon with a plain label (14 regular), small badge on some (MEGA, 50%). No tile background. | 4 columns, wraps down, 7 categories plus "All". Icon on a soft brand tile, label 12 in up to 3 lines. | Structure and size | 5 columns, 2 rows, sideways swipe with dots, no tile background, 14 regular label, optional badge. |
| 4 | Two side-by-side shortcut cards: small grey line, bold title, icon at the right (Activate GrabPay, Schedule Ride to airport). | Wallet strip (coins, value, level) and a Request now banner (strong colour). | Structure | Two side-by-side cards in that form for Request now and Look Around (both in the Names table). The wallet strip moves to the coins button in the header. |
| 5 | Promo hero with a big picture, bold title with a round chevron, one line of text, then a row of promo cards. | Promo carousel (admin Promos), one card at a time. | Structure | Same data (Promos), Grab layout: title with chevron, card row. |
| 6 | Section title (18 bold) with a round grey chevron button next to it. No "See all" text at the far right. | Section title with a "See all" text link at the far right in the brand colour. | Function and layout | Chevron button next to the title, as Grab. |
| 7 | Notification prompt card: light blue, bold text, round picture, white "Turn on" pill. | None. | Missing function | Card shown while push is off; "Turn on" asks for permission. Needs a name (see Names). |
| 8 | Shop feed: 2 columns, tall cards: photo, orange offer tag on the photo, name (2 lines, bold), star rating, category icon and distance. The feed goes on down the page. | A sideways row of 220 pt cards (Nearby), 8 items, then Look Around map preview. | Structure and function | 2-column vertical feed of the nearby Vendors with the same card parts. "Offer tag" needs a source (coupons, Promos). |
| 9 | Floating round button above the tabs at the right (shortcut). | None. | Missing | Floating Request now button. |
| 10 | Tabs: Home, Moments, Finance, Activity, Messages. Active tab is a filled icon with the brand colour label; badge on Messages. | Tabs: Home, Activity, Messages, Rewards, Account (the plan's tab list). | Not a gap | The plan fixes our tab list. Grab's Moments and Finance are not in the plan. Account and Rewards stay as tabs. |
| 11 | Pull a long page: ad cards ("Ad", sponsor) and big brand banners. | Promos only. | Out of scope | The plan has no ads. Skip. |

## Next screens (not yet audited)
Search page (back arrow, grey search field, "People are loving" picture row, "You may want to search" chips), All filters sheet (left list Location, Services, Occasions with a right list and round selectors), Show on map sheet (three cards), Account/profile menu, Language, order flows, shop page, chat, activity, finance. 28 screenshots remain.

## Names: found differences (rule 23)
1. Not in the Names table, added by me in Phase 28A and 28B: **Language** (Account entry and page), **App language**, **AI Translate**, and the code name **Chip**.
2. The word "provider" where the plan says Vendor, in text I wrote: MASTER_PLAN section 17 (AI Translate line), readme.txt changelog lines for Phase 28B (two lines), and code comments in `AutoTranslate.tsx`, `LanguageViews.tsx` and the 28B docs in STATUS. The screen text is already "vendors" (en.ts, lang.aiBody).
3. New names the Grab Home would need, to be approved before building: the notification prompt card, the two shortcut cards, the coins button and the profile button in the header, the floating button.
4. Open decision already in the Names table: the Interface rule line writes "provider Home, Jobs, Orders..." for the vendor app tabs.

## Coverage check (rule 22), Home and language
| Role | Where the plan says this role works | Screen in the code | Gap |
|---|---|---|---|
| Master | Website, Home widgets, Appearance, Promos | /admin/widgets, /admin/appearance, /admin/promos | New Home parts (items 1, 3, 4, 7, 8, 9) have no widget switch yet |
| Franchise (Franchisee) | Website, same pages for its area | /franchise/widgets, /franchise/appearance, /franchise/promos | Same as Master |
| Vendor | Vendor app | Tabs, Account, Language | The vendor app Home has not been compared with a Grab screen (Grab has no vendor app); not audited |
| Customer | Customer app | Home tab, Look Around, Account, Language | Gaps 1 to 9 above |
| Driver | Driver mode in the vendor app | apps/vendor/app/team.tsx, team/[token].tsx | No Language entry check for Driver mode; not verified |
| Affiliate / Reseller | Affiliate screen in the apps and the website | apps/customer/app/affiliate.tsx, apps/vendor/app/affiliate.tsx, /affiliate on the website | Not audited |

## Proposed phases (waiting for your approval)
1. **Names**: answer the names in section "Names" above; I then change "provider" to "Vendor" in my own text and add the approved names to the Names table.
2. **29A Home header and shortcuts**: header row, flat edge, 5-column service grid with dots, two shortcut cards, section header chevron.
3. **29B Home feed**: 2-column Vendor feed cards, offer tag, notification prompt card, floating Request now button, new widget switches on the website (Home widgets).
4. **29C Search and Look Around**: search page, All filters sheet, Show on map sheet, matched to screenshots 5761 to 5764.
5. **30+**: the other 28 screenshots, screen by screen, then function parity.

## Phase E: Activity and Messages (2026-12-16)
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

## Phase E part 2: Account, Rewards, shop list and shop page (2026-12-16)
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
| 3 | Category picture row (All, Travel, Food ...) and picture cards with the coin price. | None built. The plan says what coins buy: vendor vouchers priced in coins (Release 1.5: QR redeem engine, the vendor scans the voucher in store). | Not a plan gap. A build gap: the Release 1.5 voucher feature (migration, vendor creates a voucher, customer claims it with coins into a QR wallet, vendor scans) does not exist yet. The Catalogue lists those vouchers. |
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
| Master / Franchise | Website Rewards (rules), Promos | No screen yet to create coin-priced vouchers (Vendor creates them; Master and Franchise can fund platform vouchers): build GAP, Release 1.5 |
| Driver, Affiliate / Reseller | Not touched | Not audited |

## Proposed order (updated)
E1 Activity, E2 Messages, E3 Notification centre, E4 order detail, E5 shop page and list rows, E6 Account regroup and profile card, E7 Favourites grouped, E8 Rewards tabs (Catalogue lists coin-priced vendor vouchers, so it comes after the Release 1.5 voucher feature: vendor makes a voucher, customer claims it with coins, QR wallet, vendor scans). Correction 2026-12-16: the plan already decides this; my first audit missed it.
