# Lalamove delivery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Vendor books a Lalamove driver, from their own Lalamove account, for a paid delivery order, and may charge the Customer Lalamove's own price.

**Architecture:** Postgres decides every permission and state change. Edge Functions are the only code that reads a Vendor's key or calls Lalamove (pattern: `route-eta`, keys as in migration 0108). Lalamove's updates come in through one Edge Function (pattern: `stripe-webhook`) and a timer re-checks open bookings.

**Tech Stack:** Supabase (Postgres, Vault, Edge Functions on Deno), Expo / React Native, Next.js, TypeScript, zod, vitest with PGlite.

**Spec:** `docs/superpowers/specs/2026-12-30-lalamove-delivery-design.md`

## Global Constraints
- Do not start Task 2 or later until Lalamove answers question 1 of the spec (one app booking for many shops). Task 1 is useful without Lalamove.
- Migrations 0111 and 0112 are on TEST first. Migration numbers below start at 0113 and patch numbers at 305: use the next free ones, another session may have taken them. Copy functions from their NEWEST migration.
- Every change is a safe-patch in `.patch-backups/` built with `_patchlib.Patch`, run as `cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/<file>.py`. Show the user each patch and wait for approval. The user commits and pushes (`scripts/update_version.py "message" --minor`); add the readme.txt entry under "== Unreleased ==" first. This replaces the usual commit step.
- Names, exactly: Find a driver, Connect Lalamove, Lalamove driver, Lalamove, Lalamove price, Vehicle, Address details, Cancel driver. Any other new name: stop and ask.
- Slide toggles, never check marks. Tokens and `packages/ui` components only. All wording goes in `packages/i18n` (English and Thai) and messages through `app.queue_message`.
- No city, vehicle, price, currency or country code list in code: they come from Lalamove's `GET /v3/cities` and the `countries` table.
- Hosts: `https://rest.sandbox.lalamove.com` and `https://rest.lalamove.com`. `pk_test` keys use the first, `pk_prod` the second.
- Never log or return a key, secret, Customer phone or exact place.
- Keep Chrome, Safari, Firefox and Edge working on the website.

## Review Focus
1. Double tap, or the answer lost after Lalamove accepted: one booking only, shown as "checking". (Task 5)
2. Updates twice, late or out of order (COMPLETED before PICKED_UP): right final state, one message to the Customer. (Task 6)
3. Customer cancels at the moment the Vendor books: one of the two is refused, never both accepted. (Task 4)
4. Shop currency differs from the Country's currency, or a price has decimals (Singapore, Malaysia) or none: exact minor units or a refusal, never a wrong amount. (Tasks 3 and 7)
5. The Vendor removes or changes the key while a driver is under way: refused until the booking ends. (Task 2)

---

### Task 1: Address details and sharing agreement
**Files:** Create `supabase/migrations/0113_address_details.sql`, `packages/db-tests/src/addressDetails.test.ts`. Modify `apps/customer/app/order/[vendorId].tsx`, `packages/supabase/src/orders.ts`, `packages/types/src/orderView.ts`, vendor `src/components/JobCustomer.tsx`, `apps/vendor/app/orders/[id].tsx`, `packages/i18n/src/messages/{en,th}.ts`.

**Interfaces - Produces:** table `order_address(order_id pk, details text 1..300, share_with_driver boolean not null default false)`; `public.set_order_address(p_order uuid, p_details text, p_share boolean) returns void` (Customer of the order only, status requested or accepted); TS `orders.setAddress(orderId, { details, share })`.

- [ ] Write failing tests: Customer saves and reads own row; another Customer gets `not allowed`; the Vendor reads 0 rows at `requested` and 1 at `accepted`; an assigned Team driver reads it, an unassigned one does not; 301 letters refused; a pickup order refused with `address details are for delivery orders`.
- [ ] Run `cd ~/Desktop/lelelolo && npx vitest run --root packages/db-tests addressDetails`. Expected: FAIL, function does not exist.
- [ ] Write the migration. Read rule: the same condition as `private_loc_vendor_after_accept` (0048) plus the Customer.
- [ ] Customer order screen: for delivery, an Address details field and a ToggleSwitch "Share my phone number and place with the driver". Saved right after `place_order`; if saving fails the order page asks for it again.
- [ ] Run the test, `npm run typecheck`, `npm test`. Expected: PASS.

> **Task 1 is built (2026-12-31, patch 333, migration 0119).** It differs from the text above: the driver screen is in apps/driver; `set_order_address(p_order, p_details)` and `orders.setAddress(orderId, details)` have no sharing argument. The slide toggle that shares the customer's phone and place with an outside driver moves to Task 5, where it is first used, as a column on `order_address`. Empty text removes the details.
> **Before Task 2:** migrations 0113 to 0119 are taken, so the numbers in Tasks 2 to 7 move up. Read Kitchen / BackStore (0113, 0114: ready_at, declined_at, Shop staff) and the Driver app plan (MASTER_PLAN section 14) first: Find a driver is shared with freelance drivers.

