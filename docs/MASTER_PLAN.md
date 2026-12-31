# Nearby Services Marketplace — Design and Roadmap

Status: draft for approval · Last updated 2026-12-31 (a separate Driver app, freelance drivers moved forward; Kitchen / BackStore has a Declined list and lists that fold; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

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

**Non-goals for launch:** in-app card payments, event ticketing, pay-per-question experts, advanced franchise tools, affiliate payouts, and open selling by anyone. All of these are planned in later releases. (Platform drivers left this list on 2026-12-31: the user wants freelance drivers in the Driver app, see section 14.)

**Anti-goals**
- Storing a searcher's location, or showing anyone's exact location without consent. Customer requests show a rounded area until accepted.
- Showing a vendor's or driver's live location outside an active order.
- Any user seeing another franchise's data.
- Paid placements that aren't labelled, or that hide offline or unverified status.
- Running production on Supabase's free tier.

## 3. Roles
| Role | What they do |
|---|---|
| **Master** | Platform owner. Sets categories, fee plans, token types and rates, reward rules, coupons, boosts, contests and affiliate rules. Approves vendors (until franchises exist). Sees everything. Controls every franchise and vendor: sets what each franchise may do (vendor limit, may add vendors, may approve vendors), moves a vendor to another franchise, suspends and restores. The Master's decision always wins (decided 2026-12-30). |
| **Franchise** | Tenant that owns a territory (map polygon). Recruits, approves and manages its vendors: full control of its own vendors' shops, items, prices and hours, and it sets the Vendor rules they work within (decided 2026-12-30). It does not see customer details. Sees only its own data. Chooses a White-label or Standard plan. (Lean version in Release 1; advanced tools in Release 5) |
| **Vendor** | A solo freelancer, shop or professional. A shop can be a restaurant or an online supermarket (decided 2026-12-30). Runs its own shop with its own login, within the franchise's Vendor rules. Has a profile, catalog, weekly schedule, online/offline switch and payment methods. Serves customers themselves or, later, uses platform drivers. |
| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
| **Driver** | Delivers or travels for a vendor. Either a member of the vendor's own team, assigned by the vendor (Release 1.5), or a freelance platform driver hired per job (moved forward from Release 4, see section 14). Uses the **Driver app**. |
| **Affiliate / Reseller** | Earns commission from referral codes, with single-level rates set by Master. Simple affiliate program with manual payouts in Release 1.1; resellers and automatic payouts in Release 6. |

### Who uses what
Five products in total: the **customer app**, the **vendor app** and the **Driver app** (all mobile; the Driver app was decided and built for Team drivers on 2026-12-31), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, built with Manual the same day).

