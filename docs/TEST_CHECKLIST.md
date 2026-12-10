# Phone test checklist (Supabase TEST project)

Setup: Supabase TEST project with PostGIS, `supabase/setup/all_migrations.sql` run, `supabase/seed/test_seed.sql` run.
Auth > Providers > Phone enabled, and Test phone numbers set, for example `66811111111=111111,66822222222=222222,66833333333=333333`
(master / vendor / customer). Put the project URL and anon key in `.env` for each app and in `apps/web/.env.local`.

Mark each step PASS or FAIL. For a FAIL, copy the exact error text or take a screenshot.

## A. Master and website (browser)
1. [x] PASS: `/login` sign in with the master test number and code. (Then run the "make yourself master" SQL and reload.)
2. [x] PASS: `/admin/categories`: Plumbing and Electrician show "Request now" switched on.
3. [ ] `/admin/rewards`: set up Coins, add a rule for `order_done` for customer and vendor.
4. [x] PASS: `/admin/franchises`: the Bangkok franchise is listed.

## B. Vendor app (iPhone)
5. [x] PASS: Sign in with the vendor test number and code.
6. [x] PASS: Fill shop name, a profile photo, one category (Plumbing), one offer with a price, weekly hours.
7. [x] PASS: "Send for approval" shows the status Pending.
8. [x] PASS: Website `/admin` (or `/franchise`): approve the vendor. The app shows Approved within a minute.
9. [x] PASS: Switch Online on (toggle).

## C. Customer app (Simulator)
10. [x] PASS: Sign in with the customer test number and code.
11. [x] PASS: Look Around shows the vendor (Map and Grid).
12. [x] PASS: Open the shop, place an order. The price equals the offer price.
13. [x] PASS: Vendor app: the order appears; accept it.
14. [ ] Chat both ways; send a photo from each side.

## D. Request now
15. [ ] Customer: Request now > Plumbing > budget > send.
16. [ ] Vendor: Requests near me shows it with a rounded area only and a countdown; send an offer (price, minutes).
17. [ ] Customer sees the offer and chooses it; an accepted order is created at that price.

## E. Tracking, photos, done
18. [ ] Vendor: On my way. Customer sees the vendor pin and an arrival time.
19. [ ] Vendor: Arrived. Pin disappears on the customer's side.
20. [ ] Vendor: add a proof photo. Done is refused before the photo and allowed after it.
21. [ ] Both users receive coins (check the website rewards or the database ledger).

## F. Idle and safety
22. [ ] Leave the vendor app closed for the idle limit: the vendor goes offline.
23. [ ] The customer never sees the vendor's live location outside On my way to Arrived.

## Results so far (iOS Simulator, TEST project, 2026-12-10)
- PASS steps 1, 2, 4-13. Step 3 (rewards setup) and steps 14-23 are still open.
- Order check: price locked at 35000 minor units (THB 350), no location stored when "Share my location" is off, booked 10:00 Bangkok = 03:00 UTC.
- Known UI issue: the customer "Look Around" title is overlapped by the status bar (safe area missing).
- Not yet seen: the vendor pin on the Look Around map (the grid shows the vendor).
- Both apps share one Simulator: customer in Expo Go (Metro 8082), vendor as a dev build (Metro 8081). The Simulator GPS must be set to Bangkok (Features > Location > Custom Location).
