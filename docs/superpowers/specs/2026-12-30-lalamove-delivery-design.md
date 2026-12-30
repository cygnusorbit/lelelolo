# Lalamove delivery: design

Date: 2026-12-30. Status: APPROVED by the user 2026-12-30 ("okay proceed"). Nothing is built.
Plan lines followed: docs/MASTER_PLAN.md Release 4 "Hire a platform driver per job" ("Find a driver"); section 7 "Delivery fee and Minimum order"; Names table, Delivery fee and Country settings.

## Why
A Vendor with no free driver on their own Team should still be able to deliver. Lalamove supplies the driver, so lelelolo does not have to recruit platform drivers first.

## Goals
- A Vendor books a Lalamove driver for an accepted delivery order without leaving lelelolo.
- The Customer sees the fee before ordering and follows the delivery from the order page. The Customer needs no Lalamove account.
- The Vendor decides how the Customer's Delivery fee is worked out.
- It works in every Country where Lalamove's API works, with no city or vehicle type written in code.

## Non-goals
- lelelolo paying Lalamove or holding delivery money.
- A Lalamove driver collecting the order money in cash.
- Several stops in one trip, deliveries booked for later, Grab or other companies (the tables leave room for them).
- Recruiting platform drivers (stays in Release 4).

## Must never happen
- A Vendor pays for a driver they did not confirm.
- Two drivers are booked for one order.
- A Vendor's Lalamove key is shown, logged or sent to a phone.
- The Customer's phone or exact place goes to Lalamove without the Customer agreeing.

## Decided by the user (2026-12-30)
1. Each Vendor uses their own Lalamove company account, registered and topped up by the Vendor.
2. The Vendor chooses how the Delivery fee is set: their own price, or the Lalamove price.
3. Not only Bangkok: every Country Lalamove's API covers. Malaysia is wanted.
4. The Customer pays the Vendor one total (items plus Delivery fee). The Vendor's Lalamove wallet pays the driver. lelelolo never holds the money.
5. A price rise before booking: the Vendor pays it or asks the Customer with the existing extra charge.
6. Lalamove first. Delyva (Malaysia: Lalamove, GrabExpress and pandago through one account) is a later option, after a price check.

## Approaches considered
| | Trade-off | Result |
|---|---|---|
| A. Each Vendor's own Lalamove account | Vendor must sign up; lelelolo holds no money | **Chosen** |
| B. One lelelolo account | Easy for Vendors; lelelolo pays first and must collect; may need an account per Country | Rejected |
| C. Vendor books in Lalamove's own app and pastes the link | Quick; no automatic status | Rejected |

## What each role sees
**Master** (website, Country settings): a slide toggle, Lalamove, per Country. Off by default.
**Franchise** (website, Vendor rules): no new control. "Vendor may change delivery fee" also decides whether a Vendor may pick Lalamove price. A franchise cannot connect an account for a Vendor, and "one fee for all vendors" offers only Fixed fee and By distance.
**Vendor** (vendor app):
- Account, Connect Lalamove: short steps for getting a company account, key and secret, the usual Vehicle, a Remove button. After saving, only the last 4 letters show. Saving makes one free test call (the city list) and refuses a key that does not work.
- Account, Delivery fee: a third choice beside Fixed fee and By distance: Lalamove price. It can be picked only when connected.
- Order page: Find a driver beside Assign. It shows the Vehicle, Lalamove's price, and the Delivery fee the Customer paid, so a loss is visible before confirming. Then the driver's name, plate, phone and state, and Cancel driver while Lalamove still allows it.
**Customer** (customer app): Address details (building, floor, note) for a delivery, a slide toggle agreeing to share phone and place with the driver, the Delivery fee line, and Lalamove's tracking link on the order page.
**Driver** (Team): no change. Assign and Find a driver exclude each other on one order.
**Shop staff** (Kitchen / BackStore, not built): the same Find a driver button when that app exists.
**Affiliate / Reseller:** not involved.

## Delivery fee rules
- Fixed fee and By distance work as today. The Vendor carries any difference from Lalamove's real price.
- Lalamove price: lelelolo asks Lalamove at checkout with the Vendor's account and usual Vehicle. The server saves the answer; the order may use it only for the same shop, Customer and place, and only before it expires (Lalamove holds a price for 5 minutes). When it expired, the new price is shown and the Customer confirms again.
- The fee is locked with the order, as today. The Vendor books later at a new price. If it is lower the Vendor keeps the difference. If it is higher, nothing is booked yet: the Vendor pays the difference, or uses "Ask for an extra charge" (order_extras, migration 0003), which counts only when the Customer approves. After approval and payment the price is asked again. If the Customer declines, the Vendor pays the difference, uses the Team, or cancels with a full refund. This applies to all three Delivery fee choices.
- Free delivery over, Delivery distance limit and Minimum order apply to all three choices.
- When Lalamove does not answer, or the place is not covered, the Customer is told delivery is not available now and can choose pickup. The app never swaps in another fee silently.
- Lalamove price needs the shop currency to be the currency Lalamove uses in that Country. Otherwise it cannot be picked.