| Who | Uses | What for |
|---|---|---|
| **Master** (you) | Website (admin) | Vendor approval, categories, fee plans, tokens and reward rules, contests, affiliates, moderation, beta data dashboard |
| **Franchisee** | Website (franchise dashboard, white-label themed if on that plan) | Invites and campaigns, vendor approval, gap report, earnings |
| **Vendor** | Vendor app | Shop, catalog, schedule, jobs, chat, On my way, proof photos, earnings, Team |
| **Driver** | Driver app | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings; the only amount they see is the cash to collect on a pickup |
| **Affiliate / Reseller** | Customer app and vendor app (Affiliate program), website affiliate page | Referral code and link, referrals, commission |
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
| **Fee plan**, **Appearance**, **Promos**, **Beta data dashboard** | Website areas the plan names. The page Home widgets is now the tab Home sections of Appearance (2026-12-31) | Interface rule and Release 1 |
| **Home sections**, **Buttons on Home**, **Pictures and icons**, **Boxes** | Website, Appearance: Home sections shows, hides and orders the parts of Home; Buttons on Home shows or hides Scan, Rewards, Account and the floating Request now; Pictures and icons holds the starting pictures and the icon styles; Boxes holds the shape settings below | Interface rule; the user, 2026-12-31: "can you make admin can control all appearance setting? not just text & color, image, icon, hide section"; approved 2026-12-31 (go) |
| **Corners**, **Shadow**, **Card lines**, **Button height**, **Spacing**, **Header colour**, **Offer colour** | Website, Appearance: the first five are in Boxes, the two colours in Colours. They apply to the customer, vendor, Driver and Kitchen / BackStore apps | Section 16, Boxes; same approval |
| **Service icons**, **Tab icons**, **Service icon size**, **Line icon colour**, **Vendor without a photo**, **Notification picture**, **Header and offers** | Website, Appearance: the first six are in Pictures and icons (service pictures coloured or line, tab icons line or filled, the size, the colour of line icons, the picture on a card when a vendor has no photo, the picture on the Notification prompt); Header and offers is the card in Colours with Header colour and Offer colour | Pictures and icons and Colours; proposed 2026-12-31, approved 2026-12-31 (approve) |
| **Banner background** | Website, Promos: the colour behind a banner's title and text | Banners and Hero; same approval |
| **Country button** | Customer app Home, top left of the header: shows the country and opens the list of Countries | Country banner; the user, 2026-12-31: "it must be change by country if you change the app country"; same approval |
| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |
| **Driver app** | The app for drivers only (apps/driver): Join Team, Your jobs, On my way with the live pin, photos, the customer's code, Safety Centre. It replaced Driver mode in the vendor app | Section 14, Driver app; decided and named by the user 2026-12-31; built for Team drivers |
| **Team**, **Invite a driver**, **Assign** | Vendor app: the vendor's own drivers (Account tab entry and screen), the invite button, the order button | Vendor row (line 45) and Release 1.5 "Vendor's own drivers and team" (line 234). Approved by the user 2026-12-15 |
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
| **Offer cards**, **Country banner** | **Offer cards** (Customer Home, a Home widget after Promos): a sideways row of services that have a live Discount price in the Customer's Country, nearest first; each card shows the picture, the Discount price, the Normal price struck through and the percent; tapping opens the Vendor's order screen. Master, Country settings: a switch "Show Offer cards on Home" and a limit of 1 to 30 cards (default on, 10). The same data puts the percent in the Offer tag on Vendor cards ("Offer · 33% off"). **Country banner** is a Hero banner whose Who sees them is one Country (no new screen). It changes when the customer picks another country with the Country button; a Country without its own banner shows the Hero for everyone, else the starting picture in the app (migration 0117). Guests see it too. Named 2026-12-17 (the user answered go) |
| **Banners**, **Hero** (placement) | Website, Promos: a promo can carry a picture (English, and optionally Thai) and sit in the **Hero** spot, the big picture at the top of Customer Home, or in the Promo carousel. Franchise staff do the same for their own customers. The Hero shows where the Promos widget sits, so move that section to the top in Appearance, Home sections. Named 2026-12-16 |
| **Notices**, **Franchise notices** | Website: the page where the Master (to every customer or one franchise) or Franchise staff (their own customers) send a message that appears in Messages, Latest updates | Planned "Notification centre"; named 2026-12-16 after the user's "Next" (the website menu words follow the existing Promos and Franchise promos pages); built in the notice sender |
| **Offer** (tag), **Most popular** (tag) | Customer app: the small tag on a vendor card when the vendor has a coupon customers can use now; the tag on a service a shop sells most (sold twice or more, top three) | Interface rule (Layout follows Grab, IMG_5776 and 5778); named 2026-12-16 after the user's "Go all"; built in migration 0058 |
| **Member's benefits** (screen), **Track progress** (button, opens Rewards), **Star rank**, member tiers **Member**, **Silver**, **Gold**, **Platinum** | Customer app: Account profile card pills and the Member's benefits screen. The tier comes from the rewards Level; the Master edits tier names, the Level each starts at and the benefits text on the website (Admin, Member tiers). Benefits are a description only |
| **Top rated** (badge), **Leaderboard** | Customer app vendor cards show the Top rated badge; the customer app Account menu has the Leaderboard screen (best-rated vendors, by service, with a My territory switch); the Master's Ranking page has the Leaderboard by category and territory |
| **Ranking** (Master page), **Pinned vendors** (Pin, Unpin), **Recommended** (sort) | Website, My franchise, Pinned vendors: franchise staff pin a few vendors of their own territory (the Master sets how many, Ranking, Franchise pins); they show first only to customers of that territory. Website, Admin, Ranking: the Master sets the score weights and the fine tuning (distance points per km, review smoothing, text, photo and repeat-reviewer weights, minimums, Leaderboard size), sees every vendor's score and pins up to 5 vendors to the top of the front page; the Customer app sorts by Recommended by default |
| **Service photo** (Add photo, Change photo, Remove photo) | Vendor app, Catalogue of services: one picture per service; shown on the shop page and as Most popular picture cards. The same three button names are used for the customer's profile photo on Edit profile (Customer app), shown on the Account profile card | Interface rule (Layout follows Grab, IMG_5776); approved by the user's "Next" 2026-12-16; built in migration 0059 |
| **General**, **Support**, **Booking ID**, **Share with others** | Customer app: the Account tab section titles; the short code of an order on its page (first 8 letters of the order id); the shop page sheet "Here's what you can do" | Interface rule (Account, order and shop page, Layout follows Grab, IMG_5771, 5778 to 5782); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Grab parity E4 to E6 |
| **Catalogue**, **Ways to earn**, **Vouchers** | Customer app Rewards tab: the list of vendor vouchers you can claim with coins; the cards for each active coin rule; the Vendor app screen where a vendor makes vouchers and redeems a customer's code | Release 1.5 "vendor vouchers priced in coins that the vendor scans in store" and Interface rule (Rewards, IMG_5791 and 5792); approved 2026-12-16 (user instruction "Do E2 - E8, no questions"); built in Release 1.5 coin vouchers and Grab parity E8 |
| **Show on map**, **All vendors**, **Ordered before** | Look Around: the sheet that picks which vendors the map and list show (All vendors, Favourites, Ordered before); Favourites is the existing name | Interface rule (IMG_5764); same approval |
| **Services**, **Products**, **Stock**, **Edit service**, **Edit product**, **Move to Products** | Vendor app, Account menu: the two item screens; how many of a product are left; the buttons that change an item or turn a service into a product. Customer app and website shop page: the two parts Services and Products | Offer type service or product, with stock (section 6) and "a catalog of services and products" (Release 1); approved 2026-12-30; built in migration 0110 |
| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **New order alarm** | Kitchen / BackStore: the slide toggle at the top left that turns the ringing for New orders off and on, shown with a bell icon in place of the words | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Close Empty Tab** | Kitchen / BackStore in landscape: the button beside Settings that folds every empty list someone opened by hand | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Declined** | Kitchen / BackStore: the list of orders the shop declined while they were New, kept for 24 hours, read only | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built (migration 0114) |
| **Invite shop staff**, **Join shop**, **Leave shop**, **Restaurant** | Vendor app, Team screen: the button that invites Shop staff; Kitchen / BackStore: the buttons Shop staff tap to accept an invitation or to leave; website, Admin, Categories: the slide toggle that makes shops of a category see Kitchen (on) or BackStore (off) | Same section and "Who uses what", Shop staff; approved by the user 2026-12-30; built (migration 0113) |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; the Vendor rules page exists with currency and delivery fee only (2026-12-30), the rest is not built yet |
| **Options** (option group, choice, Pick one, Pick several, Extra price) | Vendor app, add or edit a service or product: groups of choices, each choice with its own extra price. Customer app: Choose options, Add to order. Website shop page: the options of each item | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built (migration 0112) |
| **Delivery fee**, **Fixed fee**, **By distance** (Starting price, Price per km), **Free delivery over**, **Delivery distance limit**, **Minimum order**, **Vendor may change delivery fee** | Vendor app, Account, Delivery fee; website, My franchise, Vendor rules (one fee for all vendors, or one vendor); customer app, the line above the total | Same section; approved 2026-12-30; built (migration 0112) |
| **Address details** | Customer app, order screen and order page: the building, floor and a note on a delivery; read by the vendor (Vendor app, order page) and the assigned driver (Driver app, job page) | "Address details" (section 7); approved by the user 2026-12-30; built (migration 0119) |
| **Find a driver**, **Connect Lalamove**, **Lalamove driver**, **Lalamove** (toggle), **Lalamove price**, **Vehicle**, **Cancel driver** | Vendor app: the order button that books an outside driver, the page for the vendor's own Lalamove account, the third Delivery fee choice, the vehicle choice and the button that cancels a booked driver; website, Country settings: the slide toggle per Country | "Hire a platform driver per job" (Release 4) and docs/superpowers/specs/2026-12-30-lalamove-delivery-design.md; approved by the user 2026-12-30; not built yet |
| **Shop currency**, **Currencies offered**, **Exchange rate**, **Vendor may change currency** | Vendor app, Account, Shop currency; website, Admin, Country settings (Currencies offered, Exchange rate); website, My franchise, Vendor rules (default for new shops, the switch, one vendor) | Section 7, Release 1, Foundation, Prices; approved 2026-12-30; built (migration 0111) |
| **Upload products** | Vendor app and website: adding products from a file | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |

