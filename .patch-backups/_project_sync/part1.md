# Nearby Services Marketplace — Design and Roadmap

Status: draft for approval · Last updated 2026-12-16 (Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

## 1. Intent
A scalable business, designed for every country and launched in one city first. It helps people find **nearby solo freelancers, self-employed workers and professionals**, such as handymen, cleaners, dentists, lawyers and engineers. Customers can see them on a map, chat with them, book or order, and pay. The idea started from WeChat's "Look Around": discovery is map-first and both ways, so customers find vendors and vendors find customer requests.

**Why it can win (from competitor research):** customers mainly complain about no-shows, prices that rise on the day, poor work and slow replies. Vendors complain about paying for leads and high commissions (Thumbtack lead fees, Airtasker's 12.5–20% fee, Urban Company's ~28%). Our edge is map-based discovery, trust features built into the product, flexible vendor fees, and local franchise operators.

**Business shape:** Master (you) > Franchise > Vendor > Customer, plus Drivers, Affiliates and Resellers. Start with a free public beta to collect data, switch on fees, then grow release by release.

## 2. Goals, non-goals, anti-goals
**Goals**
- Vendors and customers find each other easily on a live map or grid within a chosen radius.
- Launch as a free public beta to collect real demand, price and reliability data, then switch on vendor and franchise fees, then add in-app payments and more products.
- Trust that's visible: verified reviews, a reliability guarantee, price lock and photo proof.
- One codebase and one database that grow to franchises and many countries without a rewrite.

**Non-goals for launch:** in-app card payments, platform drivers, event ticketing, pay-per-question experts, advanced franchise tools, affiliate payouts, and open selling by anyone. All of these are planned in later releases.

**Anti-goals**
- Storing a searcher's location, or showing anyone's exact location without consent. Customer requests show a rounded area until accepted.
- Showing a vendor's or driver's live location outside an active order.
- Any user seeing another franchise's data.
- Paid placements that aren't labelled, or that hide offline or unverified status.
- Running production on Supabase's free tier.

## 3. Roles
| Role | What they do |
|---|---|
| **Master** | Platform owner. Sets categories, fee plans, token types and rates, reward rules, coupons, boosts, contests and affiliate rules. Approves vendors (until franchises exist). Sees everything. |
| **Franchise** | Tenant that owns a territory (map polygon). Recruits, approves and manages its vendors. Sees only its own data. Chooses a White-label or Standard plan. (Lean version in Release 1; advanced tools in Release 5) |
| **Vendor** | A solo freelancer, shop or professional. Has a profile, catalog, weekly schedule, online/offline switch and payment methods. Serves customers themselves or, later, uses platform drivers. |
| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
| **Driver** | Delivers or travels for a vendor. Either a member of the vendor's own team, assigned by the vendor (Release 1.5), or a freelance platform driver hired per job (Release 4). Uses driver mode in the vendor app (see the open decision in section 14). |
| **Affiliate / Reseller** | Earns commission from referral codes, with single-level rates set by Master. Simple affiliate program with manual payouts in Release 1.1; resellers and automatic payouts in Release 6. |

### Who uses what
Three products in total: the **customer app** and the **vendor app** (both mobile), and one **website**.

| Who | Uses | What for |
|---|---|---|
| **Master** (you) | Website (admin) | Vendor approval, categories, fee plans, tokens and reward rules, contests, affiliates, moderation, beta data dashboard |
| **Franchisee** | Website (franchise dashboard, white-label themed if on that plan) | Invites and campaigns, vendor approval, gap report, earnings |
| **Vendor** | Vendor app | Shop, catalog, schedule, jobs, chat, On my way, proof photos, earnings, Team |
| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Customer** | Customer app, plus the public web shop pages | Look Around, shops and cart, Request now, booking, tracking, chat, reviews, rewards |

## Names (use exactly these words)
Master rule: screens, menus, code identifiers, docs and replies use the words below, never a synonym. A name that is not in this table is asked about first (CLAUDE.md rule 20). Line numbers are for docs/MASTER_PLAN.md.

| Name | What it is | Where the plan says it |
|---|---|---|
| **Master** | Platform owner | Section 3, role table |
| **Franchise** | Tenant that owns a territory | Section 3, role table |
| **Franchisee** | The person who uses the franchise dashboard on the website | Who uses what |
| **Vendor** | A solo freelancer, shop or professional. Never "Provider" | Section 3, role table (the word is used throughout the plan) |
| **Customer** | Person who browses, orders and books | Section 3, role table |
| **Driver** | Delivers or travels for a vendor | Section 3, role table |
| **Affiliate / Reseller** | Earns commission from referral codes | Section 3, role table |
| **Customer app**, **vendor app**, **website** | The three products | Who uses what |
| **Look Around**, **Request now**, **On my way** | Customer and vendor screens and buttons | Releases and Who uses what |
| **Founding vendor**, **Verified**, **Free**, **Pro** | Vendor badges and plans | Release 1 and Release 1.1 |
| **Standard**, **White-label** | Franchise plans | Section 3, Franchise row |
| **Fee plan**, **Appearance**, **Home widgets**, **Promos**, **Beta data dashboard** | Website areas the plan names | Interface rule and Release 1 |
| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |
| **Team**, **Driver mode**, **Invite a driver**, **Assign** | Vendor app: the vendor's own drivers (Account tab entry and screen), what a driver sees, the invite button, the order button | Vendor row (line 45) and Release 1.5 "Vendor's own drivers and team" (line 234). Approved by the user 2026-12-15 |
| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | Approved 2026-12-15 ("go") |
| **Busy**, **Free** | Vendor app, Team screen: whether a driver has an open job | Release 1.5 "Vendor's own drivers and team" ("busy/free status and completed jobs"); approved 2026-12-15 |
| **Name card**, **Scan** | Vendor app: the QR code a customer scans (Account tab entry and screen). Customer app: the camera screen that reads it (Account tab entry) and adds the vendor to Favourites | Vendor shop (line 150): "a QR code to share ... follow the shop (favourites)"; approved 2026-12-15 ("go") |
| **Language**, **App language** | Both apps: the Account tab entry and its page; the row on that page that opens the phone's own settings for the app | Interface rule ("The Account tab follows Grab too"); proposed 2026-12-15 (Grab audit), approved 2026-12-16 ("use your proposals") |
| **Languages** (also the Master page), **Languages offered** (Country settings card), **Translations**, **Translate all** | Master page Languages (add a language, switch it on or off, set its order); Country settings card Languages offered (which languages a Country's items may use); and the website editors for Promos and Notices: the row of language chips (Languages), the title and text written in each language (Translations), and the button that fills the empty places by machine (Translate all) | Approved 2026-12-18 (the user answered go) |
| **App wording** | Master page App wording (Look and feel): the words of the apps (buttons, labels, messages) in every language except English, with a search box, a switch for texts that still show English, Save and Remove per text, and Translate all (fills only texts that still show English, 20 at a time, never replaces a typed text). English and Thai wording stays in the apps' code; a text saved here replaces it and adds any other language | Approved 2026-12-19 (the user answered go) |
| **Message templates**, **Title (English)**, **Text (English)** | Master page Message templates (Look and feel): every message the apps and the server send (orders, chat, billing, payouts, documents, Team, safety), with the English title and text and, for each language switched on, its title and text; a search box, a switch for messages that still show English, Save and Remove per text. A language text must keep the same {values} as the English message. A language with no text shows English. People read a message in their own language in the apps' inbox and in push | Proposed 2026-12-28, approved 2026-12-28 (the user answered go and next); built in step 5e-3 (migrations 0096 to 0105); Translate all for messages comes in 5e-3d |
| **Translation service**, **Active**, **Save key**, **Remove key**, **Key set** | Master page Translation service (Look and feel): choose which service translates the apps' wording and the messages (Claude or OpenAI), set its model, paste its key. Only the Active service is used. The key is saved encrypted (Supabase Vault), is never shown again (only Key set and the last 4 letters) and only the server reads it. Without a saved key the old Supabase secret for Claude still works | Proposed 2026-12-28, approved 2026-12-28 (the user answered go); built in step 5f (migration 0108) |
| **Category names**, **Translate all categories** | Website Categories page: the card Category names (a category's name in each language, with the shared language editor) and its button that fills every empty place in every category (Translate all, for all categories at once) | Approved 2026-12-19 (the user answered next) |
| **Badge names**, **Save badge names** | Website Rewards page: the card Badge names (a badge's name in each language, with the shared language editor) and its save button | Approved 2026-12-19 (the user answered next) |
| **Country names**, **Save country names** | Website Country settings page: the card Country names (a country's name in each language, with the shared language editor) and its save button | Approved 2026-12-19 (the user answered next) |
| **AI Translate** | Language page: the switch that shows vendor-typed text in the app language | Same approval |
| **Chip** | Code name for the 36-tall pill used to pick one choice (filters, sort, price, day, time) | Same approval |
| **Shortcut cards** | Customer app Home: the two side-by-side cards, Request now and Look Around (the Home widget Request now switches them) | Interface rule (home screen of widgets); same approval; built in Grab parity A |
| **Notification prompt** | Customer app Home: the card with a Turn on button, shown while push is off | Same approval; built in Grab parity B (migration 0053) |
| **Header buttons** | Customer app Home header: Scan, Rewards (the coins) and Account (the profile picture); each opens the screen with that name | Same approval; built in Grab parity A |
| **Search** | Customer app: the page the Home search field opens (back arrow, search field, Services, Popular searches). Typing and pressing search opens Look Around on the vendors whose name or service matches | Interface rule (Layout follows Grab, IMG_5761); proposed and approved 2026-12-16 |
| **Services**, **Popular searches** | The two section titles on the Search page | Same approval |
| **History**, **Recent**, **Rebook** | Customer app Activity tab: the button (and its page, titled Activity History) that lists every order; the section of the latest orders; the link on a finished order that opens the shop's order screen again | Interface rule (Activity tab, Layout follows Grab, IMG_5770 and 5773); proposed 2026-12-16 and approved the same day ("Go"); built in Grab parity E1 |
| **Latest updates**, **Offers**, **New chat** | Customer app Messages tab: the pinned thread of your notifications, the pinned thread of the Master's and Franchise's promos, and the round button that starts a chat by opening Look Around | Planned "Notification centre" and Interface rule (Messages tab, Layout follows Grab, IMG_5773 to 5775); approved 2026-12-16 ("Go"); built in Grab parity E2 and E3 |
| **Country**, **Country settings** (Master page, called Countries before 2026-12-16), **Country theme** | Website, Admin, Country settings: the Master adds countries (code, names, currency, default language, time zone, phone code, date format, distance unit), puts each territory in a country and sets a country's colour theme. Colours are chosen in this order: a white-label franchise's own palette, then its country's theme, then the platform palette. A Sponsored vendor can be limited to one country (Ranking, Sponsored vendors). A promo for everyone can be aimed at one country (Promos, Who sees them). The default language is used: a person who never picked a language in the app gets the language of their territory's Country (a change of the phone's own language setting still wins, and a language picked in the app always wins). Currency, language and time zone are base settings of the Country: every price, date and label reads them (decided 2026-12-16 by the user; see Release 1, Foundation). Status: read by the apps and the website (one formatter for money, time and distance; the map centre and its "central Bangkok" text are still fixed, see STATUS) |
| **Sponsored** (label), **Sponsored vendors** (Master section) | Website, Admin, Ranking: the Master picks vendors and dates for the Sponsored spots on the customer front page, with a limit on how many are live at once. Cards show the label Sponsored. Set by hand, nothing is charged |
| **Road route** | Customer app, order page while the order is On my way: the map line and the arrival time follow the roads (Google Routes API, plan line 306), refreshed when the Vendor has moved about 200 m or a minute has passed. Needs the Master's switch **Show road route on order page** (Country settings, off by default) and a **Road route limit per day** per person. The Customer's position is sent only to ask for the route and is never stored. When it is off or not available, the straight line and the rough estimate stay (migration 0077, patches 271-272). Named 2026-12-17 (the user answered go) |
| **My ranking** | Vendor app, Account menu (and a button on the Rating widget of Home): the Vendor's own score out of 100, place among Vendors of the same service in the same territory ("Place 2 of 4"), status (**Top rated**, **Pinned vendors**, **Sponsored**) and how many points each part gives: **Stars**, **Replies**, **Finished jobs**, **Cancellations**, **New Vendor bonus**. Only the Vendor's own numbers; the parts add up to the score the Recommended sort uses (migration 0076). A shop that is not approved and published sees "not ranked yet". Named 2026-12-17 (the user answered go) |
| **Service badge** | Customer app Home, on a service tile (Grab IMG_5757, "MEGA" / "50%"): a small badge "-N%" showing the biggest live Discount price percent among Vendors of that service in the Customer's Country; nothing is shown when there is none. Automatic from real discounts, no screen to type it (migration 0075). Named 2026-12-17 (the user answered go) |
| **Offer cards**, **Country banner** | **Offer cards** (Customer Home, a Home widget after Promos): a sideways row of services that have a live Discount price in the Customer's Country, nearest first; each card shows the picture, the Discount price, the Normal price struck through and the percent; tapping opens the Vendor's order screen. Master, Country settings: a switch "Show Offer cards on Home" and a limit of 1 to 30 cards (default on, 10). The same data puts the percent in the Offer tag on Vendor cards ("Offer · 33% off"). **Country banner** is a Hero banner whose Who sees them is one Country (no new screen). Named 2026-12-17 (the user answered go) |
| **Banners**, **Hero** (placement) | Website, Promos: a promo can carry a picture (English, and optionally Thai) and sit in the **Hero** spot, the big picture at the top of Customer Home, or in the Promo carousel. Franchise staff do the same for their own customers. The Hero shows where the Promos widget sits, so move that widget to the top in Home widgets. Named 2026-12-16 |
| **Notices**, **Franchise notices** | Website: the page where the Master (to every customer or one franchise) or Franchise staff (their own customers) send a message that appears in Messages, Latest updates | Planned "Notification centre"; named 2026-12-16 after the user's "Next" (the website menu words follow the existing Promos and Franchise promos pages); built in the notice sender |
| **Offer** (tag), **Most popular** (tag) | Customer app: the small tag on a vendor card when the vendor has a coupon customers can use now; the tag on a service a shop sells most (sold twice or more, top three) | Interface rule (Layout follows Grab, IMG_5776 and 5778); named 2026-12-16 after the user's "Go all"; built in migration 0058 |
| **Member's benefits** (screen), **Track progress** (button, opens Rewards), **Star rank**, member tiers **Member**, **Silver**, **Gold**, **Platinum** | Customer app: Account profile card pills and the Member's benefits screen. The tier comes from the rewards Level; the Master edits tier names, the Level each starts at and the benefits text on the website (Admin, Member tiers). Benefits are a description only |
| **Top rated** (badge), **Leaderboard** | Customer app vendor cards show the Top rated badge; the customer app Account menu has the Leaderboard screen (best-rated vendors, by service, with a My territory switch); the Master's Ranking page has the Leaderboard by category and territory |
| **Ranking** (Master page), **Pinned vendors** (Pin, Unpin), **Recommended** (sort) | Website, My franchise, Pinned vendors: franchise staff pin a few vendors of their own territory (the Master sets how many, Ranking, Franchise pins); they show first only to customers of that territory. Website, Admin, Ranking: the Master sets the score weights and the fine tuning (distance points per km, review smoothing, text, photo and repeat-reviewer weights, minimums, Leaderboard size), sees every vendor's score and pins up to 5 vendors to the top of the front page; the Customer app sorts by Recommended by default |
| **Service photo** (Add photo, Change photo, Remove photo) | Vendor app, Catalogue of services: one picture per service; shown on the shop page and as Most popular picture cards. The same three button names are used for the customer's profile photo on Edit profile (Customer app), shown on the Account profile card | Interface rule (Layout follows Grab, IMG_5776); approved by the user's "Next" 2026-12-16; built in migration 0059 |
| **General**, **Support**, **Booking ID**, **Share with others** | Customer app: the Account tab section titles; the short code of an order on its page (first 8 letters of the order id); the shop page sheet "Here's what you can do" | Interface rule (Account, order and shop page, Layout follows Grab, IMG_5771, 5778 to 5782); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Grab parity E4 to E6 |
| **Catalogue**, **Ways to earn**, **Vouchers** | Customer app Rewards tab: the list of vendor vouchers you can claim with coins; the cards for each active coin rule; the Vendor app screen where a vendor makes vouchers and redeems a customer's code | Release 1.5 "vendor vouchers priced in coins that the vendor scans in store" and Interface rule (Rewards, IMG_5791 and 5792); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Release 1.5 coin vouchers and Grab parity E8 |
| **Show on map**, **All vendors**, **Ordered before** | Look Around: the sheet that picks which vendors the map and list show (All vendors, Favourites, Ordered before); Favourites is the existing name | Interface rule (IMG_5764); same approval |

**Website menu names that already exist and stay as they are** (the plan does not name them): Overview, Beta, Franchises and staff, Territories and plans, Categories, Fee plans, Pro and plans, Billing report, Affiliates, Rewards, Request now and reminders, Safety and help, Invitation campaigns, Theme.

**Pages named after the role (added 2026-12-13, on the instruction "follow the master plan"; Drivers built 2026-12-15, Phase 37):** Vendors, Customers, Drivers.

**Built (Phase 37, 2026-12-15):** the **Drivers** page for the Master (website, People and places): every driver on any vendor's Team with the vendor, franchise, join date and open and finished jobs. Read only; vendors invite and remove their own drivers. A franchise-level Drivers view is not built (the plan does not ask for one).

**Open decision:** the Interface rule line writes the bottom tabs as "provider Home, Jobs, Orders, Messages, Account". The role is Vendor everywhere else, so the wording there is to be decided by the Master.

## 4. Approaches considered
- **A. The database does the work (picked).** Supabase with Postgres and PostGIS functions, Auth, row-level security, Realtime and Storage. Edge Functions handle webhooks and scheduled jobs. It's the least code and cheapest to run, but the logic lives in SQL, so security rules need automated tests.
- B. Edge Functions in front of everything. It's easier to test, but there's more to deploy and requests are slower.
- C. A custom Node and WebSocket server. It's the most work, and it drops Supabase.

## 5. Tech stack
- **Language:** TypeScript everywhere, in a Turborepo monorepo with shared types, Zod validation and the Supabase client.
- **Mobile: two Expo (React Native) apps from one monorepo**, both using Expo Router and shared packages (design system and components, data layer and Supabase client, maps, chat, translations, rewards):
  - **Customer app:** Look Around, shops and cart, Request now, booking, live tracking of the vendor, chat, reviews, rewards and contests. No background location, which keeps store review simpler.
  - **Vendor app (partner app):** shop and catalog management, schedule and online/offline switch, Request now job alerts, orders, chat, On my way with background location, proof of delivery, earnings, coupons, contests, invites, Pro tools and Team. **Driver mode lives in the vendor app:** team drivers (Release 1.5) and platform drivers (Release 4) sign in with their own phone number and see only jobs assigned to them. (A separate driver app is an open question; see section 14.)
  - One login system for both: the same phone number works in both apps for someone who is both a customer and a vendor. Separate store listings, icons and push setups.
- **Web admin:** Next.js, one app serving the Master admin and the lean franchise dashboard in Release 1, themed per franchise for White-label plans, plus white-label booking pages on subdomains and the public web shop pages (`/s/<shop-name>`).
- **Backend:** Supabase on a paid plan in production, with separate test and live projects.
- **Map:** `react-native-maps` with Google Maps. Animated pins and boost highlights use Reanimated and Skia.
- **Lists and chat:** FlashList. **Data and forms:** TanStack Query, React Hook Form and Zod.
- **Translations:** i18next, with Thai and English at launch.
- **Push:** Expo Notifications. **Payments:** Stripe Billing for vendor and franchise fees (Release 1.1, after the free beta), and Stripe Connect with PromptPay and cards for in-app payments (Release 2).
- **Operations:** EAS Build and Update, Sentry, PostHog, and GitHub Actions running tests on security rules.
- **Interface rule:** slide toggles replace check marks everywhere (filters, settings, online/offline). Colours, spacing, sizes and fonts come only from the shared design tokens. The seven brand colours (brand colour, text on it, background, cards, lines, text, soft text) are set by the Master for the platform and by white-label franchises for their area (website: Appearance); the database refuses colours below WCAG AA contrast. Layout and navigation follow Grab: bottom tabs (customer Home, Activity, Messages, Rewards, Account; provider Home, Jobs, Orders, Messages, Account) and a home screen made of widgets that admins switch on and order (website: Home widgets), including a wallet strip and a promo carousel (website: Promos). The Account tab follows Grab too: profile card, Favourites, Saved places, Payment methods, Help Centre, Safety Centre (SOS with emergency numbers the Master sets, emergency contacts) and Settings. "Sign out" ends only this phone or browser; "Log out of all devices" ends every session. Default brand colour #1494B8.

### Development environment and dependency pins (decided 2026-12-10)
- **Node 22 LTS** on the Mac: `export PATH="$(brew --prefix node@22)/bin:$PATH"`. Node 26 breaks Expo and `pod install`. npm 10.9.9 (the `packageManager` field).
- **Expo SDK 52** with React Native 0.76.5 and React 18.3.1 in both apps. `react-native-maps` 1.18.0 (the version bundled in Expo Go for SDK 52) is used by the customer app only.
- **Root `package.json`** hoists `expo-router ~4.0.0` and pins these with npm `overrides`: react-native-reanimated ~3.16.1, react-native-screens ~4.4.0, react-native-safe-area-context 4.12.0, @react-navigation/core 7.13.6, native 7.1.25, routers 7.5.2, elements 2.9.2, native-stack 7.8.6 and bottom-tabs 7.8.12. Without the pins npm installs newer peers that need a newer React Native (errors seen: EXPO_ROUTER_APP_ROOT, Reanimated ERESOLVE, missing query-string, Unknown prop type in react-native-screens).
- **Declared in each app at SDK 52 versions:** react-native-screens, react-native-safe-area-context, expo-linking and expo-constants; the customer app also declares zod. `expo-linking` has native code: without it the vendor dev build failed with "Cannot find native module ExpoLinking". `packages/ui` lists react-native-safe-area-context as a peer dependency.
- **Dev servers:** the customer app runs in Expo Go (Metro on port 8082); the vendor app is a native dev build (`expo run:ios`, Metro on 8081, started from `apps/vendor`); the website `apps/web` uses port 3001. `apps/*/ios` and `apps/*/android` are generated and git-ignored.
- After a dependency change that moves packages (for example hoisting), remove `apps/web/.next` before restarting the website, or Next shows ENOENT errors for the old package path.
- When a pin or the Node version changes, update this section in the same push.

## 6. Core concepts (data model)
- **Country:** the root of the basic settings: currency, default language, time zone, phone code, date format and distance unit. A franchise (territory) belongs to one Country. Prices, orders, fees and coin rates carry a currency code, and an amount is stored in the smallest unit of that currency.
- **Tenant:** every business table carries `franchise_id`. Row-level security checks the user's role and franchise. Areas without a franchisee belong to the Master's own franchise.
- **Franchise brand:** plan (`standard` | `white_label`), display name, logo, colours, web subdomain or custom domain, LINE Official Account, and message templates. Standard franchises use the platform's brand. App colours and home widgets are stored per white-label franchise (`app_appearance`, `home_widgets`, migration 0019); standard franchises use the platform's.
- **Category:** set up by admin and grouped (Home services, Health, Legal and finance, Engineering and technical, Education, Events). For each category, admin sets the allowed offer types, required verification documents, disclaimer text and privacy level. Adding a profession is a settings change.
- **Offer:** what a vendor sells, with `type` = `service` | `product` | `expert_question` | `event` | `voucher`. It has a title, photos, price or "from" price, duration, stock and variants for products, accepted payment methods, and a **service location**: `at_customer` | `at_vendor` | `either` | `vendor_delivers` | `online`. The service location decides whether the job uses delivery-style tracking or directions.
- **Post:** something a customer or employer publishes, with `type` = `task_request` (vendors quote) | `hiring` (workers apply).
- **Order / Booking:** links a customer, vendor and one or more order items (each an offer with quantity, variant and price) or a post. It moves through requested, accepted, on the way, arrived, started and done, or cancelled; it also records the service location and, for travelling vendors, the time tracking started and stopped. It stores the locked price, approved extra charges, payment method and paid status, the time slot, before and after photos, proof-of-delivery photos (time, GPS, taken by), the confirmation code or customer confirmation, and the assigned person (vendor, team driver or platform driver).
- **Conversation:** has members, so a 1:1 chat is two members and groups use the same structure. It can link to an offer, post or order.
- **Redeemable:** the QR engine for vouchers and tickets, with uses or credit, expiry, status and scan history.
- **Coupon, Review, Favourite, Alert, Boost and Fee plan** are separate tables, all configured by admin.
- **Tokens (in-system currency):** `token_types` created by Master (name, code, icon, scope: platform, one franchise or one vendor; earnable, spendable, purchasable (off by default), transferable between users (off by default); expiry period; daily caps; what it can pay for). `token_rates` per fiat currency with start dates (e.g. 100 Coins = 1 THB), so history keeps its value. One `token_ledger` for every earn, spend, expiry and reversal, recording the token type and its fiat value at that moment.
- **Affiliates:** `affiliates` (approved by Master, code, link, payout details), `referrals` (who signed up through which code), `commissions` (amount, plan, month, status pending, approved or paid) and `payouts` (monthly batches marked paid by admin).
- **Contests:** creator (vendor, franchise or platform), goal metric, period, eligibility, prizes per place, terms, status; a leaderboard computed from the events log; winners linked to prize vouchers.
- **Rewards:** an `events` log of user actions, `reward_rules` (action, audience, reward, conditions, limits, dates, territory), and `rewards_granted` (status pending, granted or reversed), feeding the token ledger, XP and levels, and badges.

