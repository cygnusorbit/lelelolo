# lelelolo — live status

Last updated: 2026-12-11
Current version: 0.0.9

Read together with docs/MASTER_PLAN.md (the full design). Update this file at the end of every
phase or work session. Build phases below (0-6) are build steps, not the marketing "Releases" in the plan.

## Current position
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
- Coins have no money value yet; order-done coins can be farmed by two accounts trading fake orders (daily caps and once-only rules limit it, no fraud checks yet).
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

## Phases 9-13 (2026-12-11, built together, goes out as one push)
- Migrations 0013 to 0018 are applied on the TEST project (0018 only pins the search path of app.level_for). Apply them in order before using the new apps.
- 9 platform basics (0013): notification prefs, notification list, feedback, blocking (chat only), content reports, data export, account deletion request, consents. Screens: Settings, Notifications, Safety in both apps.
- 10 order trust (0014): reschedule window, no-show report after a grace time, late-cancel and no-show strikes, reliability score view, franchise rules `reschedule_window_minutes`, `no_show_grace_minutes`, `late_cancel_minutes`.
- 11 shop front and cart (0015): shop description and address, sections, stock and availability, coupons, favourites, several items in one order with a fulfilment choice and a coupon, public page `apps/web/src/app/shop/[id]`. The cart is one order with several items; there is no saved cart between visits.
- 12 rewards and invites (0016, 0017): XP and levels (level = 1 + floor(sqrt(xp / 100))), held rewards (`hold_days` per rule), 20 rewards a day cap with a flag, disputes (open within 30 days of the order being created), invite codes (V... for providers, H... for handymen), unmet demand (service kind and a coarse 0.05 degree cell only, never a person), Master tools. Blocking affects chat only.
- 13 admin website: franchise pages Moderation, Most wanted, Order rules; Master Rewards page with XP, hold days and a cost report. The Overview dashboard (franchise_stats) was not extended.
- Decisions to copy into docs/MASTER_PLAN.md and the Project design doc: deletion is a request finished by an admin; the searcher's location is still never stored; reward holds are per rule; the 20-a-day cap is fixed in the database; the dispute window is 30 days from order creation (orders have no done timestamp).
- Not built (Phase 14 and later): background tracking (needs a development build and a paid Apple account), Android build, deleting the sign-in account itself (needs the service key, never used here), legal text, shop logo and banner upload, QR codes and deep-link invites, onboarding, analytics events, a feedback button on every screen, missions and contests, automatic reminder follow-ups, "many accounts from one device" flag.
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