**Website menu names that already exist and stay as they are** (the plan does not name them): Overview, Beta, Franchises and staff, Territories and plans, Categories, Fee plans, Pro and plans, Billing report, Affiliates, Rewards, Order rules, Request now and reminders, Safety and help, Invitation campaigns, Theme.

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
  - **Vendor app (partner app):** shop and catalog management, schedule and online/offline switch, Request now job alerts, orders, chat, On my way with background location, proof of delivery, earnings, coupons, contests, invites, Pro tools and Team. Someone who signs in here with a driver's phone number is sent to the Driver app.
  - **Driver app (apps/driver, decided 2026-12-31):** team drivers sign in with their own phone number, tap Join Team and see only jobs assigned to them; freelance platform drivers come next (section 14).
  - One login system for both: the same phone number works in both apps for someone who is both a customer and a vendor. Separate store listings, icons and push setups.
- **Web admin:** Next.js, one app serving the Master admin and the lean franchise dashboard in Release 1, themed per franchise for White-label plans, plus white-label booking pages on subdomains and the public web shop pages (`/s/<shop-name>`).
- **Backend:** Supabase on a paid plan in production, with separate test and live projects.
- **Map:** `react-native-maps` with Google Maps. Animated pins and boost highlights use Reanimated and Skia.
- **Lists and chat:** FlashList. **Data and forms:** TanStack Query, React Hook Form and Zod.
- **Translations:** i18next, with Thai and English at launch.
- **Push:** Expo Notifications. **Payments:** Stripe Billing for vendor and franchise fees (Release 1.1, after the free beta), and Stripe Connect with PromptPay and cards for in-app payments (Release 2).
- **Operations:** EAS Build and Update, Sentry, PostHog, and GitHub Actions running tests on security rules.
- **Interface rule:** slide toggles replace check marks everywhere (filters, settings, online/offline). Colours, spacing, sizes and fonts come only from the shared design tokens. The seven brand colours (brand colour, text on it, background, cards, lines, text, soft text) are set by the Master for the platform and by white-label franchises for their area (website: Appearance); the database refuses colours below WCAG AA contrast. Layout and navigation follow Grab: bottom tabs (customer Home, Activity, Messages, Rewards, Account; provider Home, Jobs, Orders, Messages, Account) and a home screen made of widgets that admins switch on and order (website: Appearance, Home sections), including a wallet strip and a promo carousel (website: Promos). The Account tab follows Grab too: profile card, Favourites, Saved places, Payment methods, Help Centre, Safety Centre (SOS with emergency numbers the Master sets, emergency contacts) and Settings. "Sign out" ends only this phone or browser; "Log out of all devices" ends every session. Default brand colour #0B4F63 (deep teal, 2026-12-31; before #1494B8). **Look settings (2026-12-31, decided by the user):** everything about the look is a setting on the website page Appearance, for Everyone, for one Country, or for one white-label franchise: Home sections, Buttons on Home, Pictures and icons, Colours, Text and Boxes. Home sections and Text are for Everyone or a white-label franchise only. The apps read them when they open. No round fields or buttons by default: Corners start at 4.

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
- **Address details:** on an order that is delivered the customer may write the building, floor and a note (at most 300 letters), when ordering or later on the order page, until the order is On my way. The vendor sees it only after accepting, a driver only while the job is assigned to them; Shop staff, the franchise and the Master do not see it.
- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it (the slide toggle **New order alarm**, top left, turns the sound and vibration off; opening the app again turns it back on); then Preparing, Ready, driver, On my way, done. Each card in New and Preparing shows a big number, its place in the queue: 1 is the oldest order that is not Ready yet; when an order becomes Ready (or is declined or cancelled) the ones behind it move up (decided 2026-12-31 by the user). Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded; the button **Close Empty Tab** beside Settings folds the empty lists that were opened by hand. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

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
- **Vendor's own drivers and team (Vendor Pro "Team"):** vendors invite their staff or drivers by phone or QR into the Driver app; assign each order to themselves or a team member; team members see only jobs assigned to them; the customer sees the assigned driver's name, photo and live pin; the vendor sees the team on a map with busy/free status and completed jobs; same proof of delivery.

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
- Three products: a customer app and a vendor app (both mobile), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30 (apps/store), and a fifth, the Driver app, on 2026-12-31 (apps/driver).
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).

