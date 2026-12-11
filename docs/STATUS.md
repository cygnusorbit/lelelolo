# lelelolo — live status

Last updated: 2026-12-12
Current version: 0.0.9

Read together with docs/MASTER_PLAN.md (the full design). Update this file at the end of every
phase or work session. Build phases below (0-6) are build steps, not the marketing "Releases" in the plan.

## Current position
- Latest (2026-12-12): Phase 17, Grab-style Account, Settings, Safety Centre, Help Centre and Home (migration 0022, on TEST). Before it: Phase 16 (affiliate program, 0021), Phase 15 (coin value, rule conditions, badges, 0020) and Phase 14 (Grab-style design, 0019). All four unreleased.
- Phase 18 (2026-12-12): Request now rings nearby providers and booked slots send "leave now" and "running late" alerts (migration 0023, on TEST). Unreleased, together with Phases 14-17.
- Gaps: see "Release 1 gaps" below (audit 2026-12-11). Next build order: franchise brand and territory (Phase 19), vendor invitation campaigns and deep links (20), then 21-25 as listed there.
- Latest (2026-12-11, evening): Phase 14, Grab-style design with admin colours and home widgets (migration 0019, see its section). Unreleased; apply 0019 on TEST before trying the new apps.
- Build phases 0-6 are built (see table), plus 3b. Version 0.0.2 is released; everything since (Phases 3b, 5, 6) is unreleased and goes out as **0.0.3** on the next major push.
- Next: connect a real Supabase TEST project and run the whole flow on real phones (nothing has run outside the in-process test database), then payments and reviews.
- Run `npm install` after pulling: apps/web and expo-image-picker (customer app) add dependencies.
- Phase 4 decisions: payment is only recorded (cash, bank transfer or PromptPay, no gateway); a customer may chat before ordering; slots are 30 minutes, default service length 60 minutes. Orders can only be created through the database function place_order, which computes the price on the server.
- Latest work (2026-12-11): Phase 7, in-app Thai and English (see its section below). Earlier (2026-12-10): Phase 3b (shop sync), Phase 5 (Request now, tracking, photos), Phase 6 (website, rewards, affiliates). Patches 07-10 in .patch-backups.
- Push notifications (2026-12-11): migrations 0008 and 0009 are on the TEST project; send-push is deployed there; both apps register a token after sign-in (needs `npm install` and a native rebuild). The webhook and its Vault secret are set up on TEST (supabase/setup/push_webhook.sql) and an end-to-end check with a fake token passed. Real delivery needs a physical phone and, on iPhone, the paid Apple Developer Program (set ENABLE_PUSH=1).

## Build phases
| Phase | What | Status |
|---|---|---|
| 0 | Monorepo, design tokens, shared types and rules, slide toggle, empty apps | Done, tests pass |
| 1 | Supabase schema with row-level security, 27 security tests; PostGIS search functions (0002) | Schema done and tested; PostGIS file written but not run |
| 2 | Look Around: search, filters, live counts, sorting, clustering; Map and Grid screens (sample data) | Done; screens never run on a phone |
| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 3b | Vendor shop, category, offers and hours sync to Supabase (migration 0005); approval states; shop photo bucket | Built and tested (15 database tests, 12 API tests); screens never ran on a phone |
| 5 | Request now (offers, choose, widening radius), live tracking, proof/before/after photos, chat photos, idle-provider expiry (migration 0006) | Built and tested in the in-process database (22 tests); screens typecheck but never ran on a phone; foreground location only |
| 6 | Website (apps/web, Next.js): sign-in, franchise dashboard with provider approval, Master admin (franchises and staff, categories, rewards, fee plans, affiliates); migration 0007 | Built, builds and typechecks, 14 database tests; never opened against a live Supabase project |

