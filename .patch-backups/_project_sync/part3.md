## 8. Third-party services
How each charges is a general guide; check current prices before signing up.

### Release 1 (launch)
| Service | What it does for us | How it charges |
|---|---|---|
| **Supabase** (Pro plan) | Database with PostGIS, logins, chat and live updates (Realtime), photo storage, scheduled jobs and Edge Functions | Monthly plan plus usage |
| **Google Maps Platform** | Map on mobile, Places search for addresses, Geocoding, Routes API for arrival times | Free monthly allowance per service, then pay per request |
| **SMS provider** (Twilio, Vonage or MessageBird via Supabase Auth, or a Thai bulk-SMS provider via a custom hook) | Phone login codes, invite and reminder texts | Per message |
| **LINE Messaging API** (LINE Official Account) | Invites, reminders and notifications on Thailand's main chat app; one account per white-label franchisee | Free tier, then monthly plan by message volume |
| **Stripe Billing** (from Release 1.1) | Monthly fees for vendors (Free/Pro) and franchisees (Standard/White-label) after the beta | Per transaction |
| **Expo EAS** | iOS and Android builds, over-the-air updates, push notifications | Free tier, then monthly plan |
| **Firebase Cloud Messaging** | Required for Android push (used through Expo) | Free |
| **Apple Developer Program** and **Google Play Console** | Publishing the app | Yearly (Apple), one-time (Google) |
| **Vercel** (or similar) | Hosts the Next.js admin, franchise dashboards and white-label booking pages, with subdomains and custom domains | Free tier, then monthly per team member |
| **Cloudflare** | DNS, custom domains and SSL for white-label franchisees, basic bot protection | Free tier |
| **Resend** or **Postmark** | Email: admin alerts, receipts, approval and invite emails | Free tier, then by volume |
| **Sentry** | Crash and error reports for app and web | Free tier, then monthly |
| **PostHog** | Analytics and funnels (invites, signups, Request now) | Free tier, then usage |
| **Google Cloud Vision SafeSearch** (or similar) | Screens profile, review and chat photos for unsafe content | Free allowance, then per image |
| **GitHub** | Code, CI (security-rule tests) and MCP access for Claude Code | Free tier |

### Later releases
| Service | Release | What it does |
|---|---|---|
| **Stripe Connect** (cards, PromptPay) | 2 | In-app payments, money held for vouchers and expert questions, payouts to vendors |
| **Stripe Identity** or a Thai identity/KYC provider | 2–3 | Vendor, expert and employer identity and licence checks |
| **Omise (Opn Payments)** or **2C2P** | 2 (backup) | Thai payment alternative if a Stripe Connect feature isn't available in Thailand |
| **Claude API** (or similar AI) | 2 | AI review summaries, help writing offers, moderation support |
| **Daily** or **Agora** | 3 (optional) | Video calls if experts offer video consultations |
| **Crowdin** or **Lokalise** | 6 | Translation management for new languages and countries |

### Running cost at launch
Fixed costs at launch are mainly Supabase, the app-store accounts and any paid tiers you outgrow. Usage costs grow with activity: SMS, Google Maps beyond its free allowance, LINE messages and Stripe fees. Everything else starts free.

## 9. MCP servers for building with Claude Code
Supabase MCP (connected to the test project only), GitHub MCP, Stripe MCP, Sentry MCP, a docs MCP such as Context7, and Playwright MCP for testing the admin website.