## 11. My calls (please check)
- **Google Maps** over MapLibre, for better place search.
- **Phone-number login** with an SMS code, which adds a small SMS cost per login.
- **Stripe** for vendor and franchise fees from the paid launch (Release 1.1) and Stripe Connect later, since it supports PromptPay in Thailand.
- **Time-slot booking in Release 1**, so the "shows up" guarantee and free rescheduling have something to apply to.
- Alerts watch saved places, not the phone's live location.
- A simple **Master admin web app in Release 1**, instead of editing data in the Supabase dashboard.
- White-label at launch means branding inside the shared app and web; separate store apps only as a later premium add-on.
- Vendor's own drivers in Release 1.5 (hiring platform drivers was in Release 4 and was moved forward on 2026-12-31).
- Every vendor gets the shop front, cart and web shop page; Pro adds shop themes and stats.
- Single-level affiliates, organizers selling only their own tickets, vendor-only selling until Release 6, and broadcast dispatch for drivers.

## 12. Left to the builder
The starting category list and icons (visual design is decided: Grab-style layout, see the interface rule), seed data, pagination, exact rate limits and caps, the layout of the schedule editor, and the text of notifications.

## 13. Risk to watch
Release 1 is still substantial: the marketplace, Request now with live tracking, chat, the franchise layer and white-label branding. Background location needs careful app-store permission wording to pass review. If time runs short again, the next items to move to Release 1.5 are vendor coupons, favourite notifications and the white-label booking pages (keep in-app branding).

