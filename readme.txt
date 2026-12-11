LELELOLO - nearby services marketplace
======================================
Version: 0.0.9
Design doc: docs/MASTER_PLAN.md (master copy; the claude.ai Project doc design/nearby-services-marketplace-design.md is a synced copy)
Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer + vendor apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

LAYOUT
  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor/partner app, driver mode lives here later (Expo Router)
  apps/web           Website (Next.js): sign-in, franchise dashboard, Master admin (needs apps/web/.env.local)
  packages/tokens    Design tokens (colours, spacing, fonts). Never hard-code these elsewhere.
  packages/types     Zod schemas + pure business rules (order state machine, privacy rounding, availability, rewards)
  packages/ui        Shared components (ToggleSwitch replaces check marks everywhere, Button)
  packages/vendor-core Vendor rules: phone, money, schedule, publish checks, shop state reducer
  packages/supabase  Supabase client factory and phone-code sign-in (needs your TEST project keys in .env)
  packages/discovery Look Around logic: search, filters, category counts, sorting, pin clustering
  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations. 0002 needs PostGIS (not covered by automated tests)

SETUP
  Needs Node 22 for Expo and pod install (Node 26 fails with "fetch failed"). With Homebrew: brew install node@22, then in each Terminal window:
    export PATH="$(brew --prefix node@22)/bin:$PATH"
  cp .env.example .env     (fill the TEST Supabase project values, never production)
  npm install
  npm run typecheck
  npm test
  npm --workspace @lelelolo/customer run dev
  npm --workspace @lelelolo/web run dev        (website; copy apps/web/.env.example to apps/web/.env.local first)

TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations 0001 to 0007 in order (0002 needs PostGIS).
  2. Insert one franchise (is_master false, for example "Bangkok") and, after signing in once with your phone, set your own profile to role 'master' in the SQL editor.
  3. On the website: Franchises and staff -> add franchise staff; Categories -> check "Request now" on urgent services; Rewards -> Set up coins, then add rules.
  4. In the vendor app: fill the shop and press "Send for approval"; approve it on the website (franchise dashboard).
  5. Idle providers are set offline by function app.expire_idle_vendors(minutes). Migration 0006 schedules it with pg_cron if the extension exists; otherwise schedule it yourself (every minute, for example 20).

RULES
  - Toggle-slide buttons, not check marks.
  - No colours/spacing/fonts outside packages/tokens.
  - Update this changelog BEFORE every git push.