## 10. Decided in conversation
- Expo and Supabase, using approach A.
- Look Around has Map and Grid views, profile-photo pins, multi-select category slide toggles (not check marks) and live counts.
- Slide toggles replace check marks everywhere in the apps.
- Vendors set their own payment methods, from the ones the Master has switched on (cash only at first launch). Payment is manual at launch, and in-app payment is the next big release.
- Vendors set their own recurring schedules.
- Fees are set by admin later, not fixed in advance.
- Both kinds of job posting, chat with images, group chat, coupons, vouchers (including vouchers bought with coins), coins and rewards, ranking, favourites, reviews, the online/offline switch, paid boosts, professional categories and the six trust features.
- Built as a scalable business, not only for learning.
- Kick off with a few hard-working franchisees, with a lean franchise layer in Release 1.
- Franchisees choose between two plans: White-label and Standard (non-white-label).
- Automated vendor invitations in Release 1.
- Launch in Bangkok, in Thai and English.
- Delivery-style live tracking in Release 1 for every confirmed job where the vendor travels (not only Request now).
- Release 1 trimmed for a faster launch (see Release 1.5).
- Vendor Free and Pro plans from launch.
- Release 1 is a free public beta for everyone, to collect data; fees start in Release 1.1.
- Vendors can assign their own drivers or hire platform drivers; photo proof of delivery for both vendors and drivers.
- A vendor shop with a cart in Release 1; Pro is the paid monthly vendor subscription.
- An action-triggered rewards engine in Release 1: rewards are given automatically after vendors and customers complete actions.
- Contests with top-3 prizes, run by vendors, franchises or the platform, in Release 1.5.
- Coins are part of a multi-token in-system currency: Master can add token types and set how many tokens equal one unit of each fiat currency. Tokens are closed-loop: spent only inside the app.
- A simple affiliate program in Release 1.1, with manual monthly payouts.
- Three products: a customer app and a vendor app (both mobile, with driver mode inside the vendor app for now), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30 (apps/store).
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).

## 11. My calls (please check)
- **Google Maps** over MapLibre, for better place search.
- **Phone-number login** with an SMS code, which adds a small SMS cost per login.
- **Stripe** for vendor and franchise fees from the paid launch (Release 1.1) and Stripe Connect later, since it supports PromptPay in Thailand.
- **Time-slot booking in Release 1**, so the "shows up" guarantee and free rescheduling have something to apply to.
- Alerts watch saved places, not the phone's live location.
- A simple **Master admin web app in Release 1**, instead of editing data in the Supabase dashboard.
- White-label at launch means branding inside the shared app and web; separate store apps only as a later premium add-on.
- Vendor's own drivers in Release 1.5 (hiring platform drivers stays in Release 4).
- Every vendor gets the shop front, cart and web shop page; Pro adds shop themes and stats.
- Single-level affiliates, organizers selling only their own tickets, vendor-only selling until Release 6, and broadcast dispatch for drivers.

## 12. Left to the builder
The starting category list and icons (visual design is decided: Grab-style layout, see the interface rule), seed data, pagination, exact rate limits and caps, the layout of the schedule editor, and the text of notifications.

## 13. Risk to watch
Release 1 is still substantial: the marketplace, Request now with live tracking, chat, the franchise layer and white-label branding. Background location needs careful app-store permission wording to pass review. If time runs short again, the next items to move to Release 1.5 are vendor coupons, favourite notifications and the white-label booking pages (keep in-app branding).