## 14. Open decisions (not decided yet)
- **Driver app. DECIDED 2026-12-31 by the user:** a separate Driver app now, for the shop's own drivers and for freelance drivers (this replaces the decision of 2026-12-15 to keep driver mode inside the vendor app). Build order: 1 the Driver app with the finished driver screens, driver mode taken out of the vendor app (built 2026-12-31); 2 a ring for a new job, job cards, map and directions to the customer; 3 freelance sign-up with vehicle and documents, approved by the Master or Franchise on the website; 4 Online / Offline and Find a driver; 5 driver earnings. **Still open, before step 3:** who holds the cash (proposal: the driver pays the shop at pickup, collects the full amount from the customer and keeps the delivery fee); the place of an online driver is needed to find the nearest one but may never be shown outside an active order (section 2); Thai labour-status and insurance rules (Release 4) need a lawyer's answer; Find a driver is also Lalamove's button (proposal: own drivers first, Lalamove second).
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
- Colours and box shapes stay admin-editable (Appearance); sizes, weights and the page layout follow Grab.
- Boxes (changed 2026-12-31 by the user: no round corners): Corners 4 for buttons, fields, chips, pictures and cards, a soft shadow, card lines on, main button 52 tall, full width. The Master changes Corners (0 to 28, 28 is fully round), Shadow, Card lines, Button height and Spacing in Appearance, Boxes. Padding 16; small button 32; search bar 40; chip 36; list row about 52; tag radius 6; screen padding 16.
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
- Country button (2026-12-31): the first row of the header shows the country; tapping it lists the Countries that have a franchise. A signed-in customer moves to a franchise of that Country and everything per Country follows (Country banner, currency, vendors, offers, colours). With an open order or request the change is refused with a message until it is finished.
- Header: a slim bar in the Header colour with four parts in one row: Scan button, the search field, Rewards button (the coins), Account button (the profile picture). No greeting. The white area starts straight under the bar (no overlap, no round corners). The vendor app Home keeps its greeting and rounded sheet.
- Services: two rows of five that swipe sideways, one dot per page. A big picture with no box, the name in 14 regular. Every category, then All. No section title.
- Shortcut cards: the Home widget Request now (website: Appearance, Home sections) now shows two cards side by side, Request now and Look Around. The wallet strip stays its own widget.
- A section title that has a link (Nearby, Recent orders, vendor Home) shows a small arrow button (shape from Corners) right after the title instead of "See all" text, in both apps.
- Near you (Grab parity B, IMG_5759): two columns of the closest Vendors, each a card with a photo, the name over two lines, stars and price, and the type with the distance.
- Notification prompt: a new Home widget (website: Appearance, Home sections, switched on by default, after Promos; migration 0053). A signed-in customer whose phone notifications are off sees a card with a Turn on button; it asks the phone for permission and saves the push token, or opens the app's page in the phone's Settings when the phone will not ask again.
- Floating Request now button: a button at the bottom right above the tabs (shape from Corners; on or off in Buttons on Home); the Home widget Request now switches it together with the two Shortcut cards.
- Look Around filters (Grab parity C1, IMG_5762 and IMG_5763): they open as a bottom sheet over the map with the groups in a list on the left (Categories, Radius, Show, Type, Price, Rating, Sort by) and the choices of the picked group on the right; Reset filters and Show results stay at the bottom. Same filters and same words as before. Choices stay slide toggles, chips and the radius slider (project rule 4), not Grab's round radio buttons.
- Search (Grab parity C2, IMG_5761): the Home search field opens a Search page: back arrow, a grey search field, Services as a sideways row, Popular searches as chips. Typing and pressing search opens Look Around on the vendors whose name or service contains the text (shown as a chip that clears it). Popular searches are the services with the most vendors near the person; searches are not recorded.
- Show on map (Grab parity C3, IMG_5764): Look Around has a third button that opens a sheet with three cards: All vendors, Favourites, Ordered before. The map and the list then show only those vendors (a guest is sent to Sign in for the last two).
- Activity (Grab parity E1, IMG_5770 and 5773): the Activity tab has a big title with a History button, a sideways row of cards (Coins with a link to Rewards, My requests), and Recent: the five latest orders (open ones first) with the shop's service picture, name, date, status and price; a finished order has a Rebook link that opens the shop's order screen. History opens Activity History: every order with a Chip per service the person has ordered from. Not built: coins earned on a row (no per-order coin data), a route or item summary instead of the shop name.
- Messages (Grab parity E2 and E3, IMG_5773 to 5775): the Messages tab has a big title, two pinned threads (Latest updates opens your notifications, Offers opens the promos the Master and Franchise already send), then every vendor chat, and a round New chat button that opens Look Around (a chat starts from a Vendor). No new table: notices are the existing notifications and offers are the Home promos. Notices are sent from the website (Master: Notices, Franchise: Franchise notices; at most 3 a day for each audience, in English and Thai), reach each customer as a notification, and a customer can delete one with Delete (migration 0057).
- Order and shop page (Grab parity E4 and E5): the order page shows a Booking ID with a Share button; the shop page has Share and More chips, and More opens "Here's what you can do" (Share with others, Follow this shop). Look Around has a sideways chip row (Available now, Verified only, Top rated, Lowest price) that switches the same filters as the Filters sheet. Vendor cards carry an Offer tag when the vendor has a usable coupon, and a shop's best sellers carry a Most popular tag (migration 0058). Services can carry a Service photo (migration 0059): it shows on the shop page, and a shop's best sellers that have a photo also show as Most popular picture cards; Favourites shows picture cards with the shop photo. While the vendor is on the way, the order page also shows a map with the vendor's live pin and the customer's own position joined by a straight line (the customer's position stays on the phone). A road route (patches 271-272, migration 0077) follows the roads once the Master switches Show road route on order page on for a Country and the Google key is set; otherwise the straight line stays.
- Account and Favourites (Grab parity E6 and E7, IMG_5781 to 5783): Account is grouped General, Support and More, and the Rewards row shows your coins. Favourites are grouped by service with a round arrow to Look Around. Account shows Coins and Level pills under the profile card. Not built: big pictures on Favourites, saved payment cards (Release 2).
- Rewards (Release 1.5 vouchers and Grab parity E8, IMG_5791 and 5792): two toggles, Catalogue (vendor vouchers priced in coins, claimed with coins, shown as a QR and a code) and Ways to earn (one card per active customer coin rule). The Vendor makes vouchers and redeems the code on the Vouchers screen (migration 0054, 0055). The Vendor redeems by scanning the QR with the camera (Vouchers, Scan with camera) or by typing the code. Coins only, no money moves.
- Offer tag on Vendor cards: shows "Offer · N% off" for a Vendor with a live discount (migration 0074); a Vendor with only a coupon keeps the plain "Offer" tag. Service badge (migration 0075) and the promo hero layout are built (Grab IMG_5757 and 5758): a Hero promo with a picture shows the picture, then its title with a round chevron and its text line, and the other promos sit in a sideways row of cards under it; a Hero with no picture, or a Home with no Hero, keeps the one-card carousel. Not built yet: Master-typed badge text such as "MEGA".

