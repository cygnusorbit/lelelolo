# Phone test checklist (Supabase TEST project)

Setup: Supabase TEST project with PostGIS, `supabase/setup/all_migrations.sql` run, `supabase/seed/test_seed.sql` run.
Auth > Providers > Phone enabled, and Test phone numbers set, for example `66811111111=111111,66822222222=222222,66833333333=333333`
(master / vendor / customer). Put the project URL and anon key in `.env` for each app and in `apps/web/.env.local`.

Mark each step PASS or FAIL. For a FAIL, copy the exact error text or take a screenshot.

## A. Master and website (browser)
1. [x] PASS: `/login` sign in with the master test number and code. (Then run the "make yourself master" SQL and reload.)
2. [x] PASS: `/admin/categories`: Plumbing and Electrician show "Request now" switched on.
3. [x] PASS (done with SQL, the website page returned 500 until .next is cleared): `/admin/rewards`: set up Coins, add a rule for `order_done` for customer and vendor.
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
14. [ ] PARTIAL: customer text and photo sent and stored; vendor text sent earlier; the vendor app was not run, so the vendor receiving the photo and sending one are not seen.

## D. Request now
15. [x] PASS: Customer: Request now > Plumbing > budget > send.
16. [x] PASS (vendor actions were run in the database as the vendor, see Results): Vendor: Requests near me shows it with a rounded area only and a countdown; send an offer (price, minutes). The customer saw the offer appear live.
17. [x] PASS: Customer sees the offer and chooses it; an accepted order is created at that price.

## E. Tracking, photos, done
18. [x] PASS (vendor actions were run in the database as the vendor, see Results): Vendor: On my way. Customer sees the vendor pin and an arrival time. The order screen shows a live distance and minutes as text, not a map pin.
19. [x] PASS: Vendor: Arrived. Pin disappears on the customer's side.
20. [x] PASS (database level; the proof photo row has no image file, so the customer sees a grey placeholder): Vendor: add a proof photo. Done is refused before the photo and allowed after it.
21. [x] PASS (customer +10, vendor +20): Both users receive coins (check the website rewards or the database ledger).

## F. Idle and safety
22. [x] PASS (app.expire_idle_vendors, 15 minutes): Leave the vendor app closed for the idle limit: the vendor goes offline.
23. [x] PASS (customer sees 0 live rows outside On my way and 0 providers while the vendor is offline): The customer never sees the vendor's live location outside On my way to Arrived.

## Results so far (iOS Simulator, TEST project, 2026-12-10)
- PASS steps 1-13 and 15-23. Step 14 is partial (vendor side of the chat photo not seen).
- Order check: price locked at 35000 minor units (THB 350), no location stored when "Share my location" is off, booked 10:00 Bangkok = 03:00 UTC.
- Fixed: the customer "Look Around" title was overlapped by the status bar (Screen now uses a top SafeAreaView); checked in the Simulator.
- Seen: the vendor pin (S) on the Look Around map, after a clean restart of the Simulator and Expo Go.
- Both apps share one Simulator: customer in Expo Go (Metro 8082), vendor as a dev build (Metro 8081). The Simulator GPS must be set to Bangkok (Features > Location > Custom Location).
- Issue: the vendor dev build loaded the CUSTOMER bundle from the Metro on port 8081 (its red screen came from customer MapBoundary.tsx). The vendor Metro must be started from apps/vendor; until then the vendor steps were run in the database as the vendor (RLS and the real RPCs apply). Re-run steps 14, 16, 18-20 with the real vendor app.
- Issue: Expo Go goes white when it is resumed from the app switcher in the Simulator; force-quit it and open it again. Not seen on a cold launch.
- Issue: the one-off map crash (Cannot read property bubblingEventTypes of null, from AIRMapMarker in react-native-maps 1.18.0) did not repeat after a clean restart; the root cause is not confirmed. MapBoundary now shows the error and offers the grid.
- Issue: there is no way back into an open request after leaving its screen (no My requests list).
- Issue: the website /admin pages returned 500 (ENOENT zod) until apps/web/.next is removed after the dependency hoist.
- Note: the Photos tile after Done is a grey placeholder because the test proof photo row has no image file.