## 14. Open decisions (not decided yet)
- **Driver app.** Today this document puts driver mode inside the vendor app. An earlier conversation said a separate driver app is also needed. Options: (1) driver mode inside the vendor app; (2) driver mode first, a standalone driver app later; (3) a separate driver app from the start. Recommendation: option 2. Drivers only appear from Release 1.5 (a vendor's own team) and Release 4 (platform drivers), so the beta doesn't need one, and a standalone app can later reuse the shared tracking, proof-of-delivery and login code. **Decided 2026-12-15 by the user: option 2.** Driver mode is built inside the vendor app first (team drivers, Release 1.5); a standalone driver app comes later only if needed. Platform drivers (Release 4) stay after launch.
- **Before or after the Bangkok launch?** Which of the 2026-12-30 additions (restaurant tools, Kitchen / BackStore, Franchise control, supermarket tools) must be ready for the first launch is not decided. Services and Products is.
- **Folder and repository layout.** Today everything lives in one monorepo, `~/Desktop/lelelolo`. The folders `lelelolo-customer`, `lelelolo-vendor`, `lelelolo-driver` and `lelelolo-store` exist on the Desktop but are unused. Options: keep one monorepo, or split into one repository per app. Recommendation: keep one monorepo, so the order rules, privacy rules, design tokens and security tests exist once and the two apps cannot disagree.
- **Names for the base settings (approved 2026-12-16: the user answered go; Normal price and Discount price are to be confirmed when the price form is built).** The Master page that holds a Country's basics (proposed "Country settings"; today it is "Countries") and the field labels Time zone, Currency, Phone code, Date format and Distance unit (Language and Country are already in the Names table). Approved 2026-12-16 (the user answered go) for the Vendor's price fields: **Normal price**, **Discount price** and **Discount ends on** (Vendor, Catalog; the Customer sees the Discount price with the Normal price struck through, and the website shop page shows the same). A discount is live through the end of its last day in the territory's time zone; an order is charged the live price and keeps the Normal price on the order line (migration 0073).

## 15. Build status (2026-12-10)
Code lives in the monorepo `~/Desktop/lelelolo` (apps: `customer`, `vendor`; packages: `tokens`, `types`, `ui`, `discovery`, `vendor-core`, `supabase`, `db-tests`; SQL in `supabase/migrations`). The website (Next.js) lives in `apps/web`.

| Phase | What | Status |
|---|---|---|
| 0 | Monorepo, design tokens, shared types and rules, slide toggle, empty apps | Done, tests pass |
| 1 | Supabase schema with row-level security, 27 security tests; PostGIS search functions (`0002`) | Schema done and tested; PostGIS file written but not run |
| 2 | Look Around: search, filters, live counts, sorting, clustering; Map and Grid screens (sample data) | Done; screens never run on a phone |
| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 3b | Vendor shop, category, offers and hours sync to Supabase (migration 0005); approval states; shop photo bucket | Built and tested (15 database tests, 12 API tests); screens never ran on a phone |
| 5 | Request now (offers, choose, widening radius), live tracking, proof/before/after photos, chat photos, idle-vendor expiry (migration 0006) | Built and tested in the in-process database (22 tests); screens typecheck but never ran on a phone; foreground location only |
| 6 | Website (apps/web, Next.js): sign-in, franchise dashboard with vendor approval, Master admin (franchises and staff, categories, rewards, fee plans, affiliates); migration 0007 | Built, builds and typechecks, 14 database tests; never opened against a live Supabase project |
| T | Test pass on the TEST Supabase project and the iOS Simulator (docs/TEST_CHECKLIST.md) | Steps 1-13 and 15-23 pass; step 14 partial |

Phase 4 notes: orders are created only by the database function `place_order` (the app sends offer ids and quantities, never a price); the price is locked at creation; booking slots cannot overlap per vendor; extra charges need the customer's approval; chat is limited to the two people in an order or a pre-order conversation. Migrations `0003` (orders, booking, chat) and `0004` (sign-up profiles, tenant-isolation hardening). 

Phase 3b/5/6 notes: a vendor's shop is saved to Supabase automatically and sent for approval from the app; approval is by franchise staff or Master on the website. **Request now:** customers pick an instant category, vendors within 3 km (then 5 km after 2 minutes, then 10 km after 4 minutes) see only a rounded area and answer with a price and arrival time; the customer picks one and an accepted order is created at that price; requests expire after 10 minutes. **Tracking:** the vendor's phone shares its position only between "On my way" and "Arrived" while the app is open (foreground only); the database deletes it on arrival. **Photos:** proof/before/after photos are added only by the vendor after arriving; "Done" needs at least one proof photo counted by the database; chat photos live in a private bucket. **Rewards and affiliates (migration 0007):** coins are given by Master-set rules when an order is done; affiliates apply, Master approves them and sets a rate (0-20%); vendors sign up with a code before their shop is approved; commission = a recorded subscription payment x rate, pending then approved then paid (paid outside the app). No subscription payments exist yet, so Master records them by hand in the website.


Test pass (2026-12-10, TEST Supabase project, iOS Simulator): the migrations ran on the TEST project, the PostGIS search works, and the customer app completed Look Around, ordering, chat with a photo, Request now, tracking text, Done with proof and coins. The vendor-side steps of Request now, tracking and Done were run in the database as the vendor (row-level security and the real functions apply), because the vendor app could not be pointed at its own Metro server in that session. The Simulator map is Apple Maps, not Google Maps.

Not yet verified: anything on a real iPhone (camera, location accuracy, push notifications), the vendor app's own screens for checklist steps 14, 16 and 18-20, the real SMS provider (test numbers only so far), payments (not built), Google Maps keys, and any production Supabase project. One map crash (bubblingEventTypes, react-native-maps marker in Expo Go) happened once and did not repeat; a MapBoundary now shows the error and offers the grid.

## 16. Text and box standard (follows the Grab app, 2026-12-12)
- Text has eleven roles: screen title 26 bold, section title 20 bold, card or field title and button label 17 semibold, menu row 17 regular, body and secondary body 15 regular, label 12 semibold, caption 12 regular grey, error/success/warning 15 (sizes re-measured from 36 Grab screenshots on 2026-12-18, see docs/GRAB_STYLE_AUDIT.md). Default font Inter, headings bold; Thai falls back to the phone's Thai font. Size, weight and font family stay editable by the Master (Appearance > Text).
- Colours stay the admin-editable palette; only sizes, weights, radii and heights follow Grab.
- Boxes: cards white with a 1 px border, radius 16 and padding 16; big cards, sheets and heroes radius 24; main button 56 tall, pill, full width; small button 32; search bar 40; chip 36; list row about 52; tag radius 6; screen padding 16.
- A message alone (nothing yet, nothing near you) is plain grey 14 text, centred, never a heading or card.

## 18. Website admin themes (2026-12-12)
- The website (Master and franchise) has themes; each staff member picks one and it is saved to their own account. First themes: Grab (current look, default) and Sash (grey page, white cards with a soft shadow, small corners, IBM Plex Sans).
- A theme never changes the accent: the brand colour always comes from Appearance. Themes do not affect the phone apps.
- Where: Look and feel > Theme on the website (every staff member has it). Every colour of the picked theme (page, cards, lines, text, soft text, menu, menu links, top bar, success, danger, warning, info) can be changed there too and is saved per theme per person (migration 0041); the brand colour stays in Appearance. Saved to the person's account, so it follows them to any browser.
- Full rules: docs/WEB_ADMIN_STANDARD.md.

## 17. Language (follows Grab, 2026-12-12)
- Account menu has a Language row. It opens a Language page. On iPhone its App language row opens the phone's own Settings page for the app; the app opens in the language chosen there (English or Thai). On Android the Thai switch is on the page until per-app language is added.
- If the phone's language changed since the last start the phone wins; otherwise the person's saved choice; otherwise the phone's language.
- AI Translate: customers see vendor-typed text (shop names, service titles) in the app language. A switch on the Language page (default on) with the note that translations may not be perfect. Each text is translated once and kept; a person has a daily limit. Not yet: descriptions, chat, the vendor app.
- Choices (sort, price, day, time) are 36-tall pill chips; menu rows are 52 tall with 16 regular text.

## 19. Customer app Home follows Grab (Grab parity A, 2026-12-16)
Followed: Interface rule ("Layout and navigation follow Grab ... a home screen made of widgets"); Grab screenshot IMG_5757. Audit: docs/GRAB_AUDIT.md.
- Header: a slim brand-colour bar with four parts in one row: Scan button, the search field, Rewards button (the coins), Account button (the profile picture). No greeting. The white area starts straight under the bar (no overlap, no round corners). The vendor app Home keeps its greeting and rounded sheet.
- Services: two rows of five that swipe sideways, one dot per page. A big picture with no box, the name in 14 regular. Every category, then All. No section title.
- Shortcut cards: the Home widget Request now (website: Home widgets) now shows two cards side by side, Request now and Look Around. The wallet strip stays its own widget.
- A section title that has a link (Nearby, Recent orders, vendor Home) shows Grab's small round arrow button right after the title instead of "See all" text, in both apps.
- Near you (Grab parity B, IMG_5759): two columns of the closest Vendors, each a card with a photo, the name over two lines, stars and price, and the type with the distance.
- Notification prompt: a new Home widget (website: Home widgets, switched on by default, after Promos; migration 0053). A signed-in customer whose phone notifications are off sees a card with a Turn on button; it asks the phone for permission and saves the push token, or opens the app's page in the phone's Settings when the phone will not ask again.
- Floating Request now button: a round button at the bottom right above the tabs; the Home widget Request now switches it together with the two Shortcut cards.
- Look Around filters (Grab parity C1, IMG_5762 and IMG_5763): they open as a bottom sheet over the map with the groups in a list on the left (Categories, Radius, Show, Type, Price, Rating, Sort by) and the choices of the picked group on the right; Reset filters and Show results stay at the bottom. Same filters and same words as before. Choices stay slide toggles, chips and the radius slider (project rule 4), not Grab's round radio buttons.
- Search (Grab parity C2, IMG_5761): the Home search field opens a Search page: back arrow, a grey search field, Services as a sideways row, Popular searches as chips. Typing and pressing search opens Look Around on the vendors whose name or service contains the text (shown as a chip that clears it). Popular searches are the services with the most vendors near the person; searches are not recorded.
- Show on map (Grab parity C3, IMG_5764): Look Around has a third button that opens a sheet with three cards: All vendors, Favourites, Ordered before. The map and the list then show only those vendors (a guest is sent to Sign in for the last two).
- Activity (Grab parity E1, IMG_5770 and 5773): the Activity tab has a big title with a History button, a sideways row of cards (Coins with a link to Rewards, My requests), and Recent: the five latest orders (open ones first) with the shop's service picture, name, date, status and price; a finished order has a Rebook link that opens the shop's order screen. History opens Activity History: every order with a Chip per service the person has ordered from. Not built: coins earned on a row (no per-order coin data), a route or item summary instead of the shop name.
- Messages (Grab parity E2 and E3, IMG_5773 to 5775): the Messages tab has a big title, two pinned threads (Latest updates opens your notifications, Offers opens the promos the Master and Franchise already send), then every vendor chat, and a round New chat button that opens Look Around (a chat starts from a Vendor). No new table: notices are the existing notifications and offers are the Home promos. Notices are sent from the website (Master: Notices, Franchise: Franchise notices; at most 3 a day for each audience, in English and Thai), reach each customer as a notification, and a customer can delete one with Delete (migration 0057).
- Order and shop page (Grab parity E4 and E5): the order page shows a Booking ID with a Share button; the shop page has Share and More chips, and More opens "Here's what you can do" (Share with others, Follow this shop). Look Around has a sideways chip row (Available now, Verified only, Top rated, Lowest price) that switches the same filters as the Filters sheet. Vendor cards carry an Offer tag when the vendor has a usable coupon, and a shop's best sellers carry a Most popular tag (migration 0058). Services can carry a Service photo (migration 0059): it shows on the shop page, and a shop's best sellers that have a photo also show as Most popular picture cards; Favourites shows picture cards with the shop photo. While the vendor is on the way, the order page also shows a map with the vendor's live pin and the customer's own position joined by a straight line (the customer's position stays on the phone). A road route (patches 271-272, migration 0077) follows the roads once the Master switches Show road route on order page on for a Country and the Google key is set; otherwise the straight line stays.
- Account and Favourites (Grab parity E6 and E7, IMG_5781 to 5783): Account is grouped General, Support and More, and the Rewards row shows your coins. Favourites are grouped by service with a round arrow to Look Around. Account shows Coins and Level pills under the profile card. Not built: big pictures on Favourites, saved payment cards (Release 2).
- Rewards (Release 1.5 vouchers and Grab parity E8, IMG_5791 and 5792): two toggles, Catalogue (vendor vouchers priced in coins, claimed with coins, shown as a QR and a code) and Ways to earn (one card per active customer coin rule). The Vendor makes vouchers and redeems the code on the Vouchers screen (migration 0054, 0055). The Vendor redeems by scanning the QR with the camera (Vouchers, Scan with camera) or by typing the code. Coins only, no money moves.
- Offer tag on Vendor cards: shows "Offer · N% off" for a Vendor with a live discount (migration 0074); a Vendor with only a coupon keeps the plain "Offer" tag. Service badge (migration 0075) and the promo hero layout are built (Grab IMG_5757 and 5758): a Hero promo with a picture shows the picture, then its title with a round chevron and its text line, and the other promos sit in a sideways row of cards under it; a Hero with no picture, or a Home with no Hero, keeps the one-card carousel. Not built yet: Master-typed badge text such as "MEGA".