## Known gaps (Phases 4-6)
- To try the apps against Supabase you still need a franchise row (not master) and the Master account created by SQL; categories 101-104 are seeded by migration 0005. Providers then create their shop in the app and franchise staff approve it on the website. The first Master profile must be inserted by SQL (role master); staff are then assigned on the website.
- Location sharing and Request now run only while the app is open (no background tracking, no push "ringing" for new requests: providers see requests by polling every 8 seconds). Background tracking needs expo-task-manager and a development build.
- ETA is a straight line at 25 km/h, not a route. Customers see distance and a rough time, not a map line.
- Idle providers are set offline by app.expire_idle_vendors, which is scheduled by pg_cron only if that extension exists in your project; otherwise schedule it (see migration 0006).
- Coins have a baht value once the Master sets one (Phase 15); order-done coins can be farmed by two accounts trading fake orders (daily caps and once-only rules limit it, no fraud checks yet).
- Affiliate commission is recorded by hand from the website (no payment system yet). Commission length in months and per-plan rates from the plan are not built: one rate per affiliate.
- No affiliate or customer-facing web pages yet; the apps do not yet show an "Enter a code" or "Become an affiliate" screen (the database functions exist: apply_affiliate, use_referral_code).
- The web admin has no vendor detail view (documents, photos, offers) when approving; it lists shop name, category and status only.
- No payment gateway or paid status; no expiry for unanswered requests; no cap on active orders.
- A vendor with no weekly hours cannot be booked for a time (an order with no time is still possible).
- Proof photos are now counted only from real uploads (Phase 5).
- Not stress-tested: two customers booking the same slot at the same moment (a database lock guards it, covered by a sequential test only).

## Not yet verified
Anything on a real phone, the new order functions and realtime chat against a live Supabase project, the PostGIS functions, the real SMS provider, any connection to a live Supabase project.

## Blockers / inputs still needed from the user
Keys for the Supabase TEST project, Google Maps and the SMS provider (go in .env, never production).

## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). Nothing driver-specific is built yet.
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.

## Known gaps in the setup (checked 2026-12-10)
- The repo is a normal git repository pushed to cygnusorbit/lelelolo (tags working-stable-v0.0.1 and -v0.0.2). Pushes are done from the user's own Terminal; update the readme.txt changelog first.
- Start Claude Code sessions in ~/Desktop/lelelolo (the repo root). The SessionStart hook only runs from there or from the three placeholder folders; CLAUDE.md alone loads from subfolders.

## Docs workflow
- Master copy: docs/MASTER_PLAN.md. claude.ai Project doc design/nearby-services-marketplace-design.md is a copy.
- Changelog lives in readme.txt and must be updated before every git push. Version 0.0.1 was released on 2026-12-10 (all earlier work is 0.0.0). Versions change ONLY on major pushes: `python3 scripts/update_version.py "message" X.Y.Z`. Small changes: `python3 scripts/update_version.py "message" --minor` (no bump, no tag; logged under "== Unreleased ==" until the next major push).

## Phase 5 (2026-12-11)
- Done: My requests list (customer), no duplicate screen titles, admin stats refresh and loading state, migration 0010 (search_path pinned, anon revoked on push-token functions; TEST advisor clean of search_path warnings).
- By design: vendor 'Minutes to arrive' is prefilled from distance at 25 km/h. Offer distance is a snapshot at offer time; order tracking distance is live.
- Open: PostGIS in public schema and spatial_ref_sys RLS (deferred, risky to move).

## Release 1 gaps (audit 2026-12-11, MASTER_PLAN checked item by item against migrations, app routes and website pages)
Not built or only partly built. Keep this list current: tick an item off here when it is built.

**Build order agreed so far (recommended):** 1 coin value (Phase 15, done), 2 affiliate program (Phase 16, done), 3 Grab-style Account/Settings and Home (Phase 17, done), 4 Request now ringing push (Phase 18, done), 5 franchise brand and territory (19), 6 vendor invite campaigns (20).

