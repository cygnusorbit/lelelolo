# Phone test checklist (Supabase TEST project)

Setup: Supabase TEST project with PostGIS, `supabase/setup/all_migrations.sql` run, `supabase/seed/test_seed.sql` run.
Auth > Providers > Phone enabled, and Test phone numbers set, for example `66811111111=111111,66822222222=222222,66833333333=333333`
(master / vendor / customer). Put the project URL and anon key in `.env` for each app and in `apps/web/.env.local`.

Mark each step PASS or FAIL. For a FAIL, copy the exact error text or take a screenshot.

## A. Master and website (browser)
1. [ ] `/login` sign in with the master test number and code. (Then run the "make yourself master" SQL and reload.)
2. [ ] `/admin/categories`: Plumbing and Electrician show "Request now" switched on.
3. [ ] `/admin/rewards`: set up Coins, add a rule for `order_done` for customer and vendor.
4. [ ] `/admin/franchises`: the Bangkok franchise is listed.

## B. Vendor app (iPhone)
5. [ ] Sign in with the vendor test number and code.
6. [ ] Fill shop name, a profile photo, one category (Plumbing), one offer with a price, weekly hours.
7. [ ] "Send for approval" shows the status Pending.
8. [ ] Website `/admin` (or `/franchise`): approve the vendor. The app shows Approved within a minute.
9. [ ] Switch Online on (toggle).

## C. Customer app (Simulator)
10. [ ] Sign in with the customer test number and code.
11. [ ] Look Around shows the vendor (Map and Grid).
12. [ ] Open the shop, place an order. The price equals the offer price.
13. [ ] Vendor app: the order appears; accept it.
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