## Vendor app re-check (iOS Simulator, TEST project, 2026-12-10, late evening)
The vendor app ran from its own Metro server (apps/vendor, port 8082 this time) and showed its own screens (My shop, Somchai Plumbing). Customer-side actions (create the request, choose the offer) were run in the database as the customer; every vendor action below was done by tapping in the real vendor app.
- Step 14, vendor side: PASS. A photo sent from the vendor chat shows in the vendor app; the messages row is from the vendor with an image attached.
- Step 16: PASS. Requests near me shows "About 460 m away (area only) - Cash - budget 500 - 9:53 left" with no exact location. An empty price is refused with "Enter your price in baht, for example 400"; a valid offer turns the button into "Update my offer" and adds "Withdraw my offer".
- Step 18: PASS. On my way set the order to on_the_way, wrote one live-location row, and showed "Sharing your location with the customer until you arrive".
- Step 19: PASS. I have arrived removed the live-location row (0 rows) and the location arrow left the status bar.
- Step 20: PASS. Mark as done is greyed with "Add a proof photo first"; after Add proof of work photo (photo library fallback, no camera) the real photo shows as a thumbnail, Done is allowed, the order is done at the locked 44500 minor units, 1 proof photo, and 2 coin rewards were granted.
- Not checked: the customer app showing the live distance for this order (customer app was not open in this pass).
- Tooling note: the Simulator typing tool turns the digit 0 into the letter a and opens the accent popup, so offers were typed without zeros (445). This is a test-tooling issue, not an app bug.

## Phase 8 reviews (to run by hand; not run yet)
1. [ ] Customer: finish an order (vendor marks it done with a proof photo). On the customer's order screen a "How was the service?" card appears; before the order is done it does not.
2. [ ] Post 5 stars with text, two topics (slide toggles) and one photo. The card turns into "Your review" with the photo; reopening the order still shows it, and no second form appears.
3. [ ] Provider app, Reviews: the review shows (first name only, topic labels, photo). Type a reply and Post reply: the reply shows under the review and the box is gone.
4. [ ] Customer shop page (bottom): the reply shows under the review. With 3 or more reviews the Look Around card shows the star average and Top rated sorts by it.
5. [ ] Second customer account: Helpful on that review turns the button dark and the count goes up by 1; tapping again undoes it. Your own review cannot be marked helpful (a plain message is shown).
6. [ ] Same account: Report, choose Spam. "Thanks. Our team will take a look." shows. On the website Reviews page the report is in the queue; Hide review removes the review from the shop page and the stars drop; Restore on Hidden reviews brings it back.
7. [ ] Filters on the shop page: tap a star bar, a topic, "Only reviews with photos", and each sort. The list changes and tapping the same bar again clears it.
8. [ ] Provider app, finished order: Rate this customer (stars and a note) saves once; the card then says it was saved. The customer app never shows this rating.
9. [ ] Switch both apps to Thai: every new screen, topic label and error is Thai; switch back to English.
10. [ ] Turn the phone offline and post a review: a plain error message is shown and no photo is left in the public bucket review-photos for that attempt.

## Phases 9-13 (to run by hand; not run yet)
1. [ ] Settings (both apps): switch each notification type off and on; the choice stays after reopening. Notifications screen lists new events and marks them read.
2. [ ] Safety: block a person, then chat with them: messages are refused. Unblock restores chat. Report a message; the report shows on the website Moderation page and Act or Dismiss clears it.
3. [ ] Send feedback and a problem report; both show in Moderation, and Close removes them.
4. [ ] Order trust: reschedule inside and outside the franchise window; report a no-show before and after the grace time; the provider gets a strike only after the grace time. Order rules page: change the minutes and repeat; Remove strike restores the score.
5. [ ] Provider Shop front: add a section, move a service into it, set stock 1 and order it: the second order says sold out. Create a coupon and use it once.
6. [ ] Customer order screen: pick several items, a fulfilment choice and a coupon; the price shown equals the price on the order. Follow a shop; open the public page /shop/<id> in a browser without signing in.
7. [ ] Finish an order: rewards appear with a pop-up; with hold days set the reward shows as on hold and is released later. Open a dispute within 30 days: it blocks release; "take rewards back" reverses them.
8. [ ] Invite a handyman (customer) and enter a provider code (vendor); rewards follow the invited provider's first finished job. The 6th invite in a day is refused.
9. [ ] Look Around with a category that has no provider: Most wanted on the website counts it (no person, no place).
10. [ ] Settings: Request account deletion; the shop disappears from Look Around; the Master marks it done on Moderation.
11. [ ] Switch both apps to Thai: every new screen and error is Thai.