### Task 2: Country toggle and Connect Lalamove
**Files:** Create `supabase/migrations/0114_lalamove_connect.sql`, `supabase/functions/_shared/lalamove.ts`, `supabase/functions/lalamove-connect/index.ts`, `packages/db-tests/src/lalamoveConnect.test.ts`, `packages/db-tests/src/lalamoveClient.test.ts`, `packages/supabase/src/lalamove.ts`, `apps/vendor/app/connect-lalamove.tsx`. Modify `apps/web/src/app/admin/countries/page.tsx`, the vendor Account tab, i18n.

**Interfaces - Produces:**
- `countries.lalamove_on boolean not null default false`.
- `lalamove_accounts(vendor_id pk, api_key text, vault_secret_id uuid, key_last4, vehicle text, hook_id uuid unique default gen_random_uuid(), updated_at)`, no direct access for apps.
- SQL for the app: `my_lalamove() returns jsonb {available, connected, key_last4, vehicle}`, `set_lalamove_vehicle(p_vehicle text)`, `remove_lalamove()`. Service role only: `lalamove_save(p_vendor, p_key, p_secret, p_vehicle)`, `lalamove_account(p_vendor) returns jsonb {key, secret, market, vehicle, hook_id}`.
- `_shared/lalamove.ts`: `signRequest(secret, time: string, method, path, body): Promise<string>`; `lalamoveFetch(account, method, path, data?): Promise<{ status: number; data: unknown } | { status: 0 }>` (0 = no answer in 10 seconds); `parseCities(data): { city: string; vehicles: { key: string; label: string }[] }[]`.

Signature text (Lalamove guide): `${time}\r\n${method}\r\n${path}\r\n\r\n${body}`, HMAC SHA-256, lowercase hex. Header `Authorization: hmac ${key}:${time}:${signature}`, `Market: <countries.code>`, `Request-ID: <uuid>`.

- [ ] Write failing tests: `signRequest` equals Node's `createHmac('sha256', secret)` over the exact text above; Master sets the toggle, Franchise and Vendor cannot; toggle off gives `available: false`; the secret appears in no app-readable answer; `lalamove_account` refused for a signed-in user; `remove_lalamove` during an open booking fails with `a driver is still booked` (the booking table comes in Task 4: write this test there).
- [ ] Run both files. Expected: FAIL.
- [ ] Implement. `lalamove-connect` takes `{ key, secret, vehicle? }`, calls `GET /v3/cities`, saves only on 200, then sets the update address with `PATCH /v3/webhook` to `.../functions/v1/lalamove-webhook/<hook_id>`. A refused key answers `this key does not work`.
- [ ] Screen: steps for the company account, key, secret, Vehicle chips from the city list, Remove, and the warning that connecting replaces the update address of another system. Pattern: the Translation service key box (bullets plus last 4).
- [ ] Country settings: ToggleSwitch "Lalamove". Pattern: Show road route on order page (0077).
- [ ] Run tests, typecheck, `npm test`. Expected: PASS. Then connect a real `pk_test` key on TEST.

### Task 3: Ask Lalamove for a price
**Files:** Modify `_shared/lalamove.ts`, `packages/db-tests/src/lalamoveClient.test.ts`. Create `packages/db-tests/src/fixtures/lalamove/*.json` from real sandbox answers with names, phones and keys replaced.

**Interfaces - Produces:** `quotationBody({ vehicle, language, from, to }): object` with `from`/`to` `{ lat, lng, address }`; `parseQuotation(data, currency): { ok: true; quotationId; priceMinor: number; currency: string; expiresAt: string; stopIds: [string, string] } | { ok: false; reason: 'currency' | 'unreadable' }`; `lalamoveProblem(status, data): 'wallet_empty' | 'not_covered' | 'key_refused' | 'no_answer' | 'refused'`.