CHANGELOG
  == Unreleased (goes into the next major push) ==
  2026-12-11  Fix: the shared Screen added a status-bar gap even under a navigation header, so pages such as Sign in had a double top margin. Screen now clears the status bar only when told (safeTop, used by Look Around, which has no header). The Look Around filters panel is a Modal and had no safe area at all (its first label sat under the clock); it now has its own safe-area provider.
  2026-12-11  Fix (found by running the customer app in the Simulator): the order screen showed a card titled "Completion confirmed" asking for a code and a "Job done" button on an order that was already done and never confirmed. The card is now titled "Confirm the job is done" until confirmed and is hidden on a finished order with nothing left to confirm.
  2026-12-11  Notifications: the empty state is now a proper card with a short explanation instead of one tiny grey line. The translation library no longer logs a warning about plural support on every start (the catalog has no plural messages, so it uses the v3 resolver).
  2026-12-11  Fix top margin and found-in-Simulator UI bugs: completion card, empty notifications, i18n warning
  2026-12-11  UI fixes and db-tests typecheck fix
  2026-12-11  Phase 14, Grab-style design (migration 0019): both apps get bottom tabs (customer: Home, Activity, Messages, Rewards, Account; provider: Home, Jobs, Orders, Messages, Account) and a Grab-style home screen (blue header with greeting and search, service tiles, Request now, invite banner, providers near you, map card, coins, recent orders; provider: online switch, jobs, requests, coming up, rating, coins). Activity shows orders by shop name; the menu under My orders moved to Account; new Messages inbox with unread counts.
  2026-12-11  Admin colours and widgets: the Master sets the app colours (primary #1494B8 by default) and which home widgets show, in which order, on the website (Appearance, Home widgets); white-label franchises can set their own. The database refuses colours that make text hard to read. Phones apply colours before the first screen and pick up changes at the next start.
  2026-12-11  Fix: website pages with a franchise picker (Order rules, Most wanted) reloaded the previously picked franchise. Polish: standard empty-state cards, bold button labels.
  2026-12-11  Phase 14: Grab-style design, admin colours and home widgets
  2026-12-11  Phase 15, coin value and reward rules (migration 0020): the Master sets what coins are worth in baht (now or from a later date, history kept); every new reward records its baht value; the apps show "Worth about ฿..." under the coin balance. Reward rules can be limited to one area, a date range, a minimum order value or review rating, a weekly cap and a total coin budget, and can give a badge. Badges (English and Thai names, icon) are set up by the Master and show on the Rewards screen.
  2026-12-11  Docs: Release 1 gap audit in docs/STATUS.md (what MASTER_PLAN asks for that is not built yet) with the build order.
  2026-12-11  Phases 14-15: Grab-style design, admin colours and widgets, coin value, reward rules and badges
  2026-12-12  Phase 16, the affiliate program (migration 0021): apply for a code and see sign-ups, earnings and payouts in both apps (Account, Affiliate program); new providers enter the code they were given before approval. The affiliate's own web page has the link and a QR code to download; /a/CODE is a public page for the code. The Master sets the refund window, tax withheld, minimum payout and a commission rate and length per fee plan, links new franchisees to a code, records payments by plan, makes monthly payouts with tax withheld (CSV for the accountant) and sees flags when one code brings in many sign-ups in a day. The website now needs the qrcode package (npm install).
  2026-12-12  Phase 17, Grab-style Account and Safety (migration 0022): the Account tab has a profile card (edit name, email and preferred payment), Favourites, Saved places (Home, Work and others, usable for Request now), Payment methods, Help Centre (questions, contact, message form) and Safety Centre (SOS that alerts the team, calls the police or ambulance number the Master sets, texts emergency contacts, and safety tips; also on every order). Settings adds "Log out of all devices" and the app version. Home gets a wallet strip (coins, value, level), a promo carousel set on the website (Promos) and shop photos on the Near you cards. Website: Promos and Safety and help (emergency numbers, support contact, SOS alerts) for the Master; Promos and Safety (SOS) for franchises.
  2026-12-12  Fix: "Sign out" in the apps and on the website signed the person out everywhere (the Supabase default); it now signs out only this phone or browser. The profile can no longer be changed directly, so the phone number stays the one used to sign in.
  2026-12-12  Phase 18: Request now rings the online providers in range with a push (admin sets the search distances and widening times on the new website page Request now and reminders, migration 0023); a provider's phone buzzes when a new request appears; the customer's searching distance follows the admin settings. Booked jobs send a leave-soon reminder to the provider and a running-late warning to the customer and provider. The push sender gives request pushes high priority and a time to live.
  2026-12-12  Phases 14-18: Grab-style design, admin colours and widgets, coins, affiliates, Account, Safety Centre, Help Centre, promos, ringing Request now and slot reminders
  == 0.0.9 (released 2026-12-11) ==
  2026-12-11  Phase 9, platform basics (migration 0013): notification settings (orders, chat, alerts, promotions), an in-app notification list with read marks, "send feedback" and "report a problem", block a person (chat only), report content with a moderation queue, a data export, an account deletion request (the shop is hidden at once; a person finishes it), and consent records. Settings, Notifications and Safety screens in both apps. 18 new database tests.
  2026-12-11  Phase 10, order trust (migration 0014): the customer can reschedule within the franchise rule, the provider can report a late customer, the customer can report a no-show after a grace time, late cancels and no-shows give the provider a strike that lowers a reliability score (the franchise can remove a strike), and a "check my order" card in both apps. 18 new database tests.
  2026-12-11  Phase 11, provider shop front and cart (migration 0015): shop description, address or "comes to you", sections that group services, stock and "sold out" or "not today" switches, coupons, an order with several items plus pickup or at-my-place and a coupon code (price still worked out by the database), follow a shop, and a public web page for a shop (/shop/<id>, no sign-in). Shop front screen in the provider app; the customer order screen shows sections, sold-out items, the fulfilment choice and the coupon field. 16 new database tests.
  2026-12-11  Phase 12, rewards and invites (migrations 0016, 0017, 0018): levels and XP, rewards that can be held for a number of days after a finished order and are released when no dispute is open, an automatic limit of 20 rewards a day with a flag for the franchise, order disputes (30 days from the order), invite codes for providers and "invite a handyman" for customers (5 a day, 30 in total, rewards after the invited provider finishes a first job), a rewards screen with a pop-up for new rewards in both apps, and "most wanted" demand logging (service kind only, no person and no place). Master tools: reverse a reward, resolve a flag, a cost report. Deletion requests can be finished by the Master. 15 new database tests.
  2026-12-11  Phase 13, admin website: new franchise pages Moderation (reported content, feedback and support, disputes with "rewards stand" or "take rewards back", reward flags and, for the Master, account deletion requests), Most wanted services, and Order rules (reschedule, no-show and late-cancel minutes per franchise, plus strikes with Remove). The Master Rewards page now lists every reward action, takes XP and hold days, and shows what rewards cost in the last 30 days.
  2026-12-11  Not built yet (needs outside accounts or devices, or was left out on purpose): background tracking, an Android build, removing the sign-in account itself (needs the service key; the Master finishes deletions by hand), legal text, shop logo and banner upload, QR code posters and deep-link invites, onboarding screens, analytics events, a feedback button on every screen, and missions and contests.
  2026-12-11  Phases 9-13: platform basics, order trust, shop front, rewards and invites, admin pages
  == 0.0.8 (released 2026-12-11) ==
  2026-12-11  Reviews and ratings in the database (migration 0012): a review only after a finished order (stars, text, up to 5 tags, up to 4 photos), a public shop reply, helpful votes, reports with a moderation queue for the Master and franchise staff, private vendor ratings of customers, rating numbers per shop (average, stars, tag counts) and a public review list with sort and filters that shows first names only. Coins follow the Master's reward rules. 14 new database tests (138 in total).
  2026-12-11  Customer app: the shop page now shows the review profile (average, a bar per star count, the topics people mention) with sorting (relevant, newest, highest, lowest) and filters (stars, only with photos, topic), "Helpful" and "Report" buttons, and the shop's public reply. After a finished order the customer can write a review (stars, text, up to 5 topics as slide toggles, up to 4 photos); the written review and the shop's reply are shown afterwards. "Top rated" now sorts by the real average (shown from 3 reviews).
  2026-12-11  Provider app: a Reviews screen lists the shop's reviews and lets the shop answer each one once, in public; after a finished order the provider can rate the customer privately (only the provider and the admins can read it).
  2026-12-11  Website: new Reviews page (franchise staff and Master): queue of reported reviews (hide or keep), hidden reviews with Restore, and for the Master the list of review topics (add, switch on or off). The apps show everything in Thai and English; new shared code has tests (reviews client, rating numbers, error wording, discovery ratings).
  2026-12-11  Phase 8: reviews and ratings
  == 0.0.7 (released 2026-12-11) ==
  2026-12-11  Sign-out button in both apps (customer My orders, vendor Shop profile; asks first). It removes this phone's push token before signing out, never waits more than 5 seconds for that, and the vendor shop goes offline first. 7 new tests.
  2026-12-11  Sign-out button that removes the push token
  == 0.0.6 (released 2026-12-11) ==
  2026-12-11  New package packages/i18n (i18next core plus a small React context): the apps now run in Thai or English. The language starts from the phone's setting, can be switched with a slide toggle (vendor Shop profile, customer My orders) and is saved on the phone. Missing Thai text is a type error.
  2026-12-11  Shared wording moved to the catalog (397 messages in packages/i18n/src/messages): order, payment and photo labels, server error messages, request and booking text, validation messages, weekday and month names, distance and time-ago formats. Tests keep English as the default.
  2026-12-11  All customer and vendor screens, the shared UI (order rows and detail, tracking card, chat, phone sign-in, confirm dialog), the Look Around filters, cards and map, and every screen title use the catalog. The admin website stays English only for the beta.
  2026-12-11  Tests: a coverage test fails when English text is typed into a screen, a Thai test for the shared logic, the catalog parity test; the profile photo upload now reuses MAX_PHOTO_BYTES. npm run i18n:export writes docs/i18n-review.csv for a Thai speaker to check the wording.
  2026-12-11  Phase 7: Thai and English in both apps
  == 0.0.5 (released 2026-12-11) ==
  2026-12-10  docs/TEST_CHECKLIST.md: steps 1, 2 and 4-13 marked PASS from a Simulator run on the TEST project (vendor setup and approval, Look Around, order at the locked price, vendor accepts); results and known issues recorded at the end of the file.
  2026-12-10  Record test results: checklist steps 1-13 pass in the Simulator
  2026-12-10  Fix: the chat Photo button stuck on "Sending..." when the device has no camera (for example the Simulator). choosePhoto now falls back to the photo library if the camera fails to open, ChatThread and the vendor order photo flow always reset their busy flags (try/finally), and the person sees a short error instead.
  2026-12-10  Fix photo and chat failures without a camera
  2026-12-10  Fix: the Look Around title was hidden under the status bar and notch. Screen in packages/ui now wraps its content in a top-edge SafeAreaView, and react-native-safe-area-context is declared as a peer dependency of packages/ui.
  2026-12-10  Fix: a map that fails to start no longer blanks the customer app. MapBoundary shows the error with a Show grid instead button and logs it. The cause of the one-off bubblingEventTypes crash (react-native-maps marker in Expo Go) is not confirmed; it did not repeat after a clean restart.
  2026-12-10  Fix: the back button on customer screens read "index"; the Look Around route now has the title Look Around.
  2026-12-10  docs/TEST_CHECKLIST.md: steps 3 and 15-23 PASS and step 14 partial (Simulator plus database-level vendor actions), with the issues found.
  2026-12-10  docs/MASTER_PLAN.md (the Project doc design/nearby-services-marketplace-design.md): new section Development environment and dependency pins (Node 22, Expo SDK 52 pins and overrides), test results, and what is still not verified.
  2026-12-10  Push notifications groundwork: migration 0008 adds device_push_tokens plus register_push_token and unregister_push_token (own rows only, Expo token format checked); 3 new database tests (113 pass). The Expo client code and the sender Edge Function are not built yet.
  2026-12-10  Real-device setup: eas.json in both apps (development, development-simulator, preview, production), scripts/dev-vendor.sh (vendor Metro on 8081) and scripts/dev-customer.sh (native dev build), and docs/RELEASE_RUNBOOK.md (iPhone, EAS, TestFlight, push, Release 1.1 billing).
  2026-12-10  Push client helper createPushApi (packages/supabase/src/push.ts, 4 tests) and the sender Edge Function supabase/functions/send-push; the apps do not call them yet because expo-notifications is not installed.
  2026-12-10  docs/TEST_CHECKLIST.md: steps 14, 16 and 18-20 re-checked in the real vendor app in the Simulator (offer, On my way, Arrived, proof photo, Done, chat photo) and all pass; the customer-side actions were run in the database.
  2026-12-10  Safe area, back title, push tokens and helper, vendor app re-check; EAS and dev scripts; docs updated
  2026-12-11  Push notifications, server side: migration 0009 adds push_outbox (not readable by the apps) and triggers that queue a short notification for new orders, order status changes, chat messages and new offers (no chat text, prices or locations inside); 5 new database tests (118 pass); applied to the TEST project; send-push now accepts the database webhook body and is deployed to TEST.
  2026-12-11  Push notifications, app side: expo-notifications and expo-device added to both apps, PushRegistration saves the token after sign-in (usePushRegistration and registerForPush in packages/supabase, 3 tests), app.config.js adds the notification plugin only when ENABLE_PUSH=1 so free-Apple-account builds still sign; supabase/setup/all_migrations.sql rebuilt (now includes 0008 and 0009); docs/RELEASE_RUNBOOK.md section 4 updated.
  2026-12-11  Push queue, hook and app wiring; EAS secret steps documented
  2026-12-11  Push webhook without a typed secret: supabase/setup/push_webhook.sql (pg_net, a Vault-generated secret, get_push_secret for the function only, trigger on push_outbox) applied to TEST; send-push checks the secret from Vault and deletes each sent queue row. End-to-end test on TEST passed (queued row, function HTTP 200, dead fake token removed, queue empty). Runbook and STATUS updated.
  2026-12-11  scripts/dev-vendor-build.sh: builds and runs the vendor native dev build (the vendor app had only a Metro script); needed once so the new push modules are in the vendor build.
  2026-12-11  Push webhook set up on TEST through Vault; queue cleans itself; vendor build script
  2026-12-11  Customer: My requests list; Screen no longer repeats the header title
  2026-12-11  Web admin: stats refresh after Approve/Reject; tables show Loading instead of empty flash
  2026-12-11  Database 0010: pinned function search_path; anon can no longer execute push-token functions
  2026-12-11  Phase 5 fixes: My requests, no duplicate titles, admin refresh, function search_path
  2026-12-11  Notifications: Thai or English text chosen per phone (migration 0011, send-push)
  2026-12-11  Notifications: tapping one opens its chat, order or request in both apps
  2026-12-11  Phase 6: Thai notification text and tap-to-open
  == 0.0.4 (released 2026-12-10) ==
  2026-12-10  Test setup: scripts/build-supabase-setup.sh builds supabase/setup/*.sql from the migrations; supabase/seed/test_seed.sql seeds the Bangkok franchise and first categories; docs/TEST_CHECKLIST.md is the 23-step walk-through for real devices (TEST Supabase project only).
  2026-12-10  Website dev and start now use port 3001 (3000 is taken by another project).
  2026-12-10  Expo SDK 52 install fixes: the root package.json now hoists expo-router and pins react-native-reanimated ~3.16.1, react-native-screens ~4.4.0, react-native-safe-area-context 4.12.0 and the @react-navigation packages (core 7.13.6, native 7.1.25, routers 7.5.2, elements 2.9.2, native-stack 7.8.6, bottom-tabs 7.8.12). Without the pins npm installs the newest peers, which need a newer React Native (errors seen: EXPO_ROUTER_APP_ROOT, Reanimated ERESOLVE, missing query-string, Unknown prop type in react-native-screens).
  2026-12-10  Customer app now declares zod (it was imported but missing). Both apps declare react-native-screens, react-native-safe-area-context, expo-linking and expo-constants at SDK 52 versions; expo-linking has native code, and without it the vendor dev build failed with Cannot find native module ExpoLinking.
  2026-12-10  .gitignore now ignores apps/*/ios and apps/*/android (generated by expo run:ios; regenerate, never commit).
  2026-12-10  Test setup on real devices: dependency pins, port 3001, expo-linking, Node 22 notes
  == 0.0.3 (released 2026-12-10) ==
  2026-12-10  Phase 3b: vendor shop, category, offers and weekly hours sync to Supabase (migration 0005): approval states, one-call save, shop photo bucket, first categories seeded; vendor app autosaves and shows approval.
  2026-12-10  Phase 5: Request now (offers with price and arrival time, radius widens, 10 minute expiry), live tracking between "On my way" and "Arrived", proof/before/after order photos counted by the database, chat photos, idle-provider expiry (migration 0006); customer and vendor screens; 22 more database tests.
  2026-12-10  Phase 6: website apps/web (sign-in, franchise dashboard with provider approval, Master admin for franchises and staff, categories, reward rules, fee plans, affiliates); migration 0007 (coin rewards, affiliates with approval, pending/approved/paid commissions, dashboard numbers); 14 more database tests.
  2026-12-10  Fixes found in review: live categories now keep the Request now flag; camera cancel no longer opens the gallery; vendor app.json now declares the location plugin; one shared money parser in packages/types.
  2026-12-10  Phase 3b, 5, 6: shop sync, Request now, tracking, photos, website
  == 0.0.2 (released 2026-12-10) ==
  2026-12-10  Phase 4: orders with server-computed locked price, time-slot booking (no double booking), extra charges the customer approves, chat; customer and vendor order screens; phone sign-in for both apps; sign-up profile trigger; tenant-isolation hardening (migrations 0003, 0004); 59 database security tests.
  2026-12-10  add minor push mode and release rules
  2026-12-10  Phase 4: orders, booking, price lock, chat
  == 0.0.1 (released 2026-12-10) ==
  2026-12-10  Version numbering started: the next push is 0.0.1; everything before it is 0.0.0.
  2026-12-10  lelelolo is Born
  == 0.0.0 (everything before the first push) ==
  2026-12-10  Phase 0: monorepo skeleton, tokens, types (order rules, privacy rounding, availability, rewards), ui ToggleSwitch, empty customer and vendor Expo apps.
  2026-12-10  Phase 1: Supabase schema 0001 with row-level security; 0002 PostGIS search (unverified); 27 security tests.
  2026-12-10  Phase 2: packages/discovery (search, filters, live category counts, sorting, clustering, min-reviews rule); customer Look Around screen with Map/Grid, slide-toggle filters, bottom card (seed data).
  2026-12-10  Phase 3: packages/vendor-core (phone to E.164, baht entry, weekly schedule, publish checks, approval/online/auto-offline reducer), packages/supabase (phone code sign-in, config), vendor app screens (sign-in, profile with required photo, catalog, weekly hours, online toggle). Size tokens added; no raw sizes in screens.
  2026-12-10  Session memory system: CLAUDE.md (rules + imports of docs/STATUS.md and docs/MASTER_PLAN.md), SessionStart hook (.claude/hooks/session-start.sh), scripts/check-docs.py (npm run docs:check), pointer CLAUDE.md files in the three placeholder folders.
  2026-12-10  Docs sync: docs/MASTER_PLAN.md uploaded to the claude.ai Project doc and marked synced (docs/.master-plan.synced); docs/STATUS.md known-gaps updated (no local .git yet, GitHub repo is empty, start sessions in the repo root).
  2026-12-10  Version 0.0.1 shown in readme.txt (all package.json and app.json files already use 0.0.1; 0.0.01 is not valid semver).
