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

## Phase 23 Chat upgrades and customer alerts (to run by hand; not run yet)
Needs migrations 0030 and 0031, a customer phone and a provider phone with push allowed, a follower account, and the Master or a provider you can approve and publish.
1. [ ] Open the same chat on both phones. Type on one: the other shows "typing…" under the messages and it goes away a few seconds after the last key or when you send.
2. [ ] Send a message from the customer with the provider's chat open: it shows "Seen" under it within a moment. With the provider's chat closed, there is no "Seen" until they open it.
3. [ ] Tap Photo up to 4 times: thumbnails appear with a count. Tap one to remove it. A fifth tap says you can send up to 4. Type a caption and Send: both sides see one bubble with the photos and the caption. Photos only (no caption) also sends.
4. [ ] An old chat with a single photo still shows it, and the Messages inbox still says it has a photo.
5. [ ] Customer follows a shop (shop page): three switches appear (opens, new offer, new coupon), all off. Switch each on. Unfollow and follow again: they are off again.
6. [ ] Provider goes offline then online: the follower with "opens" on gets a push naming the shop; tapping it opens the shop. Doing it again within 6 hours sends nothing.
7. [ ] Provider adds a new offer and creates a coupon: the follower gets one alert for each kind switched on, with no price or code in the text. A follower with a kind off gets none. After 3 alerts from the same shop in a day, the next ones are not sent.
8. [ ] Customer, Account, New providers near my places: with a saved place, pick 3 km and switch on one type of provider. Approve and publish a new provider of that type within 3 km (use the Master): the customer gets one push naming the shop and the place. A second new provider the same day sends nothing. One of another type, or 20 km away, sends nothing.
9. [ ] Switch the alert off: a new matching provider sends nothing. With no saved place, the screen says to save one first.
10. [ ] Turn Alerts off in notification settings: no phone push for any of the above, but the in-app notifications list still shows them.

## Phase 22 Earnings, customers and Pro (to run by hand; not run yet)
Needs migrations 0028 and 0029, a provider with at least two finished jobs for two different customers (one with an extra charge and a coupon if you can), a customer phone with push allowed, the Master and franchise staff.
1. [ ] Provider app, Account, Earnings: Today, Last 7 days, Last 30 days and All time show the price paid after any coupon plus approved extras. A cancelled job is not counted (it appears only as the cancelled count). The note says the amounts are before platform fees.
2. [ ] The chart shows one bar per day for 30 days; a day with nothing has a short grey stub. Best sellers lists the top services by quantity.
3. [ ] Open a shop in the customer app, and its web page in a browser: Earnings, Shop visits goes up by 1 for each (reopening in the same app session or browser tab does not add more). Opening your own shop does not count.
4. [ ] Account, My customers: both customers are listed with their finished jobs and total. Tap Remind to rebook for one: the customer's phone gets a notification (Thai or English by their language); tapping it opens that shop. The button is now off for that person. Trying again from another phone or the app says you reminded this person recently.
5. [ ] On the customer phone turn off Promotions in notification settings, then remind the other customer: no phone notification, but the customer sees it in the in-app list.
6. [ ] Shop front, Shop colour: pick a colour. The customer app shop screen shows a header strip in it with readable text; the web shop page too. Choose No colour: both go back.
7. [ ] Master, Pro and plans: turn Everyone has Pro off, set the boost to 30, add or remove a colour, Save. A bad colour such as "red" is refused in plain words.
8. [ ] As that provider (no Pro date): Earnings still shows the four totals but a note replaces the chart; My customers and Remind show "This is a Pro feature"; picking a colour is refused. The old colour disappears from the customer shop screen.
9. [ ] As franchise staff, Providers and Pro: give the provider Pro until a date next month. The provider gets a notification and all Pro tools work again. A date in the past, or 4 years away, is refused. Staff of another franchise cannot see or change this provider.
10. [ ] With the boost on and two similar shops (one Pro): sorted by Nearest, the Pro shop ranks above one a bit closer (not beyond 30 percent); the distance shown is still the real one. Turn the boost to 0: the order goes back. Turn Everyone has Pro back on: no ranking change.
11. [ ] Turn Everyone has Pro back on at the end so the beta stays open.

## Phase 21 Shop look, verification and filters (to run by hand; not run yet)
Needs migrations 0026 and 0027, a provider with an approved shop, a customer, franchise staff and the Master.
1. [ ] Provider app, Account, Shop front: add a banner and a logo. Both show. Remove each: they disappear.
2. [ ] Customer app opens that shop: banner and logo show above the services. On the website /shop/<id> the same.
3. [ ] Master, Categories, Verification rules: pick the provider's category, enter "Licence" and "Insurance" (one per line), a Thai and an English disclaimer, Save. One name of 1 character is refused in plain words; nine names are refused.
4. [ ] Customer app: the shop screen shows the disclaimer (in Thai when the app is Thai). No Verified badge yet.
5. [ ] Provider app, Account, Verification: shows 0 of 2 with Send a photo for each. Send one: it shows Waiting for review.
6. [ ] Franchise staff, Verification: the document is listed; Open file shows the picture. Reject with an empty reason: the button is off. Reject with "Blurry": the provider gets a notification and sees the reason.
7. [ ] Provider sends a new photo; staff approve it, then the second document. The customer app and website show Verified.
8. [ ] Master removes "Insurance" from the category: the shop stays verified. Adds "Tax ID": the badge goes away.
9. [ ] Staff of another franchise cannot see this franchise's documents; a customer cannot open the Verification page.
10. [ ] Customer, Look Around, Filters: Products only, Up to 500, 4+ stars, Verified only each change the list; Reset filters brings everything back. Pins show the profile photo (a letter when there is none).
11. [ ] Set the category to Private: the public web page hides description and address.