## Booking rules
- Find a driver appears only when: the Country's toggle is on, the Vendor is connected, the order is a delivery in state accepted, the shop and Customer are in a covered area, the Customer agreed to share, no Team driver is assigned, and no other booking is open.
- The order must be marked paid before booking. Cash on delivery stays with the Vendor or the Vendor's Team. Today mark_paid (migration 0014) refuses until the job has started, so it must also allow an accepted delivery order.
- An order can have several bookings over time but only one open. The booking row is saved before Lalamove is called, so a double tap or a lost answer cannot book twice. A lost answer is shown as "checking", never as failed, until Lalamove has been asked.
- An empty wallet, an uncovered place or a refused key each give their own clear message.

## Status
| Lalamove | lelelolo order | Vendor and Customer see |
|---|---|---|
| ASSIGNING_DRIVER | accepted | Looking for a driver |
| ON_GOING | accepted | The driver is coming to the shop |
| PICKED_UP | on_the_way | On my way, with the tracking link |
| COMPLETED | done | Delivered |
| EXPIRED, REJECTED | accepted | No driver found: try again, use the Team, or cancel |
| CANCELED | accepted | The driver was cancelled: same choices |

- Today an order needs arrived, started, one of our proof photos and the 4-digit code to finish. A Lalamove driver has none of these. A server-only step finishes the order with completion method "lalamove" and Lalamove's own proof (requested on every booking). The normal rules do not change for anyone else.
- If the parcel was picked up and then cancelled, the order stays on_the_way and the Vendor is asked to act; it does not jump back.
- Updates can arrive twice or out of order: each is applied once, and an older one never replaces a newer one. A replaced Lalamove order is followed to its new number.
- A check on a timer asks Lalamove about open bookings, in case an update never arrives.
- Messages go through the existing message templates (English and Thai).

## Cancelling
- While a booking is open the Customer cannot cancel alone; the page says to ask the shop in chat.
- Cancel driver calls Lalamove first and changes our side only when Lalamove agrees. Lalamove allows it while looking for a driver, or within 5 minutes of a match.
- The Vendor must cancel the driver before cancelling the order.
- Refund: when a paid order is cancelled because no driver was found or the Customer declined a price rise, the Vendor refunds everything, Delivery fee included, directly. The app shows both sides the amount; it cannot move the money.

## How it is built (builder's guide)
- Keys: Supabase Vault, following migration 0108. Readable by the server role only.
- Calls to Lalamove: Edge Functions only, following route-eta (the database decides permission; the function calls out). Updates: one Edge Function following stripe-webhook, with its signature checked, and a private address per Vendor.
- Host is the same for all countries; the Country's code goes in the Market header. Cities, vehicles and extras come from Lalamove's city list, kept for a day.
- New tables: the Vendor's connection, saved checkout prices, bookings (with a company column), received updates, and private address details. Address details follow order_private_location's privacy rules.
- shop_delivery.mode gains a third value and place_order takes a saved price. Both are in migration 0112, so take the newest version from the repo first.
- Times are UTC. Phones are sent in +66 / +60 form.
- Tests: database tests for every rule under "Must never happen", "Booking rules" and the status table; Lalamove answers are replayed from saved samples; then a sandbox run.

## Phases
0. Before building: apply 0111 and 0112 to TEST; get the answers under "To check with Lalamove".
1. Address details, sharing agreement, Lalamove toggle, Connect Lalamove.
2. Find a driver and Cancel driver on the sandbox (with Fixed fee and By distance).
3. Automatic status, tracking link, failures.
4. Lalamove price at checkout.
5. Real deliveries in Bangkok, then Malaysia (which also needs a payment method such as DuitNow; today only cash, bank_transfer and promptpay exist).
6. Later, separate design: Delyva for Malaysia.
Proposed place in the plan's build order: after 3 (Kitchen / BackStore with Manual).

## To check with Lalamove (partner.support@lalamove.com)
1. May one app book for many shops, each with its own account? The only API terms found are for the UAE and Saudi Arabia, and the UAE terms allow sharing credentials only with a software developer working for the account owner.
2. Is showing Lalamove beside another delivery company allowed?
3. Is a key limited to one Country? Is there one update address per account? If so, connecting lelelolo would replace the address of another system the Vendor already uses, and the page must warn about it.
4. Smallest top-up, and what a late cancellation costs.
5. Malaysia: is an unregistered solo seller accepted?

## Names
Approved by the user 2026-12-30: Find a driver, Connect Lalamove, Lalamove driver, Lalamove (toggle), Lalamove price (third Delivery fee choice), Vehicle, Address details, Cancel driver.

## Calls proposed by Claude and approved with the design
Paid before booking. Vendor keeps the difference when Lalamove is cheaper. Customer cannot cancel alone while a driver is booked. Lalamove price comes after normal booking works. Bangkok before Malaysia.

## MASTER_PLAN changes needed after approval
Names table (names above); section 7 Delivery fee (third choice, booking and cancelling rules, Country toggle); Release 4 (Lalamove moved forward, platform drivers stay); section 7 build order.