- [ ] Write failing tests: `"80"` THB gives 8000; `"13.7"` MYR gives 1370; `"900"` JPY gives 900 (use the repo's currency digits, `packages/types/src/money.ts`); currency other than asked gives reason `currency`; 402 gives `wallet_empty`; 401 gives `key_refused`; 0 gives `no_answer`; coordinates are sent as text.
- [ ] Run. Expected: FAIL. Implement. Run. Expected: PASS.

### Task 4: Booking rules in the database
**Files:** Create `supabase/migrations/0115_order_deliveries.sql`, `packages/db-tests/src/orderDeliveries.test.ts`.

**Interfaces - Produces:**
- `order_deliveries(id, order_id, vendor_id, company text default 'lalamove', state text check in ('booking','checking','looking','coming','picked_up','delivered','no_driver','cancelled','failed'), vehicle, quotation_id, price_minor, currency, outside_id text unique, share_link, driver_name, driver_phone, driver_plate, problem, last_event_at, created_at, ended_at)`. Open states: booking, checking, looking, coming, picked_up. Partial unique index: one open row per order.
- `find_driver_check(p_order uuid) returns jsonb {allowed, reason}`; reasons: `not_available, not_connected, not_delivery, not_accepted, not_paid, not_shared, assigned, already_booked`.
- `start_delivery(p_order, p_vehicle, p_quotation, p_price_minor, p_currency) returns uuid` (Vendor; locks the order row; inserts `booking`).
- `finish_booking(p_delivery, p_outside_id, p_share_link, p_state, p_problem)` (service role).
- `my_order_delivery(p_order) returns jsonb`: the Vendor sees price and driver phone; the Customer sees state, driver name, plate and share_link only.

- [ ] Write failing tests: each reason above; an allowed order returns `{allowed: true}`; two `start_delivery` calls give one row and `already_booked`; Customer cancel with an open booking fails with `ask the shop to cancel the driver first`; Vendor cancel fails with `cancel the driver first`; both cancels work after the booking ends; `start_delivery` on a cancelled order fails; `assign_order` fails while a booking is open; another Vendor is refused; the Customer's answer has no price; `mark_paid` works on an accepted delivery order and still fails on an accepted non-delivery order; the Task 2 `a driver is still booked` test.
- [ ] Run. Expected: FAIL.
- [ ] Implement. Cancelling and assigning are stopped by one new `before update` trigger on orders (pattern `app.guard_assignment`, 0048), which also locks out the race because both paths lock the order row. `mark_paid`: copy from 0014, allow `accepted` when `fulfilment = 'delivery'`.
- [ ] Run, then the whole db-tests package. Expected: PASS.

### Task 5: Find a driver and Cancel driver
**Files:** Create `supabase/functions/lalamove-order/index.ts`, `apps/vendor/src/components/FindDriver.tsx`, `packages/types/src/orderDelivery.ts` and its test. Modify `_shared/lalamove.ts`, `packages/supabase/src/lalamove.ts`, `apps/vendor/app/orders/[id].tsx`, i18n.

**Interfaces - Consumes:** Tasks 2 to 4. **Produces:** Edge Function body `{ action: 'price' | 'book' | 'cancel', orderId, vehicle?, quotationId?, priceMinor? }`; `orderBody({ quotationId, stopIds, sender, recipient, note, bookingId })` with `isPODEnabled: true` and `metadata.bookingId`; `toE164(phone, phoneCode): string | null`; TS `priceRise(priceMinor, paidFeeMinor): number` (0 when not higher).

- [ ] Write failing tests: `toE164('0812345678', '+66')` is `+66812345678`; `toE164('66812345678', '+66')` is `+66812345678`; `priceRise(9000, 8000)` is 1000 and `priceRise(7000, 8000)` is 0; `lalamoveFetch` status 0 after booking leaves state `checking`, not `failed`; `wallet_empty` leaves `failed` and the order can be booked again; a price different from the confirmed one is not booked and the new price is returned.
- [ ] Run. Expected: FAIL. Implement: `book` calls `start_delivery` first, then Lalamove, then `finish_booking`. `cancel` calls `DELETE /v3/orders/{id}` first; 409 answers `Lalamove no longer allows cancelling`.
- [ ] `FindDriver` card, only while no Team driver is assigned: Vehicle chips, Lalamove's price, the Delivery fee paid. On a rise: "Pay the difference" and the existing "Ask for an extra charge" filled with the amount; after approval the price is asked again. After booking: driver, state, Cancel driver. Colours and text from tokens.
- [ ] Sandbox run on TEST: price, book, cancel, empty wallet, wrong vehicle. Also send the same `quotationId` twice and write in the spec whether Lalamove refuses it.
- [ ] Run tests, typecheck, `npm test`. Expected: PASS.

### Task 6: Automatic status and tracking
**Files:** Create `supabase/migrations/0116_delivery_updates.sql`, `supabase/functions/lalamove-webhook/index.ts`, `supabase/functions/lalamove-check/index.ts`, `supabase/setup/lalamove_cron.sql`, `packages/db-tests/src/deliveryUpdates.test.ts`. Modify `_shared/lalamove.ts`, `apps/customer/app/orders/[id].tsx`, `docs/TEST_CHECKLIST.md`.

**Interfaces - Produces:** `apply_delivery_update(p_event text, p_vendor uuid, p_outside_id text, p_status text, p_at timestamptz, p_driver jsonb, p_replaced_by text default null) returns text` (service role; answers `applied`, `duplicate`, `older` or `unknown`); `delivery_events(event_id pk, ...)`; `verifyUpdate(path, payload, account): Promise<boolean>`.

- [ ] Write failing tests, using the spec's status table: PICKED_UP moves accepted to on_the_way; COMPLETED ends at `done` with `completion_method = 'lalamove'` and 0 of our photos; COMPLETED without PICKED_UP also ends at `done`; the Customer gets exactly one message for COMPLETED, not three; same event twice is `duplicate`; an older time is `older`; EXPIRED leaves the order `accepted` and Find a driver allowed again; CANCELED after PICKED_UP leaves `on_the_way` and tells the Vendor; a replaced order continues under the new number; another Vendor's `outside_id` is `unknown`; a normal order still cannot be `done` without a photo; a wrong signature is refused.
- [ ] Run. Expected: FAIL.
- [ ] Implement. `app.enforce_order_rules`: the photo rule passes only when a `delivered` row exists for the order. Add `lalamove` to the `completion_method` check. The function walks the allowed states with a setting that keeps `app.push_on_order_status` quiet, then queues one message. New templates `delivery.looking_failed`, `delivery.cancelled`, `delivery.done` in English and Thai.
- [ ] Confirm the update signature text against a real sandbox update before trusting `verifyUpdate`. Deploy `lalamove-webhook` with `--no-verify-jwt`; it answers 200 to Lalamove's first empty call.
- [ ] `lalamove-check` every 2 minutes: asks Lalamove about open bookings with no news for 3 minutes, and settles `checking`. Pattern: `supabase/setup/push_webhook.sql` for the secret, `dispatch_cron.sql` for the timer.
- [ ] Customer order page: state line and a button opening `share_link`; Cancel order hidden while a booking is open, with "Ask the shop in chat to cancel". When a paid order is cancelled, both sides see the full amount to refund.
- [ ] Run tests, typecheck, `npm test`, then a sandbox run through every status. Expected: PASS.

### Task 7: Lalamove price
**Files:** Create `supabase/migrations/0117_lalamove_price.sql`, `supabase/functions/lalamove-price/index.ts`, `packages/db-tests/src/lalamovePrice.test.ts`. Modify `packages/types/src/delivery.ts`, `packages/supabase/src/{delivery,orders}.ts`, `apps/vendor/app/delivery.tsx`, `apps/customer/app/order/[vendorId].tsx`, `apps/web/src/components/DeliveryForm.tsx`, i18n.

**Interfaces - Produces:** `shop_delivery.mode` also allows `lalamove` (`franchise_delivery` does not); `app.delivery_quote` answers status `ask_lalamove` for it; `checkout_prices(id, customer_id, vendor_id, lat, lng, fee_minor, currency, expires_at, used_at)`; `place_order(..., p_checkout_price uuid default null)`; `DeliveryQuote` gains `priceId: string | null` and `expiresAt: string | null`.

- [ ] Write failing tests: choosing it while not connected fails with `connect Lalamove first`; with a shop currency other than the Country's it fails with `Lalamove uses another currency here`; an order with a fresh price locks that fee; expired, used, another Customer's, another shop's and another place's price are each refused with `the delivery fee changed`; Free delivery over gives fee 0 without asking Lalamove; the limit and minimum still apply; removing the account while this choice is active makes delivery `unavailable`; Fixed fee and By distance tests in `deliveryOptions.test.ts` still pass unchanged.
- [ ] Run. Expected: FAIL. Implement. `lalamove-price` needs a signed-in Customer and allows 20 prices per Customer per hour.
- [ ] Vendor screen: third Chip "Lalamove price", hidden fee fields, link to Connect Lalamove when not connected. Customer screen: when the price expired, show the new one and ask again.
- [ ] The website shop page shows "Delivery fee: Lalamove price".
- [ ] Run tests, typecheck, `npm test`. Expected: PASS.

### Task 8: Docs, coverage and first real deliveries
**Files:** Modify `docs/MASTER_PLAN.md` (Names table, section 7, Release 4, build order), `docs/STATUS.md`, `docs/TEST_CHECKLIST.md`, `readme.txt`.

- [ ] Update the four docs; the user re-uploads MASTER_PLAN to the claude.ai Project, then runs `cd ~/Desktop/lelelolo && python3 scripts/check-docs.py --mark-synced`.
- [ ] Run `cd ~/Desktop/lelelolo && npm run docs:check`. Expected: no WARN.
- [ ] Coverage check for Master, Franchise, Vendor, Customer, Driver, Affiliate / Reseller, Shop staff.
- [ ] With the user: one shop, its own live key and a small top-up, 5 real Bangkok deliveries: normal, price rise, no driver, cancel in time, cancel too late.
- [ ] Malaysia: add the Country and a payment method (own decision), then repeat with a Malaysian account.