- **Coins and tokens:** DONE in Phase 15 (2026-12-11): coin value (`token_rates`, Master sets it, recorded on every reward), reward rule conditions (area, dates, minimum order, minimum rating, weekly cap, budget), badges. Left for Release 1.5 as the plan says: more token types (scope, expiry, caps), vouchers and free Pro days as rewards.
- **Affiliate program (Release 1.1):** DONE in Phase 16 (2026-12-12): apply and code screens in both apps, the affiliate's own web page with link and QR, commission per fee plan with months, refund window, monthly payouts with tax withheld and CSV, payout details, franchisee referrals, flags. Left for later: automatic payouts and the payment webhook that records commissions (with Stripe Billing, Release 1.1).
- **Account, Settings and Home (Grab):** DONE in Phase 17 (2026-12-12): profile edit (name, email, preferred payment), Saved Places, Favourites screen, Safety Centre (SOS with the Master's emergency numbers, emergency contacts, tips), Help Centre (questions, contact, message form), Settings with "Log out of all devices" and the app version, wallet strip and promo carousel on Home (admin widgets, promos set on the website), shop photos on Home cards, Request now from a saved place. Left: profile photo for customers, map pin-drop for a saved place (the place is set from where the phone is), saved-place alerts (listed under Customer alerts).
- **Franchise:** no territory polygon (no map routing of customers and providers); no brand fields (display name, logo, subdomain, LINE Official Account, message templates; only colours exist since Phase 14); no franchise earnings.
- **Vendor invitations:** no campaigns (CSV upload, SMS/LINE/email, schedule), no automatic follow-ups, no funnel tracking, no printable QR posters, no deep links.
- **Categories:** no required verification documents, disclaimer text or privacy level per category.
- **Vendors:** no shop logo or banner; no verification documents, so "verified" is always off; no earnings screen; Pro features not built (customer list, earnings reports, search boost, shop themes, shop stats); no founding-vendor badge.
- **Offers:** no photos, variants or "from" price shown on the map card (offers have type, title, price, stock, availability, section, duration, service location).
- **Look Around:** no price-range filter, rating filter, or services/products filter; pins are not profile photos.
- **Request now:** DONE in Phase 18: ringing push to providers in range, distances and widening times set by the Master. Left: no in-app ringtone while the app is open (it buzzes), no sound choice.
- **Tracking:** "leave now" and "running late" alerts for booked slots DONE in Phase 18. Still open: "I'm on my way" for a customer travelling to the provider, a directions button, and counting late warnings in the reliability score.
- **Chat:** no typing indicator, no read receipts shown (only unread counts), one photo per message.
- **Customer alerts:** saved-place alerts not built; favourite notifications (online, new offer, coupon) not built.
- **Beta:** no founding-member badges or rewards; no feedback button on every screen (feedback is in Settings); no analytics events (PostHog); beta data dashboard only partial (franchise stats, most wanted, reward cost report).
- **Platform basics:** no onboarding flow, no deep links, no legal pages (terms, privacy).
- **Release 1.1 (expected later):** Stripe Billing not started.

**Built and working (for comparison):** Look Around (map, grid, filters, live counts), shop front with sections, cart, coupons, favourites and public web page; ordering and time-slot booking with price lock; Request now with offers and widening radius; tracking; proof photos with GPS; completion code; reviews and ratings; reschedule, no-show strikes, disputes; rewards with XP, levels and holds; provider and handyman invites; most wanted; moderation; account deletion and data export; Thai and English; push; admin colours and home widgets.

## Phase 18 (2026-12-12): Request now rings nearby providers, booked-slot reminders
- Built: migration 0023 (`dispatch_settings`, `request_rings`, `slot_alerts`; functions `set_dispatch_settings`, `app.ring_vendors`, `app.sweep_dispatch`; `app.request_radius_m` now reads the settings). A new request rings every approved, online provider of the category inside the first distance (a push with a countdown time, no price, note or place); when the search widens, the newly reached providers are rung too, nobody twice. Accepted bookings: "time to leave soon" to the provider before the start, "running late" to the customer and provider when the provider has not tapped On my way after the start and grace. A new booked time starts the reminders again. The Master sets distances (default 3, 5, 10 km), widening times (120 and 240 seconds), the reminder lead (30 minutes) and the lateness grace (10 minutes) on the website page "Request now and reminders".
- Apps: the provider's phone buzzes when a new request appears on the Jobs screen; tapping a request push opens Jobs; on Android a "Job requests" channel rings with its own vibration. The customer's "searching within X km" text follows the Master's settings. The push sender (supabase/functions/send-push) gives a request push high priority, that channel and a time to live that ends with the request.
- Tests: 17 new database tests (settings, ringing, widening, no double ring, reminders, privacy), 19 new type tests, 3 API tests; the old Phase 8 outbox test now expects the ring.
- Needs by hand: run supabase/setup/dispatch_cron.sql in each project (the sweep needs pg_cron); deploy the changed send-push function (`supabase functions deploy send-push`); a real phone is needed to hear or feel a ring (not tried).
- Left: reminders and the sweep run once a minute, so a widening ring can be up to a minute late; the late warning is recorded (slot_alerts) but not yet part of the reliability score; "I'm on my way" for a customer and a directions button are still open; a provider who switched off order notifications is not rung by push.

## Phase 17 (2026-12-12): Grab-style Account, Settings, Safety Centre, Help Centre and Home
- Built: migration 0022 (`account_settings`, `saved_places`, `emergency_contacts`, `sos_alerts`, `home_promos`; profiles get `email` and `preferred_payment`; functions `update_my_profile`, `save_place`, `delete_place`, `save_emergency_contact`, `delete_emergency_contact`, `raise_sos`, `close_sos`, `set_account_settings`, `save_promo`, `delete_promo`, `my_home_promos`, `remove_all_my_push_tokens`; `export_my_data` includes the new tables; customer widgets `wallet` and `promos`).
- Apps: customer Account tab laid out like Grab (profile card with Edit profile; Favourites, Saved places, Payment methods; Rewards, My requests, Notifications, Affiliate program; Help Centre, Safety Centre, Settings). New screens: edit-profile, places, favourites, safety, help (provider app: edit-profile, safety, help, and a profile card on Account). Settings keeps notifications, privacy, blocked people and account deletion and adds "Log out of all devices" and the app version; questions and the message form moved to the Help Centre. Every order has a "Safety Centre and SOS" button (the SOS then names the order). Home: wallet strip (coins, value, level), promo carousel, shop photos on "Near you" cards. Request now can use a saved place; orders and requests start with the preferred payment method.
- Website: Master "Promos" (for everyone or one franchise) and "Safety and help" (police and ambulance numbers, support phone and email, list limits, SOS alerts with close and note); franchise "Franchise promos" and "Safety (SOS)". Home widgets lists the two new widgets.
- Decisions: the profile can no longer be written directly (only through update_my_profile), so the phone number stays the one used to sign in. Saved places and emergency contacts are visible only to their owner (not the Master). SOS records an alert and tells the franchise staff and the Master (notification centre); calling and texting happen on the phone and need the person to press them. Emergency numbers, support contact and list limits are settings (defaults 191, 1669, 20 places, 5 contacts). An SOS pressed again within 10 minutes updates the same alert.
- Fix: "Sign out" in the apps and on the website ended every session of the account (Supabase signs out everywhere unless told otherwise). It now ends only this phone or browser; "Log out of all devices" ends them all and removes every push token first.
- Tests: 13 new database tests (all 247 pass, signup test updated for the closed profile writes), 5 type tests, 3 API tests, 1 push test; typecheck of all 11 workspaces, website build and both app bundles pass in a scratch copy.
- Done on TEST: migration 0022 applied (settings row seeded with 191 and 1669; customer widget list now starts with wallet and has promos after services; signed-in users can no longer update profiles directly; guests cannot call raise_sos; our functions all pin their search_path).
- YOU: on the website set the support phone and email (Safety and help) if you want them shown in the Help Centre, and add promos (Promos).
- Not verified: nothing clicked through in the Simulator or a browser; calling, texting and sharing from SOS not tried on a real phone; the promo carousel swipe not tried on a device.

## Phase 16 (2026-12-12): the affiliate program
- Built: migration 0021 (`affiliate_settings`, `affiliate_plan_rates`, `affiliate_payouts`, `affiliate_payout_details`, `affiliate_flags`; referrals can name a franchise; commissions record plan, rate, approval time and payout; functions `set_affiliate_settings`, `set_my_payout_details`, `link_franchise_referral`, `record_commission` (now with an optional fee plan), `record_franchise_commission`, `create_affiliate_payouts`, `mark_affiliate_payout_paid`, `resolve_affiliate_flag`, `my_affiliate`, `my_referral_code`, `affiliate_code_ok`; `use_referral_code` raises a flag after too many sign-ups in a day).
- Apps: Account -> Affiliate program in both apps (apply, code, share, sign-ups, earnings with the refund window, monthly payouts, PromptPay or bank details with optional tax ID). A provider whose shop is not approved can enter the code they were given; the provider home links to it while setting up.
- Website: `/a/CODE` (public, Thai and English, says whether the code works), `/affiliate` (the affiliate's own page: link, copy, QR code to download, earnings, payouts), Master Affiliates page rebuilt (settings, commission per fee plan, approvals, franchise referrals, record payments by plan, monthly payouts with tax withheld and a CSV for the accountant, flags). Signed-in affiliates who are not staff land on `/affiliate`.
- Decisions: every number the plan leaves to the Master is a setting (refund window, tax %, minimum payout, website address, sign-ups per day before a flag; rate and months per fee plan); defaults are 14 days, 0% tax, no minimum, 10 sign-ups, no address (so no link or QR until it is set). A plan rate wins over the affiliate's own rate; its months count from the sign-up. Commission is approved automatically once the refund window has passed (when the Master or the affiliate looks, or when payouts are made); the Master can still approve early. The old "mark all approved as paid" button is gone: payouts go through monthly batches so tax withheld is recorded. Franchisees are linked to a code by the Master (franchises are created by the Master). Payout details are entered in the app only and never shown back to the affiliate.
- Tests: 8 new database tests (all 234 pass) including the updated 0007 commission test, 3 type tests, 3 API tests; typecheck, website build and both app bundles pass in a scratch copy.
- Done on TEST: migration 0021 applied (settings row seeded, guests can only check a code, the old function is gone, every function pins its search_path).
- YOU: `npm install` (the website now uses the qrcode package). Then set the website address on the Affiliates page when the site exists, and the tax withholding % your accountant gives you.
- Not verified: nothing clicked through in the Simulator or a browser; QR code scanning not tried on a phone; CSV not opened in Excel or Google Sheets (it is UTF-8 with a BOM so Thai names should show).

## Phase 15 (2026-12-11): coin value, reward rule conditions, badges
- Built: migration 0020 (`token_rates`, `badges`, `user_badges`; `set_coin_rate`, `cancel_coin_rate`; new reward rule columns `franchise_id`, `starts_at`, `ends_at`, `min_order_minor`, `min_rating`, `weekly_cap`, `budget_coins`, `badge_code`; `token_ledger.rule_id`; trigger `token_ledger_fiat_value`; `app.award`, `submit_review` and `my_progress` replaced).
- How it works: the Master sets "N coins = X baht" on the website (Rewards: Coins and their value), now or from a later moment; old values are kept and a value cannot start in the past. Every new reward records its baht value at that moment; rewards from before keep ฿0. The apps show "Worth about ฿..." under the coin balance once a value exists. A rule for one area wins over the rule for every area. Review rewards now name their order (needed for minimum rating; held review rewards now follow the order's disputes too). Badges: set up by the Master (English and Thai name, Ionicons icon), given once per person by a rule, shown on the Rewards screen.
- Decisions: coins are valued in baht only while Bangkok is the only market; order value for "minimum order" is locked price plus approved extras (what the customer pays); a rule must give coins, XP or a badge; more token types, coin expiry, vouchers and free Pro days as rewards stay in Release 1.5 as the plan says.
- Tests: 10 new database tests (all 226 pass); API and type tests updated for the new progress fields; whole suite, typecheck, website build and both app bundles pass in a scratch copy.
- Done on TEST: migration 0020 applied (existing 7 rules kept, value trigger in place, guests cannot set the value, every new function pins its search_path). No coin value set yet: set it on the website when you decide (the plan's example is 100 coins = ฿1).
- Not verified: the Rewards card with a value and badges was not seen in the Simulator; the Master Rewards page was not opened against TEST.

## Phase 14 (2026-12-11): Grab-style design, admin colours and home widgets
- Built: migration 0019 (`app_appearance`, `home_widgets`; functions `get_appearance`, `set_appearance`, `reset_appearance`, `get_home_widgets`, `set_home_widgets`, `reset_home_widgets`, `my_inbox`). Colours: one platform row plus one per white-label franchise; the table itself refuses colours that break the contrast rules (same rules as `CONTRAST_RULES` in packages/tokens, WCAG 2.1 AA).
- Apps: bottom tabs in `app/(tabs)` (customer: Home, Activity, Messages, Rewards, Account; provider: Home, Jobs, Orders, Messages, Account). Grab-style home: coloured header with greeting and search, then the widgets the admin switched on, in the admin's order. Look Around moved to `/look-around` (opened from search, service tiles, Near you and the map card). The menu that sat under My orders is now the Account tab; Activity lists orders by shop name with an empty state; Messages tab with unread counts and a tab badge. Old route files were renamed, not deleted; push-notification targets did not change.
- Theme: `ThemeProvider` (packages/ui) puts the saved colours in place before the first screen, then waits at most 1.5 s for the server's. A change found later is saved and shows at the next app start, so colours never change mid-use and navigation is never reset. Primary #1494B8. `primarySoft` (tiles, banners) and `primaryInk` (small text, chat bubbles, badges; 4.7:1 on white) are worked out from the primary.
- Website: Appearance and Home widgets (Master, platform); Franchise appearance and Franchise widgets (white-label franchises; the Master picks one). Colour picker plus hex per colour, live phone preview, the same contrast check as the database. Fix: `useLoad` now always runs the latest query (Order rules and Most wanted reloaded with the old franchise when the pick changed).
- Polish (from the hand-off note): standard empty-state card (`EmptyState`) on Notifications, My requests, provider Jobs and Reviews, Activity, Messages; button labels are bold (needed for white text on the brand colour); the only Modal (filters) already has its own safe area and Look Around now has a native header.
- Decisions: a shared palette filled in before the first draw instead of changing 46 files to a `useTheme()` hook; only white-label franchises get their own colours and widgets (as in the plan); the provider's online switch and setup steps are fixed, not widgets, so an admin cannot hide them; #1494B8 on white is 3.5:1 (enough for buttons, switches and large bold text, not small text), so small text uses the darker ink; Grab's layout and navigation are mirrored, not its logo, artwork or green; the website keeps the default colours (admin palette is for the apps).
- Tests: palette (6), widget lists and inbox rows (3), database (14: colours, widgets, inbox). The whole suite passes in a scratch copy; both apps bundle with Metro (`expo export`); the route trees were checked with expo-router's route builder; the website builds (`next build`).
- Done on TEST (2026-12-11): migration 0019 applied and checked (default colours, both widget lists, contrast maths equal to packages/tokens, guests cannot read the inbox or change colours; security advisor: only the intended public read of colours and widgets is new).
- Not verified: nothing was opened in the Simulator or a browser against Supabase; Thai layouts not seen (tab labels and stat cards wrap to two lines by design).
- YOU, after this lands: `npm install` (the apps now declare @expo/vector-icons and @lelelolo/discovery, both already installed; commit package-lock.json), then run docs/TEST_CHECKLIST.md "Phase 14" (0019 is already on TEST).
- Open: an icon column for categories (tile icons are picked from words in the category name today); dark mode; daily earnings on the provider home (orders have no done time yet).

## Phases 9-13 (2026-12-11, built together, goes out as one push)
- Migrations 0013 to 0018 are applied on the TEST project (0018 only pins the search path of app.level_for). Apply them in order before using the new apps.
- 9 platform basics (0013): notification prefs, notification list, feedback, blocking (chat only), content reports, data export, account deletion request, consents. Screens: Settings, Notifications, Safety in both apps.
- 10 order trust (0014): reschedule window, no-show report after a grace time, late-cancel and no-show strikes, reliability score view, franchise rules `reschedule_window_minutes`, `no_show_grace_minutes`, `late_cancel_minutes`.
- 11 shop front and cart (0015): shop description and address, sections, stock and availability, coupons, favourites, several items in one order with a fulfilment choice and a coupon, public page `apps/web/src/app/shop/[id]`. The cart is one order with several items; there is no saved cart between visits.
- 12 rewards and invites (0016, 0017): XP and levels (level = 1 + floor(sqrt(xp / 100))), held rewards (`hold_days` per rule), 20 rewards a day cap with a flag, disputes (open within 30 days of the order being created), invite codes (V... for providers, H... for handymen), unmet demand (service kind and a coarse 0.05 degree cell only, never a person), Master tools. Blocking affects chat only.
- 13 admin website: franchise pages Moderation, Most wanted, Order rules; Master Rewards page with XP, hold days and a cost report. The Overview dashboard (franchise_stats) was not extended.
- Decisions to copy into docs/MASTER_PLAN.md and the Project design doc: deletion is a request finished by an admin; the searcher's location is still never stored; reward holds are per rule; the 20-a-day cap is fixed in the database; the dispute window is 30 days from order creation (orders have no done timestamp).
- Not built (later): background tracking (needs a development build and a paid Apple account), Android build, deleting the sign-in account itself (needs the service key, never used here), legal text, shop logo and banner upload, QR codes and deep-link invites, onboarding, analytics events, a feedback button on every screen, missions and contests, automatic reminder follow-ups, "many accounts from one device" flag.
- Needs a manual check in the Simulator (docs/TEST_CHECKLIST.md, Phases 9-13): the screens typecheck and the shared logic and database rules are tested, but none of it was clicked through.

## Phase 8 (2026-12-11)
- Built so far (8b): migration 0012 `reviews`: tables `reviews`, `vendor_rating_stats`, `review_votes`, `review_reports`, `customer_ratings`, `review_tag_codes`; functions `submit_review`, `reply_to_review`, `set_review_helpful`, `report_review`, `resolve_review_report`, `set_review_status`, `rate_customer`, and the public list `vendor_reviews(vendor, sort, stars, with_photos, tag, limit, offset)`; public bucket `review-photos` (each customer writes only in their own folder). Apps never write review tables directly.
- Rules: only the customer of a done order, once per order; stars 1-5, text up to 2000, tags from `review_tag_codes` (Master can add), photos in the customer's own folder. Rating numbers are kept by a trigger from published reviews; the app shows an average only from 3 reviews (`MIN_REVIEWS_FOR_AVERAGE`). Reviewers appear by first name only. Reward rules use the actions `review_written`, `review_with_photo` (customer) and `review_5_star` (vendor); the Master sets the coins in the admin Rewards page (no rule, no coins).
- Done on TEST: migration 0012 applied. 14 new database tests plus the old 124 pass in the scratch database (138).
- Built (8c): `packages/types/src/reviews.ts` (rows, views, rating numbers, draft checks, topic and reason labels; `friendlyOrderError` knows the review errors), `packages/supabase/src/reviews.ts` (`createReviewsApi`: public list, stats, my review, submit with photo upload and clean-up, reply, helpful, report, rate customer), hooks `useVendorReviews` and `useShopReviews`, and `listingsFromRows` now takes the rating rows so the map cards and the Top rated sort use real numbers (the catalog still loads if ratings fail).
- Built (8d): shared parts in `packages/ui/src/ReviewViews.tsx` (StarRating, StarInput, ReviewSummary, ReviewCard, ReviewList, WriteReviewCard, RateCustomerCard; topics are slide toggles); `TextField` has an optional `multiline`. Customer app: `VendorReviews` at the bottom of the shop page (`order/[vendorId]`), `OrderReview` on a done order. Provider app: `reviews` screen (reply once, in public) and `RateCustomer` on a done order.
- Built (8e): website page `/franchise/reviews` (Reviews in the menu): open reports with Hide review or Keep, hidden reviews with Restore, and for the Master the topic list. English only, like the rest of the website.
- Decisions: review photos are public (they appear on the shop page); the shop can answer once and cannot edit the answer; a customer cannot edit a review after posting (not in the plan); new topics added by the Master show as plain words until a Thai and English label `tag.<code>` is added to the catalog.
- Not built: photo screening (needs the paid image service), push message for a new review, reviewer levels (Phase 12), AI summary (Release 2), editing a reply.
- Needs a manual check in the Simulator (see docs/TEST_CHECKLIST.md, Phase 8): the screens were type-checked and the shared logic is tested, but not yet clicked through.
- Not built: photo screening (needs the paid image service), push message for a new review, reviewer levels (Phase 12), AI summary (Release 2).
- YOU, when this goes to a real project: apply migration 0012 before using the new apps.

## Phase 7 (2026-12-11)
- Built: the customer and vendor apps run in Thai or English. `packages/i18n` holds the catalog (en.ts, th.ts: same keys or a type error), `useT()` for screens and `translate()` for shared code. The phone's language is the default; a slide toggle (vendor Shop profile, customer My orders) switches it and the choice is saved on the phone. The language also goes to the push token, so notifications follow it.
- Decisions: i18next core with a small React context instead of react-i18next (fewer dependencies, no extra native module); language from `Intl` instead of expo-localization; dates show Thai weekday and month names and no year yet (so the Buddhist-year question is not needed until a year is shown); the admin website stays English only for the beta; category names come from the database and stay as stored (no Thai names yet).
- Tests: catalog parity and placeholders, a Thai test for the shared logic, and a coverage test that fails when English text is typed into a screen. `npm run i18n:export` writes docs/i18n-review.csv (key, English, Thai) for a native Thai speaker; the Thai wording was written by Claude and has not been reviewed.
- YOU, after `git pull`: run `npm install` (new package packages/i18n, new dependency i18next; commit the changed package-lock.json), then rebuild nothing native (no native module was added); `bash scripts/dev-customer.sh` and `bash scripts/dev-vendor.sh` as usual.
- Open: Thai wording review; Thai names for categories (needs a database column); a language setting at first sign-in; web admin in Thai; nothing here has been seen on a phone yet.

## Phase 6 (2026-12-11)
- Built: Thai and English notification text chosen per phone (migration 0011, `send-push`), tap-to-open for both apps. Tests and typecheck pass.
- Done on TEST: migration 0011 applied and `send-push` redeployed (version 3). Round trip with a fake Thai token passed (HTTP 200, queue row removed, fake token removed). Waiting: a phone check of a real notification.
- Open: Thai wording review (see Phase 7).
- Done after Phase 6: sign-out button (customer My orders, vendor Shop profile) that removes this phone's push token first (`signOutWithPush` in packages/supabase/src/pushHook.ts). The vendor shop is set offline before signing out. Unit-tested; not yet tried on a phone. The vendor's saved shop draft stays on the phone after sign-out (the next sign-in replaces it from the server).