## Phase 20A Invitation campaigns (to run by hand; not run yet)
Needs migration 0025, dispatch_cron.sql run once, a franchise A with staff, a phone with the provider app.
1. [ ] Website as Master, Invitation campaigns, Platform settings: set the link address (for example your website's address). A bad address is refused in plain words.
2. [ ] As A's staff create an SMS campaign in Thai. Add three lines "name, 081..." with a consent source and the switch on. The result shows 3 added. Add the same lines again: all counted as already in this campaign. A line with letters is counted as not usable.
3. [ ] Try Add to campaign with the consent switch off: it refuses. Leave the consent source empty: it refuses.
4. [ ] Ready to send shows 3 messages, each with the person's name, the link and a stop line. Download file works. Select two, Mark as sent: the campaign line shows 2 invited.
5. [ ] Open one message's link in a private browser window: the page shows the invitation. Tap Stop these messages: it says we will not message again. Add that number to a new campaign: counted as asked not to be contacted.
6. [ ] On a phone with the partner app, open lelelolo-partner://invite/<code> (from the link on a phone, or by typing it in Safari). The app says the invitation is saved. Sign in, set up the shop: the campaign line shows 1 signed up.
7. [ ] Approve that provider on the website: two new messages appear in Ready to send (you are live now, a tip tomorrow). The campaign shows 1 approved.
8. [ ] Create a poster code. The QR code shows; scan it with a phone camera: scans go up by one. Two different providers claim it: both counted.
9. [ ] Stop campaign: waiting messages disappear from Ready to send and the campaign shows Stopped.
10. [ ] As a franchise B staff member you cannot see A's campaigns. A provider or customer cannot open the Invitation campaigns pages.

## Phase 19 Franchise territory, routing and brand (to run by hand; not run yet)
Needs migration 0024, `npm install` (leaflet), two franchises (A and B), and a phone with location allowed.
1. [ ] Website as Master, Territories and plans: pick franchise A, click four points around part of Bangkok, Save area. Reload: the shape is still there. Pick B and draw a shape that overlaps A: a plain message names A. Draw one that only touches the border: it saves.
2. [ ] Draw a bow tie (border crossing itself): a plain message, nothing saved. Drag a point: the shape follows.
3. [ ] Set A to White-label with web address "sukhumvit"; set B to the same address: "already used". A reserved word such as www is refused.
4. [ ] Website as A's staff, Brand and LINE: set a display name, a LINE account (@myshop), a logo (PNG under 1 MB; a 2 MB file is refused), and an invite message. A Standard franchise's staff see "uses the platform colours" and cannot edit.
5. [ ] Customer phone physically inside A's area, signed in to franchise B: open the app. After restarting it, the Account tab shows "<name>, powered by lelelolo" and A's colours.
6. [ ] Same customer with an active order: opening the app does not move them. A customer outside every area stays where they are.
7. [ ] Help in the customer and provider app shows Chat on LINE for franchise A; tapping it opens LINE.
8. [ ] New provider app: set the shop location inside A's area before approval: the provider's franchise becomes A (check the website's franchise pages). After approval, changing the location never moves them.

## Phase 24 Beta and platform basics (to run by hand; not run yet)
Needs migration 0032, the Master account, a customer phone and a provider phone. Set EXPO_PUBLIC_WEB_URL to try the legal links.
1. [ ] Fresh install of each app: the first-run flow shows language, location, notifications, then terms. Skipping location and notifications still continues. "Get started" stays off until the terms switch is on. Reopen the app: the flow does not return.
2. [ ] Sign in after the flow: Settings shows the analytics switch off (unless you switched it on in the flow). Terms and privacy links open the website pages in English and Thai, marked DRAFT.
3. [ ] While the beta is open: both apps show "Beta · Feedback" at the bottom right on every screen when signed in, and the Account tab shows the free-for-now note. The website shows the Beta banner.
4. [ ] Send feedback from the button: it shows a thanks message and appears in the Master's feedback inbox with the screen name. Signed out, the button is not shown.
5. [ ] Master, /admin/beta: set a last open day, targets and a reward, save; numbers show against the targets. The apps show the end date and the reward (for a Founding vendor).
6. [ ] Approve a new provider while the beta is open: they get the Founding vendor badge (Look Around card, shop screen, website shop page) and the Account note says so. Close the beta (or set a past last open day): labels disappear, the next approved provider has no badge, and existing Founding vendors keep theirs.
7. [ ] With a PostHog key set and analytics switched on, events arrive (sign_in, request_now, order_placed, onboarding_done) with no names, phone numbers or message text. With the switch off, nothing arrives.

## Phase 25A Stripe Billing for Pro, test mode (to run by hand; not run yet)
Needs migration 0033, the two Edge Functions deployed with the Stripe TEST keys (see docs/RELEASE_RUNBOOK.md), a Stripe test product with a monthly Price, the Stripe CLI (or a dashboard webhook) pointing at stripe-webhook, a provider phone and the Master.
1. [ ] Provider, Account, Plan and billing: says Pro is free for everyone during the beta, with no buttons.
2. [ ] Master, Pro and plans: turn off "Everyone has Pro" and save. In the Billing card, enter the price (299), THB and the Stripe Price id, switch billing on, save. Switching on with no Price id, or while Everyone has Pro is on, shows a plain-words message.
3. [ ] Provider with no Pro date: Plan and billing shows Free, the price and Get Pro. Tap it: the Stripe test page opens in the browser. Pay with the test card 4242 4242 4242 4242.
4. [ ] Come back to the app: Plan and billing shows Pro until a date about a month away, with Manage plan; a "Pro is on" notification arrived; the Pro tools (earnings chart, customers) work.
5. [ ] Manage plan opens the Stripe portal. Cancel there: the screen says the subscription ends on that date and will not renew; Pro stays until that date.
6. [ ] Send the same event again from Stripe (resend in the dashboard): nothing changes and no second notification.
7. [ ] Use a test card that fails on renewal (Stripe test clock, or 4000 0000 0000 0341): the provider gets "Your Pro payment did not go through" and keeps Pro until the paid date.
8. [ ] A provider with a hand-set Pro date a year away pays: the date stays a year away (never shortened).
9. [ ] A provider who signed up with an affiliate code pays: the affiliate gets one commission for the invoice (Master, affiliates), using the fee plan chosen in the Billing card.
10. [ ] Switch billing off: Get Pro disappears for providers without Pro; providers who already paid keep Pro until their date.

## Phase 25B Franchise billing, billing report, failed payments, refunds, test mode (to run by hand; not run yet)
Needs migration 0034, `billing-checkout`, `billing-refund` and `stripe-webhook` deployed (see docs/RELEASE_RUNBOOK.md), the webhook also sending charge.refunded, a Stripe test product with a monthly Price for each franchise plan, a franchise staff login and the Master.
1. [ ] Master, Pro and plans, Franchise plans: enter the Standard and White-label price and Price id, save. A wrong Price id shows a plain message.
2. [ ] Franchise staff, Plan and billing: shows the plan name and "free for now" while billing is off. With billing on and a price set: price and Pay for the plan appear.
3. [ ] Pay with test card 4242 4242 4242 4242: back on the page it says Paid until a date about a month away, with Manage plan; the staff got a "Your franchise plan is on" notice; the franchise plan itself did not change.
4. [ ] Cancel in the portal: it says the subscription ends on that date and will not renew.
5. [ ] A franchise staff member of another franchise (or a provider) cannot open someone else's plan: the page only ever shows their own.
6. [ ] Master, Billing report: recurring revenue equals providers times the Pro price plus franchises times their plan price; a subscription set to cancel is counted under "Set to cancel", not in revenue.
7. [ ] Failed payment (test card 4000 0000 0000 0341 on renewal, or a Stripe test clock): a row appears under "Payments that did not go through" with the number of tries, the provider or franchise staff got a notice, and the row disappears when the invoice is paid.
8. [ ] Refund part of a payment (Latest payments, Refund, an amount): Stripe shows the refund, the report shows the refunded amount, cash for 30 days goes down, and the affiliate commission stays.
9. [ ] Refund the rest: the row says Fully refunded and a pending affiliate commission for that payment is cancelled (Master, affiliates). A commission already paid out is left as it is and the message says so.
10. [ ] Refund from the Stripe dashboard instead: after the charge.refunded event the report shows the same refunded amount (never counted twice).
11. [ ] A refund does not change the provider's Pro date.
12. [ ] A provider or staff login cannot call billing-refund (it answers that only the Master can refund).

## Phase 25C Set plan prices from the website, test mode (to run by hand; not run yet)
Needs migration 0035, the `billing-set-price` function deployed and STRIPE_SECRET_KEY set (see docs/RELEASE_RUNBOOK.md). Currency must already be saved in the Pro and plans card.
1. [ ] Master, Pro and plans: type 12 in the Pro price, press "Set Pro price in Stripe". A success message appears; the Price id field shows a NEW price_... id and the price shows 12.
2. [ ] In the Stripe dashboard (test mode) the Pro product now has a second monthly price of 12.00 in the settings currency. The old price is still there.
3. [ ] Repeat for Standard and White-label.
4. [ ] A provider who already subscribed keeps the old amount on the next invoice; a new subscriber is charged the new amount.
5. [ ] Type nothing or letters and press the button: a plain message asks for a number, nothing is sent.
6. [ ] With STRIPE_SECRET_KEY missing the button answers that billing is not set up and nothing changes.
7. [ ] A provider or franchise staff login calling billing-set-price gets "only the Master can set prices".
8. [ ] The currency and the billing on/off switch are unchanged after setting a price.

## Phase 26 Automatic affiliate payouts and the unpaid-franchise ladder (to run by hand; not run yet)
Needs migrations 0036 and 0037 and the two cron jobs from supabase/setup/dispatch_cron.sql.
26A
1. [ ] Admin, Affiliates, Monthly payouts: the Toggle-Slide "Automatic payouts are on" works; pausing it shows the paused label.
2. [ ] With an approved affiliate who has a commission past the refund window but NO payout details: the page names them as skipped ("no payout details yet"). After they save details, run `select app.run_auto_payouts('2026-12-03T05:00:00Z');` in the SQL editor (TEST only): one due payout appears for 2026-11 with tax withheld, and the affiliate gets a notice. Running it again makes nothing new.
3. [ ] An affiliate with an open flag is skipped until the Master settles the flag.
4. [ ] Download due payouts (CSV), then "Mark all due payouts paid" with a reference: every payout is Paid, its commissions are Paid, and each affiliate gets a "paid" notice.
5. [ ] "Make payouts" by hand still works for any month.
26B
6. [ ] Billing report, Unpaid franchises: change the day counts (7/14/30) and the switch; day counts that do not grow are refused with a plain message.
7. [ ] Make a franchise invoice fail (Stripe test card 4000 0000 0000 0341 on a franchise plan). Franchise staff see a notice in Plan and billing; the franchise appears in the Master list as Notice sent.
8. [ ] In the SQL editor on TEST set `update billing_failures set first_failed_at = now() - interval '8 days' where resolved_at is null;` then run `select app.sweep_unpaid_franchises();`: staff get "Your franchise plan is overdue" once (a second run sends nothing). Repeat with 15 days (branding and campaigns paused: white-label colours and name fall back, creating a campaign says it is paused) and 31 days (approving a new provider says it is paused).
9. [ ] Master can still approve providers and create campaigns for that franchise; customers and orders for that franchise are unaffected throughout.
10. [ ] "Excuse this franchise" makes everything come back at once and shows Excused; removing the excuse puts the stage back.
11. [ ] Pay the invoice (or fix the card): the stage goes to Fine immediately and the branding returns.

## Phase 27A (one text standard)

1. [ ] Open the customer app on Home, Look Around, an order, Account and Notifications. Screen titles look the same everywhere; section titles look the same everywhere; secondary grey text is the same grey and size on every screen.
2. [ ] Open the provider app on Shopfront, Earnings and an order. The section titles match the customer app's section titles.
3. [ ] Unread items in Notifications and Messages are clearly bolder than read ones.
4. [ ] Buttons: label text is bold-ish (semibold) and readable on both the brand colour and the white button.
5. [ ] Website: open Overview, Appearance, Plans and the menu. Page title, card titles, field labels, table headings and menu links look consistent; the menu's current page is still highlighted.
6. [ ] Change the brand colours on Appearance: text colours follow (the roles read the live colours).

## Phase 27B (text size, weight and font)

Before you start: `npm install` in the repo root, apply migration 0038 on TEST (already done on the lelelolo-test project), restart Metro for both apps.

1. [ ] As Master, open Appearance and scroll to the Text card. It shows 100%, Standard, Phone font, and the preview shows all roles (English and Thai).
2. [ ] Move the size slider to 115% and press Save. Close and reopen the customer app: all text is larger together; nothing is cut off on Home, Look Around, an order and Account.
3. [ ] Set the weight to Lighter, save, restart the app: text is lighter; Bolder: text is heavier. Unread items are still clearly bolder than read ones.
4. [ ] Set the font to Prompt, save, restart the customer app: all text, the tab labels and the screen titles in the top bar use Prompt. Thai letters look right (no boxes, no missing marks above or below letters).
5. [ ] Try Sarabun and Noto Sans Thai the same way. Try Inter and Outfit: English uses that font and Thai still shows (phone font), the page says so.
6. [ ] Set 130% with Prompt and look at the busiest screens (Home, an order, the provider's Orders). Note any text that is cut off or overlaps and tell me which screen.
7. [ ] Airplane mode: open the app after a restart. It still starts, with the last saved font and size.
8. [ ] Back to standard text: press Back to standard text, restart the app: the phone's font at 100%.
9. [ ] A white-label franchise's staff open Franchise > Appearance: they see Text and can save their own. A customer of that franchise gets it after a restart; customers of other franchises keep the platform text. Press Use platform text: the franchise customers go back to the platform text.
10. [ ] A non-white-label franchise's staff cannot save text (the page says only white-label franchises have their own).

11. [ ] At 130% (Prompt or the phone font): Home service tiles show their whole name (up to 3 lines), the unread badge on the Messages tab and Account is not clipped, the provider's Schedule labels ("From 09:00") fit without breaking the +30 / -30 buttons onto odd places, and the star rows on a shop's reviews show "5 ★" on one line.
12. [ ] Turn the phone's own text size to the largest setting with the app at 130%: text is bigger than at the phone's normal setting but stops growing at about 1.6 times the normal size (it must not keep growing line by line). At 100% in the app and the largest phone setting, text stops at 1.6 times too.

## Grab standard (text and boxes)
13. [ ] Open the same screen in Grab and in lelelolo side by side (Home, a provider list, a search page, Account menu). Page title, section titles, card titles, body text and notes look the same size and weight.
14. [ ] Customer Home with no providers nearby: the message "No providers near you yet" is small grey centred text, not bold and not in a box.
15. [ ] Cards (provider card, home rail card, order list item) are white with a thin grey border and round corners (about 16). Main buttons are tall (56), fully round, and the label is 17 semibold.
16. [ ] The search bar on Home is a white pill 40 tall. At text size 130% nothing is cut off on the cards or buttons.

## Phase 28A (language like Grab)
17. [ ] Account has a Language row (globe icon, shows English or ไทย, chevron) after Settings, in both apps. Settings no longer has the Thai switch.
18. [ ] iPhone, after a new native build: tapping Language, then App language, opens Settings > lelelolo > Language. Pick Thai, return: the app is in Thai. Pick English: back to English.
19. [ ] Android: the Language page shows the Thai switch and it works.
20. [ ] First start still shows the language step. A signed-out Account has the Language row.

## Phase 28B (AI Translate, chips, rows)
21. [ ] Customer app, Account > Language: AI Translate switch is there (on), with the grey line and the note. The vendor app has no such switch.
22. [ ] After the secret is set: with the app in Thai, a shop named in English shows a Thai name on its card and its page; with the app in English, a Thai shop name shows in English. Switch AI Translate off: the original names return.
23. [ ] Without the secret nothing breaks: names show as typed.
24. [ ] Filters, sort, day and time, payment: choices are small round chips (36 tall), the chosen one filled. Menu rows are 52 tall with regular 16 text.
25. [ ] Customer app, Home: the top bar has four parts in one row: Scan, the search field, a gift button (Rewards), a person button (Account). No greeting. The white area starts straight under the bar.
26. [ ] Home: Scan opens the camera screen, the gift button opens Rewards, the person button opens Account, the search field opens Look Around.
27. [ ] Home: services show as big pictures with no box, 14 regular names, five in a row, two rows. With more than 10 categories you can swipe sideways and one dot per page shows; with 10 or fewer no dots.
28. [ ] Home: two cards side by side, Request now and Look Around; each opens its screen (Request now asks a guest to sign in). The website Home widgets switch Request now turns both off.
29. [ ] Home: Nearby and Recent orders show a small round arrow after the title (no "See all" text); it opens Look Around and Activity. The vendor app Home keeps its greeting, and its "See all" is also the round arrow.
30. [ ] Text size 130 percent and the app in Thai: service names wrap (up to 3 lines) and nothing is cut off; the header buttons stay 40 round.
31. [ ] Customer app, Home: Near you shows two columns of vendor cards (photo, name over up to two lines, stars and price, type with distance). Tapping a card opens the shop (a guest goes to Sign in). With no vendors the grey note shows.
32. [ ] Phone notifications off, signed in: a card "Turn on notifications and get timely updates" with a Turn on button shows on Home. Tap it: the phone asks; after Allow the card disappears and a push token is saved. If you had refused before, the button opens the app's page in the phone's Settings.
33. [ ] Notifications already on, or a guest: the card does not show.
34. [ ] Website, Home widgets (Customer app): Notification prompt is in the list and can be switched off and moved; after switching it off the card is gone from Home.
35. [ ] Home: a round Request now button floats at the bottom right above the tabs and stays while scrolling; it opens Request now (a guest goes to Sign in). Switching the Request now widget off on the website removes it and the two Shortcut cards.
36. [ ] Text size 130 percent and the app in Thai: the vendor cards stay two columns, names wrap to two lines and nothing is cut off.
37. [ ] Customer app, Look Around, Filters: a sheet slides up over the map (about 85 percent high) with the title Filters, a list of groups on the left and the choices of the picked group on the right. Tapping the dark area or Show results closes it.
38. [ ] Filters: the picked group has a soft brand background and a bar on its right edge; every group (Categories, Radius, Show, Type, Price, Rating, Sort by) shows its controls, and a change still changes the vendors on the map or grid. Reset filters clears them.
39. [ ] Text size 130 percent and the app in Thai: the group names wrap inside the left list and nothing is cut off; the buttons at the bottom stay above the home bar.
40. [ ] Customer app, Home: tapping the search field opens the Search page with the keyboard up, a back arrow, a grey field, the title Services with a sideways row of service pictures and, below, Popular searches chips (hidden when no vendor is near you).
41. [ ] Search: typing part of a vendor's name or of a service name (also Thai) and pressing search opens Look Around with only those vendors, and a chip with the text above the map; tapping the chip clears the search. A word nobody has shows an empty map and list.
42. [ ] Search: tapping a service or a popular search opens Look Around on that service. The back arrow returns to Home.
43. [ ] Look Around: a third button (All vendors) opens a sheet called Show on map with three cards: All vendors, Favourites, Ordered before; the picked one has a thick border. Picking another changes the vendors on the map and the list and the button's word.
44. [ ] Show on map: Favourites shows only the shops you follow; Ordered before shows only shops you ordered from; with none, the map is empty. A guest tapping either is sent to Sign in.
45. [ ] The Filters sheet and the Show on map sheet look the same style (rounded top, dark area above, bold title); tapping the dark area closes either.
46. [ ] Customer app, Activity tab: a big "Activity" title (no grey header bar) with a History button at the right; signed in only.
47. [ ] Activity: a sideways row of two cards: "You have N coins now" (opens Rewards) and My requests (opens Requests).
48. [ ] Activity: under Recent, up to five orders (open ones first), each with the service picture, shop name, date, status and price; tapping the row opens the order.
49. [ ] A finished or cancelled order shows a Rebook link; tapping it opens that shop's order screen. An open order has no Rebook.
50. [ ] History opens Activity History with every order; Chips (All and each service ordered from) filter the list; with only one service there are no Chips.
51. [ ] Signed out, Activity shows the sign-in message and no History button. In Thai the words read: ประวัติ, ล่าสุด, จองอีกครั้ง.
52. [ ] Messages: big title, then Latest updates and Offers rows, then your vendor chats; the round New chat button opens Look Around. Signed out shows the sign-in message.
53. [ ] Latest updates opens your notifications; Offers opens the promo cards, each with a button that opens the right place.
54. [ ] An order page shows "Booking ID: XXXXXXXX" and a Share button that opens the phone share sheet.
55. [ ] On a shop page, Share and More chips; More opens "Here's what you can do" with Share with others and a Follow this shop switch.
56. [ ] Account is grouped General, Support, More; Rewards shows your coins; Favourites are grouped by service.
57. [ ] Vendor app: Account, Vouchers. Make a voucher (price 10 coins). Customer app: Rewards, Catalogue, Claim. Coins drop by 10 and the voucher shows a QR and a 10 character code.
58. [ ] Vendor: type that code in Redeem; it says Redeemed. Typing it again says the voucher was already used. Another vendor typing it says the code was not found.
59. [ ] A customer with too few coins sees "You do not have enough coins yet" and loses nothing.
60. [ ] Rewards, Ways to earn lists the active coin rules with the coins and any limits.
61. [ ] Website, Master, Notices: choose Every customer, write both titles, Send notice. The sent list shows it with the number of customers reached.
62. [ ] That customer's app: Messages, Latest updates shows the notice (and a phone notification if promotions are allowed); Delete removes it.
63. [ ] Website, Franchise notices (as franchise staff): the notice reaches only that franchise's customers. A fourth notice in one day is refused.
64. [ ] Look Around: a sideways row of chips above the list and map (Available now, Verified only, Top rated, Lowest price). Tapping one filters at once and the same switch shows in Filters; tapping Top rated again returns to Nearest.
65. [ ] Vendor app, Vouchers, Scan with camera: point it at a customer's voucher QR; it says Redeemed. Scanning it again says it was already used. Scanning a Name card QR says it is not a voucher code.
66. [ ] A vendor with an active coupon shows an Offer tag on its card in Look Around (list and map); with the coupon switched off or expired the tag is gone.
67. [ ] On a shop page, a service sold at least twice (not cancelled) shows Most popular.
68. [ ] Account shows Coins and Level pills under the profile; both open Rewards.
69. [ ] Vendor app, Catalogue: a saved service has Add photo; pick a picture and it shows on the service. Change photo replaces it, Remove photo clears it. A service not saved yet says to save the shop first.
70. [ ] Customer shop page: the service shows its picture; a best-selling service with a picture also appears under Most popular as a picture card, and tapping it adds one to the order.
71. [ ] Favourites shows each shop as a picture card (shop photo, name, and notify status or service), two per row; tapping opens the shop.
72. [ ] Vendor app: the Catalogue service cards and the Schedule day cards look like other cards (white, 1 px border, rounded 16); the Earnings chart bars still line up.
73. [ ] Customer order page, vendor On my way: a map shows the vendor's pin moving and your own position with a line; the map re-fits as the vendor moves. If location permission is off, the map is hidden and only the distance card shows.
74. [ ] Website: sign-in, No access, Affiliate, Terms/Privacy pages and dialogs keep their widths; the shop page logo is the same size; category icon rows and the franchise payment rows are spaced as before.
102. [ ] Address details (migration 0119 on TEST): Customer app, a shop with delivery: choose an item and Deliver to me, write Address details, Place order: the order page shows them and Save changes them. Vendor app: the order shows no Address details before Accept, and shows them after. Driver app: the assigned driver sees them on the job; a driver without the job does not. After On my way the customer can only read them. With I pick it up there is no such field.
101. [ ] Country button and Country banner (migration 0117 on TEST): Customer app Home, tap the country at the top left and pick Vietnam, then Japan: the banner, currency, vendors and offers change. With an open order the app says to finish it first. Website, Promos: add a Hero promo with a picture (1170 x 720) and Who sees them: Country Vietnam: only Vietnam shows it; Banner background changes the colour behind its text.
100. [ ] Appearance (migration 0116 on TEST): Website, Look and feel, Appearance: change Corners, Shadow, Button height, Header colour and Offer colour and press Save changes; close and open the customer, vendor, Driver and Kitchen / BackStore apps: all follow. Hide a Home section and a button: they leave Home. Choose a Country in Who sees them: only that Country changes. Upload a picture for a vendor without a photo: it shows on Home cards.
99. [ ] Driver app (npm install; copy apps/vendor/.env to apps/driver/.env; bash scripts/dev-driver-build.sh; migration 0115 on TEST for notifications): Vendor app, Team: Invite a driver with a second phone number. Driver app: sign in with it: the invitation shows, tap Join Team. Kitchen / BackStore: accept a delivery, Assign that driver, press Ready. Driver app: the job is in Your jobs; press On my way: the customer sees the moving pin; I have arrived: the pin is gone; Start work, add a proof photo, a wrong code is refused, the right one is accepted, Mark as done. No Cancel, chat or payment buttons. Account: Leave Team is on the jobs screen. Vendor app, signed in as the driver: only a note with Open the Driver app.
97. [ ] Road route (needs your steps: turn on Google Routes API, make a key limited to it, store it as the Supabase secret GOOGLE_ROUTES_API_KEY, deploy the function route-eta; never paste the key in chat): website, Country settings, Thailand: switch Show road route on order page on, limit 200, Save basics. Phone: a Customer with an order that the Vendor has set On my way, open the order: the map line follows the roads (not straight), the card shows the road distance and minutes with the note that it follows the roads. Move the Vendor about 300 m: the line and time update within a minute. Switch it off on the website: the straight line and the rough estimate come back. Set the limit to 1: after one request the straight line is used. Thai text: no cut-off words.
96. [ ] My ranking (Vendor app, Thai dummy vendor or a real one): Account, My ranking opens a card with the score out of 100, Place N of M, and rows Stars, Replies, Finished jobs, Cancellations (red when below zero) and, for a new shop, New Vendor bonus. The points add up to the score (rounded). A new shop that is not approved sees the not-ranked message. Home: the Rating card has a My ranking button. Master pins or sponsors the shop on the website: the matching word shows on the card after a refresh. Thai text: no cut-off words.
95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Decline a New order: it moves to Declined (migration 0114). New order alarm (top left): off stops the ring at once, on starts it again while an order is New. Turn the tablet to landscape: each list has its own column; an empty list and Declined are folded into a strip, tapping a title opens or folds it, and a folded New opens when another order arrives. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
96. [ ] Shop currency (migration 0111 on TEST first): Website, Admin, Country settings: Currencies offered: add USD and JPY to Thailand; Exchange rate: THB and JPY. Vendor app, Account, Shop currency: choose USD and confirm: every item is hidden and asks for a new price; the old price is not filled in; typing it puts the item back on sale. The customer sees dollars, old orders stay in baht. Look Around with Lowest price puts shops with different currencies in the right order and shows "about" the amount in baht. Earnings shows baht and dollars side by side, not added. Website, Vendor rules: switch off Vendor may change currency: the vendor app shows Set by your franchise; the franchise can still change one vendor.
95. [ ] Services and Products (migration 0110 on TEST first): Vendor app, Account shows Services and Products. Add a service (60 minutes) and a product (Stock 5, I deliver); each appears only in its own list. Edit product: change the price only and Save; the stock stays. Move to Products on a service: it moves and loses its minutes. Remove an item, sign out and in: it does not come back. Customer app, the shop: two parts, the product shows no minutes; add only the product: no time slot, only pick up or deliver; add both: the time is the service's time only. After ordering 2, the vendor's Stock says 3 within 30 seconds. Look Around, Filters, Products: the shop shows. Website shop page: the same two parts.
94. [ ] Offer cards: on Home (Thai dummy data) a row Offer cards sits under the promos with 2 cards, each with a picture area, the Discount price, the struck Normal price and the percent; tap one: its order screen opens (signed out: Sign in). Look Around: Vendors with a live discount show "Offer · 20% off". Website, Admin, Country settings: switch Show Offer cards on Home off for Thailand, save: the row disappears on Home after a refresh; set the limit to 1: one card; a limit of 0 or 31 cannot be saved. Vietnam and Japan Customers see only their own Country's cards.
93. [ ] Dummy data (TEST): the vendor list near Hanoi shows prices like 150,000 VND and near Tokyo like 3,000 JPY (no decimals) and near Bangkok like 350 THB. A Vendor 3 offer (expired discount) shows the Normal price only; Vendor 1 and 2 first offers show the Discount price.
92. [ ] Discount price: Vendor, Catalog: add an offer with Normal price 300 and Discount price 200: the list shows 200 with 300 struck through and -33%. Discount price 300 or more: a red message, nothing is added. Discount ends on without a Discount price: a message. Customer, order screen: the offer shows the Discount price, the struck Normal price and the percent, and the total uses the Discount price. Website shop page shows the same. Set Discount ends on to yesterday: the Normal price is charged again.
91. [ ] Linked dates (website): Admin, Ranking, Sponsored vendors: pick a Last day before the First day: a red message shows and Sponsor vendor stays off. Same in Promos (First day, Ends on). Vendors and Pro: pick yesterday, or a date 4 years ahead: a message shows and Give Pro stays off; today works.
90. [ ] Smart fields (after a new build): Vendor, Catalog, add a service: the price field opens the decimal keyboard, letters cannot be typed, a third decimal is dropped (Thailand), and a bad amount shows a red message only after you leave the field. Phone fields open the phone pad; the support email field shows a message for "a@b" and lower-cases "Me@Example.com" when you leave it. The website Login phone field and Admin, Affiliates percent fields refuse letters.
89. [ ] Money and time follow the Country (after a new build): in the customer and vendor apps and the website, every amount shows the Country's currency sign (Thailand: ฿). Change Thailand's currency is refused while vendors have offers, so test with a second Country (for example Vietnam with VND, no decimals) and a Vendor and Customer in a territory of that Country: prices, wallet, order totals and the Vendor price fields show that currency and field labels say it. Pro "until" dates on the website end at midnight of the territory's time zone. A Country with Miles shows distances in mi.
88. [ ] Website, Admin, Country settings (migration 0072 on TEST first): Thailand shows THB, Thai, Asia/Bangkok, +66, day/month/year, Kilometres. Add a country: Currency, Time zone and Phone code must be chosen or typed before Add country works. Change a country's basics: pick Thailand and try another Currency; it is refused while vendors have offers. A wrong phone code such as 84 keeps Save basics off.
87. [ ] Website, Admin, Ranking, Fine tuning: the nine boxes show 2, 3, 4, 0.25, 0.25, 0.5, 3, 5, 10. Change Distance to 10 and Save: in the customer app, Recommended favours nearby vendors much more. Change Leaderboard size to 3: the customer Leaderboard shows 3 places. A value out of range shows an error.
86. [ ] Website, My franchise, Pinned vendors (as franchise staff): switch a vendor on; a customer of that territory sees it first in Recommended, a customer of another territory does not. Pinning over the limit shows a clear message. Master sets the limit in Admin, Ranking, Franchise pins.
85. [ ] Customer app, Account, Leaderboard: the list shows places 1 to 10 with the shop photo (or its first letter), stars and review count; choosing a service filters it; the My territory switch (shown when you have a territory) limits it; tapping a row opens the shop; Thai shows Thai text.
84. [ ] Website, Admin, Ranking, Sponsored vendors: sponsor a vendor for one Country: customers of that Country's territories see the Sponsored label, customers elsewhere do not. Choose Everywhere: everyone sees it.
83. [ ] Country default language: set Thailand's default language to Thai, sign in with a new install on an English phone: the app opens in Thai. Pick English in Account: it stays English after a restart. Changing the phone's own language for the app still wins.
82. [ ] Website, Admin, Countries: Thailand is listed and every territory is in it. Set a Thailand colour theme and Save colours: a customer app restart shows the new colours (a white-label territory keeps its own). Use platform colours removes it. Add a country, then in Promos choose Who sees them: Country and add a promo: only customers of that country's territories see it. A territory with no country uses the platform colours.
81. [ ] Website, Admin, Ranking, Sponsored vendors: choose a vendor and Sponsor vendor. Customer Home Nearby and Look Around show it near the top with the label Sponsored; the limit shows a message when too many are live; Remove takes the label off. A vendor with a start date in the future shows no label yet.
80. [ ] Website, Promos: edit a promo, set Where it shows to Hero banner, upload an English picture (and a Thai one), Save promo. Customer Home shows the picture big at the top of the Promos widget (move the widget to the top in Home widgets); the app in Thai shows the Thai picture, in English the English one. Remove picture goes back to the text card. A file over 1 MB or an SVG is refused. Franchise staff can do the same for their own promos.
79. [ ] Customer app, Account: the profile card shows the tier pill and Track progress (opens Rewards); Member's benefits shows the tier text. After 5 vendor ratings the Star rank pill shows an average; with fewer it says how many are needed. Website, Admin, Member tiers: rename Silver and edit its benefits, then reload the app. Switching Star rank off hides it.
78. [ ] Website, Admin, Ranking: with 3 or more reviews on a vendor, it shows Top rated in the table and the Leaderboard; the Customer app card shows " · Top rated". In a vendor's reviews, Most relevant lists helpful ones first, then ones with photos. Change the half-life and Save ranking; weighted stars change.
77. [ ] Website, Admin, Ranking: change a weight and Save ranking; the preview scores change. Pin a vendor: it shows Pinned and leads the Customer app Look Around list (Recommended). Pinning past the limit shows a message. Unpin removes it. Recent changes lists each action.
76. [ ] Website, Admin, Categories, Category icon: pick a category, upload a PNG; the preview shows. Reload the customer Home: that tile shows the picture. Remove picture goes back to the built-in icon. A .svg or a file over 500 KB shows a message and is not saved.
75. [ ] Customer app, Account, Edit profile: Add photo picks a square picture and it shows on the Account profile card; Change photo replaces it; Remove photo goes back to the initial letter. A denied photo permission shows a message.
