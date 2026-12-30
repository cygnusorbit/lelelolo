## 7. Releases

### Release 1: Free public beta (Bangkok, Thai and English)
**Foundation (decided 2026-12-16 by the user: built first, before anything else reads it)**
- The Country is the root of the basic settings. For each Country the Master sets the currency, the default language, the time zone, the phone code, the date format and the distance unit. A territory uses its Country's values, except the time zone, which each territory keeps on its own record. Thailand is the first Country (THB, Thai, Asia/Bangkok, +66, kilometres).
- The apps and the website read these through one shared helper. No screen writes a currency symbol, the word baht or a time zone in code.
- Prices: each offer saves its currency and each order saves the currency it was placed in. Nothing is converted. (Changed 2026-12-30 by the user; before, a Vendor's currency was the one of their Country.) Each shop has one **Shop currency** for all its prices, coupons and its delivery fee. The Master sets the **Currencies offered** in each Country and the Country's default; the franchise sets the default for its new shops and the switch **Vendor may change currency**; the vendor picks from the offered ones when allowed; the higher level wins. Changing it never converts a price: every item is hidden until its new price is typed, and delivery stops until the fee is typed again. Orders keep the currency they were placed in. Reports show one total per currency, never added together. The Master types the **Exchange rate** by hand; it only compares shops (Lowest price, the price filter, the "about" amount) and never charges anyone.
- Launching in Bangkok in Thai and English is the first rollout, not a limit of the design. Opening another Country is a Master setting plus a legal check (Release 6).
- The names of this page and its fields wait for the user's OK (section 14).

**Beta rules**
- Free for everyone: all vendor features (Free and Pro) and franchises at no charge. Fee plans exist from day one but admin sets them to free.
- "Beta" label in the app, web pages and dashboards; a feedback button on every screen; a clear note that paid plans come later.
- **Founding members:** vendors who join during the beta get a "Founding vendor" badge and an admin-set reward after the beta (such as free Pro months or a discount); founding franchisees get territory priority and a lower first-year fee.
- **End of beta:** a time limit (e.g. 3 months) or targets (active vendors, completed jobs, repeat customers), whichever admin decides. Admin then switches prices on (see Release 1.1).
- **Analytics consent** at sign-up and a privacy policy that says what is collected and why (PDPA).

**Beta data dashboard (admin web)**
- Demand: searches and Request now by service and area; "most wanted, no vendor nearby".
- Speed and reliability: time to accept, no-shows, cancellations, promised vs actual arrival.
- Prices: real prices by service and area, to set fair fees later.
- Supply: invite-to-active-vendor rates by source and campaign; franchisee growth.
- Retention: vendors and customers active after 30 days; repeat bookings.

**Discovery: Look Around**
- Map view and Grid view of the same results within a radius. The view can be switched, and the last one is remembered.
- The search centre is GPS or a chosen place, with a radius slider.
- Pins are round profile photos with a category badge. They cluster when zoomed out, and a "search this area" button appears after panning.
- Tapping a pin opens a bottom card with the photo, name, offers and prices, distance, available-now label and the Order and Chat buttons. Swiping up opens the full profile.
- **Filters:** a filter panel with one slide toggle per category (never check marks), plus Select all and Clear. Each category shows a live vendor count, such as "Plumbing (12)", that follows the radius, the visible area and the other filters, and counts only online, published vendors. Other filters are price range, available now, rating, services or products, and verified only. Map and Grid share the filters.
- Sort by Recommended (the default), Nearest, Top rated or Lowest price. Recommended puts **Pinned vendors** first, then boosted (Sponsored) vendors, then the vendor's ranking score with distance still counting.

**Vendors**
- Phone-number sign-up with an OTP code. A profile photo is required before publishing, and admin approves new vendors.
- A catalog of services and products.
- **Vendor shop (every vendor):** a shop front with name, logo, banner, description, opening hours, shop address or "comes to you", ratings and the review profile; shop sections that group services and products; stock counts and "sold out"/"not today" switches; a **cart** so the customer orders several items at once and chooses pickup, vendor delivery or a time slot; a public web version of the shop (e.g. `yourbrand.com/s/<shop-name>`) with a QR code to share on LINE and Facebook; follow the shop (favourites) and shop coupons. Tapping a pin on Look Around opens the shop.
- A weekly schedule and an online/offline switch. Offline vendors are hidden from the map, the grid and alerts. "Available now" means online and within the schedule. Vendors go offline automatically after a period of inactivity set by admin.
- Payment methods: cash, bank transfer or a PromptPay QR code, shown on offers. **First launch is cash only:** the Master switches each method on or off on the website (Pro and plans, Payment methods card), customers and vendors see only the methods that are on, and the database refuses a method that is off.
- Vendor coupons, funded by the vendor and applied on the order.

**Vendor invitations (automated, Release 1)**
- **Vendor invites vendor:** each vendor has an invite link and QR code. When an invited vendor is approved and completes a first job, both get a reward (coins or a free month, set by admin).
- **Customer invites their own vendor:** "Invite your handyman" — the customer enters the vendor's name, phone and service, and the app sends an invite with a pre-filled draft profile the vendor claims and completes. The customer gets coins when the vendor joins.
- **Unmet-demand invites:** when Request now or a search finds no vendor in a category and area, the demand is logged, and the admin dashboard shows "most wanted" categories by area. Admin can start an invite campaign for that gap.
- **Campaigns from the admin site:** upload a list (CSV) of vendors who have agreed to be contacted, such as from partner shops, trade groups or events. Pick a message template, channel (SMS, LINE or email) and schedule.
- **Automatic follow-ups:** invite, then a reminder after 2 days, then a nudge for each unfinished signup step (photo, catalog, schedule), then a "you're live" message, then a first-job tip. Each stops once the step is done or the vendor opts out.
- **Funnel tracking:** invited, opened, signed up, approved, first job, still active after 30 days, per source and campaign.
- **Offline invites:** printable QR posters and flyers for hardware stores, markets and trade groups, each with its own tracking code.
- **Rules:** contact only people who gave consent or were invited by someone who knows them, include an opt-out in every message, cap messages per person, and keep a do-not-contact list, in line with Thailand's PDPA and anti-spam rules.

**Customers**
- **Request now (Grab-style), for every ad hoc service** (locksmith, plumber, electrician, cleaner, AC repair, mechanic, moving help, massage and any category admin switches on for instant requests): the customer picks or searches a service, budget, time ("now" or later), payment method and optional photos. Online vendors in that category within the radius get a ringing push request with a countdown. The first vendor to accept is shown to the customer with price and arrival time, and the customer confirms (or waits for more offers). If no one accepts in time, the radius widens automatically (e.g. 3 km, then 5 km, then 10 km), with limits set by admin. Declines and timeouts feed the reliability score.
- **Delivery-style tracking for every job where the vendor travels** (Request now, booked time slots, accepted quotes, products the vendor delivers): after the job is confirmed, the vendor taps **On my way**; the customer sees the vendor's pin moving toward them with a live arrival time and Call/Chat buttons, until the vendor taps **Arrived**. Then **Started**, **Done**, photo proof and review. For booked slots, the vendor gets a reminder to leave on time and the customer is warned if the vendor is running late (feeds the "shows up" guarantee). The vendor's location is shared only with that customer and only between On my way and Arrived. Needs background location in the vendor app (Expo development build, store permission explanations).
- **When the customer travels to the vendor** (clinic, salon, workshop): the order shows the vendor's address, opening hours and a directions button; the customer can optionally tap "I'm on my way" so the vendor sees their arrival time (customer location shared only if they choose).
- **Task requests**, where vendors reply with a quote. Vendors see requests on their own map, showing only a rounded area.
- **Alerts for customers:** categories, price range, radius and a saved place such as home or work. Matching happens on the server and sends a push notification, with rate limits. (Alerts for vendors come in Release 1.5.)
- Favourites, with optional notifications when a favourite goes online, adds a new offer or starts a coupon.

**Orders, booking and chat**
- Ordering, plus **time-slot booking** from the vendor's schedule. Each offer has a duration, and booked slots are blocked.
- Status updates with push notifications. The vendor marks an order paid, and the customer can confirm it.
- **Chat:** 1:1 with instant sending, automatic retry, typing indicator and read receipts. Several photos can be sent at once, compressed with a progress bar. A context card for the order or offer sits at the top. The data model already supports groups.

**Trust, from the competitor research**
- A **"shows up" guarantee**: reliability score, penalties for no-shows and late cancellations, and automatic coins or a voucher for the customer.
- **Price lock**: the quote is fixed on the order, and any extra charge must be approved by the customer in chat.
- **Photo proof**: before and after photos are needed to close a job, and they appear in the vendor's portfolio.
- **Proof of delivery and completion** (same for vendors and drivers): a photo at handover, at the door or of the finished job is required before marking Delivered or Done. Each photo is stamped with time, GPS location and who took it. The customer confirms with "Received"/"Job done", or the deliverer enters a 4-digit code the customer reads out; if the customer is absent, photo plus location counts as proof. Visible to customer, vendor, driver, and admin or the franchise in disputes; stored on the order.
- **Free rescheduling** within a window set by admin.
- **Reviews**: only after a completed order. Stars, text, photos and tags, with a public vendor reply. Vendors rate customers privately. The one exception, approved by the owner on 2026-12-16: a customer sees their own **Star rank**, only the average of those ratings, only after the Master's minimum number of ratings (default 5), never who rated them or any single rating, and the Master can switch it off. Reviews can be reported, and an average shows only after a minimum number of reviews.
- **Review profile, like Google Maps, on every vendor:** average stars, total count, a bar for each star level, and topic chips built from review tags (such as "on time 42"). Sort by Most relevant, Newest, Highest or Lowest. Filter by star level, with photos, or topic. A "Helpful" vote on each review, the vendor's reply under it, and a gallery of customer photos next to the vendor's before-and-after portfolio. Reviewers have a public mini-profile with their level and number of reviews, linked to coins and levels, like Local Guides. An AI review summary at the top comes in Release 2.

**Rewards engine (action-triggered, Release 1)**
- **How it works:** every important action records an event (for example `profile_completed`, `first_offer_published`, `order_completed`, `review_written`, `vendor_invited_joined`, `arrived_on_time`, `proof_photo_uploaded`, `daily_login`). Each event is checked against admin-set **reward rules**, and a matching rule gives the reward automatically, right after the action.
- **Reward rules (set by admin, no code change):** the action; who it is for (customer, vendor, driver, franchise); the reward (coins, XP towards levels, a badge, a vendor voucher, free Pro days); conditions (e.g. order value, rating 4+ stars, on time); limits (once only, per day, per week, total budget); active dates and territory.
- **Examples at launch:** customer: sign-up, first booking, review with photo, inviting a vendor who joins. Vendor: completing the shop, first offer, first completed job, on-time arrival, photo proof, a 5-star review, inviting another vendor.
- **Instant feedback:** a short reward pop-up with animation when it's earned, a push notification if the app is closed, and a rewards history in the profile.
- **Fair and safe:** rewards for actions that can be reversed (an order that may be disputed) are held as "pending" until a set number of days without a dispute; daily caps per person; one reward per real action; flags for unusual patterns such as many new accounts from one device; admin can reverse fraudulent rewards.
- **Levels:** XP from actions raises customer and vendor levels (shown on profiles), which reviewer levels use too.
- **Tokens:** the token system and ledger launch with one active token ("Coins") and its THB rate set by Master; every reward, invite bonus and "shows up" compensation is recorded in the token ledger with its baht value. Tokens are earned only: they can't be bought, cashed out or sent between users.

**Franchises (lean, Release 1): kick off with a few hard-working franchisees**
- **Two plans, chosen by each franchisee:**
  - **Standard:** runs a territory under the platform's brand. Lower fee, fastest start.
  - **White-label:** the franchisee's own name, logo and colours shown to customers and vendors in their territory ("Sukhumvit Home Pros, powered by [platform]"), their own web booking page on a subdomain (custom domains in Release 1.5), their own LINE Official Account, branded invites, QR posters and dashboard. Higher fee. Customers still use the one shared app and map, so vendors across territory borders stay visible.
  - Later add-on for White-label: their own App Store and Play Store app. Apple guideline 4.2.6 means it must be submitted under the franchisee's own developer account, and it would split the shared map, so it's a premium option only.
- **Territory:** a polygon drawn by Master; customers and vendors are routed to the franchise that covers their location.
- **Lean web dashboard:** invite campaigns and funnels, vendor approval and list, "most wanted services" gap report, and earnings.
- **Earnings:** a share of vendor fees from their territory plus bonuses for vendors who stay active, set by Master per plan. Starts with the paid launch (Release 1.1); during the beta, franchisees build their vendor base and earn founding perks.
- **Starter kit:** training guide, Thai invite templates, flyers, and a target such as 50 active vendors in 90 days.

**Platform basics (needed for a real launch and app-store approval)**
- Onboarding: each app has its own sign-up (customer app for customers; vendor app for vendors and their drivers), language (Thai/English), location permission with a "pick a place instead" fallback, notification permission.
- Notification centre and per-type notification settings (orders, chat, alerts, promotions).
- Block and report users, offers, reviews and chats; an admin moderation queue.
- Disputes for orders paid manually: customer or vendor opens a dispute with photos; admin decides and can apply penalties or coins.
- Help and support: FAQ plus a support inbox to admin (and to the franchise for its territory).
- Account deletion inside the app (an Apple requirement) and personal-data export on request (PDPA).
- Deep links for invite links, vendor booking links, offers and QR posters, opening the app or the web page if the app isn't installed.
- Analytics events for the main funnels: search, Request now, booking, invite, signup.

**Revenue and administration**
- **Vendor fees** through a `fee_plans` setting: monthly subscription, commission, per lead or free, with amount and currency, per franchise or country. All set to free during the beta; billing through Stripe Billing starts in Release 1.1. Admin decides the models and prices.
- **Vendor plans:** **Free** (profile, shop with cart and web page, catalog, schedule, Request now jobs, chat, reviews, vendor coupons) and **Pro**, the paid monthly subscription (customer list with repeat-booking reminders, earnings reports, a search boost, shop themes and colours, and shop stats such as visits and best sellers). Both are fee plans, so prices stay in admin's hands. Pro quotes and invoices come in Release 1.5. If a vendor stops paying for Pro, the Pro features switch off but the shop, profile, reviews and order history stay.
- **Franchise fees:** Standard and White-label plans, also set by admin.
- **Master admin (web):** vendor approval, categories and groups, fee plans, token types and fiat rates, reward rules (with a preview of cost and caps), reports and moderation, and settings.
- Basic legal pages (terms, privacy under Thailand's PDPA), test and live environments, and tests on security rules.

### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products (built), 2 Options, Delivery fee and Minimum order, with Shop currency (built 2026-12-30), 3 Kitchen / BackStore with Manual (built 2026-12-30), 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
- **Restaurants:** Options on an item (size, spice level, extras), a Delivery fee and a Minimum order. **Supermarkets:** Upload products from a file, search inside the shop, and higher limits (today 200 items per shop and 20 different items per order). The category decides which tools a vendor sees; the Master sets that per category. Licences for food, alcohol and medicine are checked per country.
- **Delivery fee and Minimum order:** the vendor chooses Fixed fee or By distance (a starting price plus a price per km), and may add Free delivery over, a Delivery distance limit and a Minimum order. The franchise can set it for one vendor or for all, and the switch Vendor may change delivery fee decides whether vendors may change it; the Master can always override. The server works the fee out, the customer sees it on its own line before ordering, and it is locked with the order. Pickup and "Vendor comes to me" have no fee and no minimum. Coupons never lower the fee; the minimum and the free delivery amount look at the items before a coupon. By distance uses the straight line from the shop (every started km counts as a whole km) and needs the customer to share their location; road distance comes later with the Google key.
- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready).

### Release 1.1: Paid launch (right after the beta)
- Stripe Billing switched on for vendor plans (Free and Pro) and franchise plans (Standard and White-label), with prices set from beta data.
- Founding-member rewards applied automatically; "Beta" labels removed.
- Franchise revenue share starts.
- **Simple affiliate program:** Master approves affiliates (people, influencers, partners). Each affiliate gets a personal code and link (with QR). Vendors and franchisees who sign up through it are linked to the affiliate. When those vendors or franchisees pay their subscription, the affiliate earns a commission (rate and how many months it lasts set by Master, per plan). Commission stays "pending" until the payment clears and the refund window passes, then becomes "approved". Affiliates see their referrals and earnings in a simple web dashboard. Admin gets a monthly payout report and pays manually (bank transfer or PromptPay), then marks it paid. Rules: no self-referral, one affiliate per signup (first code used wins), fraud flags, Thai tax withholding handled in the payout report.

### Release 1.5: Engagement without payments
- Moved here to launch Release 1 faster: neighbour recommendations, the response-time badge, alerts for vendors, more reward rules and **missions** (multi-step goals such as "complete 3 bookings this week" or a daily login streak, each with a reward), custom domains for white-label franchisees, and Vendor Pro quotes and invoices.
- The QR redeem engine, with vendor vouchers priced in coins that the vendor scans in store.
- **More token types:** Master adds token types (e.g. vendor-only "Pro Gems", a franchise's own token, a vendor's shop loyalty points), with rates per fiat currency, expiry, caps and what each can pay for. A **token liability report** shows the value of unspent tokens, in each Country's currency, by type and franchise.
- **Contests (vendor, franchise and platform):** the creator sets a goal (most completed bookings, most spent, most friends invited who join, best review with photo), a period, who can join (all customers or followers), and prizes for 1st, 2nd and 3rd (free service, product or voucher). A live leaderboard shows on the shop and in the app, counting only completed, verified orders; winners are picked automatically at the end (ties go to whoever reached the score first), notified, and receive the prize as a voucher in their wallet. Vendor contests are vendor-funded; franchise and platform contests can reward vendors too (e.g. top 3 vendors in a territory win free Pro months). Rankings are skill-based only, no random draws; cancelled or disputed orders don't count; vendors can't enter their own contests; every contest shows clear terms.
- **Paid boosts with coins**: a highlight animation on the map and a "Featured" spot at the top of the grid. Boosts are targeted by category, radius and period, limited to 3 per screen with rotation, and always labelled "Sponsored".
- Group chat screens: name and photo, roles, invite by link or QR, mute, leave, and moderation. Groups start with a 200-member limit.
- **Vendor's own drivers and team (Vendor Pro "Team"):** vendors invite their staff or drivers by phone or QR into driver mode; assign each order to themselves or a team member; team members see only jobs assigned to them; the customer sees the assigned driver's name, photo and live pin; the vendor sees the team on a map with busy/free status and completed jobs; same proof of delivery.

### Release 2: In-app payments and more ways to earn
- In-app payment through Stripe Connect with PromptPay and cards, vendor identity checks, payouts, refunds and disputes.
- Vouchers bought with money: prepaid, giftable and held in a QR wallet. The platform holds the money until redemption, with clear refund rules.
- Coupons funded by the platform and franchises. Coins can be redeemed for platform rewards and partner prizes.
- **Buying tokens with money stays off** unless a Thai legal check (e-money and digital-asset rules) allows it; if switched on, digital uses inside the app may need Apple's and Google's in-app purchase.
- Boosts paid with money. The score and Master-pinned vendors are built (Release 1, migration 0062; the score uses stars, finished jobs, cancellations and a new-vendor bonus, because on-time and acceptance rates are not tracked yet). Review ranking is built too (migration 0063): weighted stars (recent and detailed reviews count more, a repeat reviewer counts half), a small bonus for replying to reviews, "Most relevant" reviews by helpful votes then photos then text, a **Top rated** badge for the best vendors in each category of each territory, and a **Leaderboard** on the Master's Ranking page. Still to build: a Leaderboard screen in the apps and for Franchise staff, and Franchise pins. New vendors get a temporary boost.

### Release 3: Professionals, jobs and events
- **Ask-an-expert:** doctors, lawyers, dentists, engineers and others sell answers per question. The customer pays upfront, the money is held until the expert answers, and it's refunded automatically if the deadline passes. Experts need licence verification and a verified badge, a disclaimer shows on their offers, and health and legal data gets stricter privacy.
- **Hiring posts:** pay, hours and location. Workers apply and are shortlisted, hired or rejected. Employers are verified, and posts are moderated.
- **Event ticketing:** sold by organizers only, with capacity, QR tickets, check-in scanning and refunds, using the redeem engine.

### Release 4: Delivery and tracking
- **Hire a platform driver per job:** when a vendor has no free driver, they tap "Find a driver"; nearby online freelance drivers get the request and the first to accept takes it. Driver sign-up, verification and vehicle type; delivery fees and driver earnings; same proof of delivery. Check Thai labour-status and insurance rules first.
- Live tracking extended to platform drivers, reusing the vendor tracking from Release 1.

### Release 5: Advanced franchise tools
- Franchise-run coupons, boosts and promotions, franchise-wide group chats, multi-territory franchisees, and detailed territory analytics.
- White-label upgrades: full branded website with SEO pages per service and district, their own payment account, and the premium own-app option.

### Release 6: Partners and global growth
- Reseller program, referral codes that also work as customer coupons, and automatic affiliate payouts (building on the Release 1.1 affiliate program).
- Opening more Countries: the Master adds a Country (its currency, language and time zone are already built in Release 1) with its payment methods and languages, and the law is checked for each country.
- Open item selling by anyone, like Facebook Marketplace, with stronger moderation.
- **Our own MCP server:** lets AI assistants search nearby vendors and send a Request now on a user's behalf, with the user's permission. Needs in-app payment and identity checks first.