## Phase 14 design, colours and widgets (to run by hand; not run yet)
Apply migration 0019 to TEST first. Customer: `bash scripts/dev-customer.sh`; provider: `bash scripts/dev-vendor.sh`; website: `npm run dev -w apps/web`.
1. [ ] Customer app opens on Home: blue (#1494B8) header with greeting and search, white sheet, service tiles (two rows of four), Request now, invite banner, Near you, map card, coins (or a sign-in card), recent orders. Bottom tabs: Home, Activity, Messages, Rewards, Account.
2. [ ] Tap a service tile: Look Around opens on that one category. Tap the search bar or "See all": Look Around opens with all categories. Back returns to Home.
3. [ ] Activity: orders show the shop name; with no orders an empty card with "Find a provider". "My requests" row opens the requests list.
4. [ ] Messages: chats with shop names, newest first; an unread chat is bold with a count and the tab shows a badge; opening the chat and coming back clears it.
5. [ ] Account: My requests, Notifications (with unread count), Settings, language switch, Sign out. Signed out: a sign-in card.
6. [ ] Provider app opens on Home: shop name in the blue header, online switch card, "To finish" rows when setup is incomplete, Your jobs (three numbers), Requests near you (online only), Coming up, rating, coins. Tabs: Home, Jobs, Orders, Messages, Account. Account lists shop profile, shop front, services, hours, reviews, rewards, notifications, settings.
7. [ ] Website as Master: Appearance. Change the brand colour, watch the preview, try white text on white (Save is blocked with a contrast message), save a readable colour, close and reopen the app: the new colour shows. "Back to default colours" restores #1494B8.
8. [ ] Website as Master: Home widgets. Hide "Near you", move "Coins and level" to the top, save; reopen the customer Home: the order follows. Same for the provider app.
9. [ ] White-label: set a franchise to white_label (SQL), open Franchise appearance as its staff, save a different colour: only users in that franchise get it; a standard franchise's staff see "uses the platform colours".
10. [ ] Order rules and Most wanted as Master: switching the franchise picker reloads the right franchise (useLoad fix).
11. [ ] Thai: switch both apps to Thai; tab labels, home widgets and empty states are Thai and nothing is cut off.
12. [ ] Push tap: a chat notification still opens the chat, an order notification the order (routes unchanged).

## Phase 15 coin value, rule conditions, badges (to run by hand; not run yet)
1. [ ] Website as Master, Rewards: "No value set yet" shows. Save 100 coins = 1 baht: the table shows it "In use". Save another value starting tomorrow: it shows "Planned" with Remove; remove it.
2. [ ] Customer app, Rewards: under the coin balance "Worth about ฿..." appears (after reopening the screen). Before a value is set there is no baht line.
3. [ ] Finish an order: in Supabase, the new token_ledger row has fiat_value_minor at the current value; older rows stay 0.
4. [ ] Add a badge (code regular, English Regular, Thai ขาประจำ, icon star) and a rule "An order is done → Customer, 0 coins, badge Regular". Finish an order: the badge shows on the customer's Rewards screen, in Thai when the app is in Thai.
5. [ ] Rule conditions: a rule with "Minimum order ฿500" gives nothing for a ฿300 order; a rule for one area wins over "Every area"; "Max per week 2" stops the third reward; "Total coin budget" stops when spent; "From/Until" dates are respected.
6. [ ] Review reward with "4 stars or more": a 3-star review gives nothing, a 5-star review gives the coins.

## Phase 16 affiliate program (to run by hand; not run yet)
1. [ ] Customer app, Account -> Affiliate program: Apply; the code shows "Waiting for approval".
2. [ ] Website as Master, Affiliates: approve the affiliate with an own rate; set Settings (refund window 0 for testing, tax 3%, website address https://...); add a fee plan and a commission rate for it.
3. [ ] Customer app again: the code, link and Share appear; earnings show 0. Website /affiliate (sign in as that customer): link, Copy link, QR code, Download QR code.
4. [ ] Provider app with a new provider whose shop is not approved: home shows "Have an affiliate code?"; enter the code; it then shows "You signed up with code ...". Entering again is refused.
5. [ ] Master: Record a payment for that provider with the fee plan; it shows "Waiting until ..." (or approved at once with a 0-day window). Make payouts for this month: one payout with 3% tax; Download CSV (opens in Excel or Sheets with Thai names readable); Mark paid with a reference.
6. [ ] Affiliate app: earnings move to Paid and the payout shows. Add PromptPay details; the Master sees them on the Affiliates page; the app only says "saved".
7. [ ] Master: link a franchise to the code under "A new franchisee came through an affiliate", record a franchise payment, check the commission.
8. [ ] Open /a/CODE in a private window: Thai and English text with the code; /a/WRONG says the code is not valid.

## Phase 17 Account, Safety Centre, Help Centre and Home (to run by hand; not run yet)
1. [ ] Customer app, Account: the profile card shows the phone; Edit profile: set a name, an email and PromptPay as the preferred payment; a bad email is refused. Back on Account the name shows and Payment methods says PromptPay.
2. [ ] Open a shop and start an order: payment starts on PromptPay. Request now: payment starts on PromptPay.
3. [ ] Saved places: Add Home (Use where I am now, then Save); adding a second Home is refused; add "Gym" as Other; edit and delete it. Request now shows "Where?" with Where I am now / Home; send one from Home.
4. [ ] Favourites: follow a shop on its page; it appears in Favourites and opens the shop.
5. [ ] Safety Centre: add an emergency contact (spaces in the number are fine). Press SOS, confirm: "SOS sent"; the call buttons show 191 and 1669; "Text my emergency contacts" opens Messages with the text and a map link (real phone). Website as Master, Safety and help: the alert is listed with a Map link; close it with a note. Franchise staff see it under Safety (SOS) and get a notification.
6. [ ] From an order: "Safety Centre and SOS" opens the Safety Centre; an SOS from there shows the order on the website.
7. [ ] Help Centre: questions open and close; with a support phone and email set on the website, Call us and Email us appear; send a message.
8. [ ] Settings: Sign out on one phone keeps the website signed in. Log out of all devices: asks first, then the other phone and the website are signed out too.
9. [ ] Website as Master, Promos: add a promo for everyone (Open Rewards) and one for a franchise (one service). The customer Home shows a swipeable carousel with dots; each opens the right screen. Home widgets: switch Promos and Wallet strip off and on.
10. [ ] Home: the wallet strip shows coins, value and level; shops with a profile photo show it on the Near you cards.
11. [ ] Provider app, Account: profile card, Help Centre, Safety Centre, Settings with Log out of all devices and the version.

## Phase 18 Request now ringing and booked-slot reminders (to run by hand; not run yet)
Needs two phones (customer and provider, the provider app on a physical phone with notifications allowed), migration 0023, supabase/setup/dispatch_cron.sql and the deployed send-push function.
1. [ ] Website as Master, Request now and reminders: the page shows 3, 5, 10 km, 120 and 240 seconds, 30 and 10 minutes. Change the first distance to 1, save, reopen: it stays. A wrong value (second distance smaller than the first) shows a plain message.
2. [ ] Provider: online, approved, in a category that allows Request now, near the customer. Customer sends a Request now: the provider's phone rings with "New job request nearby" within seconds; tapping it opens Jobs with the countdown.
3. [ ] Provider with the Jobs screen open: the phone buzzes once when a new request appears.
4. [ ] A provider just outside the first distance is not rung at first, and is rung once after the widening time (within a minute of it). No second ring for the same request.
5. [ ] Customer, request screen: "Searching within ..." shows the first distance and grows with the Master's settings.
6. [ ] An offline provider and a provider of another category get nothing.
7. [ ] Booked job: customer books a slot about 20 minutes ahead, provider accepts: "Time to leave soon" arrives for the provider once. Do not tap On my way: after the start time plus 10 minutes the customer gets "Your provider may be late" and the provider gets "You are running late". Tapping On my way before that stops the warning.
8. [ ] Customer reschedules a booking: the reminders start again for the new time.

