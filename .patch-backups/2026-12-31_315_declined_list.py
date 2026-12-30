"""Patch 315 - Kitchen / BackStore: list Declined (migration 0114), one column per list in landscape, no back arrow after signing in again; plan, status, changelog and checklist.
Follows docs/MASTER_PLAN.md section 7, "Kitchen / BackStore". Asked for by the user 2026-12-31. Migration 0114 is only written, not applied. Needs patches 310 to 314.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_315_declined_list.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('315_declined_list')
p.superseded_if('apps/store/src/components/OrderLists.tsx', 'idsIn', '316')

p.create('supabase/migrations/0114_declined_list.sql', '''-- 0114: Kitchen / BackStore, the list Declined. Plan: section 7, "Kitchen / BackStore" (asked for by the user 2026-12-31).
-- An order the shop declined while it was New stays visible for 24 hours (change the interval in store_board). It is read only.
alter table orders add column declined_at timestamptz;
-- Older declines: cancelled by the vendor without a strike, because a strike is given only after accepting (0014).
select set_config('app.order_internal', '1', true);
update orders o set declined_at = o.cancelled_at where o.status = 'cancelled' and o.cancel_reason = 'vendor' and not exists (select 1 from vendor_strikes s where s.order_id = o.id);
select set_config('app.order_internal', '', true);

-- As in 0113, and it stamps declined_at (nobody can type it).
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor
       or new.ready_at is distinct from old.ready_at or new.declined_at is distinct from old.declined_at then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id or app.works_at(old.vendor_id) then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
      -- Declined: the shop said no while the order was still New. A later cancellation is not a decline.
      if old.status = 'requested' and new.cancel_reason = 'vendor' then new.declined_at := now(); end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;
-- As in 0113, plus the orders declined in the last 24 hours. A declined order has nothing to collect.
create or replace function public.store_board() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare shop uuid := app.my_shop(); v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = shop;
  if v.id is null or (v.id = auth.uid() and not app.has_shop(v.id)) then return null; end if;
  return jsonb_build_object(
    'shop_name', v.shop_name,
    'kitchen', coalesce((select c.is_restaurant from categories c where c.id = v.category_id), false),
    'is_vendor', v.id = auth.uid(),
    'drivers', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = v.id and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled'))) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = v.id), '[]'::jsonb),
    'orders', coalesce((select jsonb_agg(jsonb_build_object(
                          'id', o.id, 'status', o.status, 'created_at', o.created_at, 'ready_at', o.ready_at, 'fulfilment', o.fulfilment, 'driver_id', o.assigned_driver, 'declined_at', o.declined_at,
                          'collect_minor', case when o.fulfilment = 'pickup' and o.payment_method = 'cash' and o.status <> 'cancelled' then o.locked_price_minor + o.approved_extras_minor end,
                          'currency', o.currency,
                          'items', (select jsonb_agg(jsonb_build_object('title', i.title, 'quantity', i.quantity, 'choices', (select coalesce(jsonb_agg(c->>'title'), '[]'::jsonb) from jsonb_array_elements(i.choices) c)) order by i.title, i.id)
                                    from order_items i where i.order_id = o.id)) order by o.created_at)
                        from orders o where o.vendor_id = v.id and app.is_store_order(o)
                          and (o.status not in ('done', 'cancelled') or o.declined_at > now() - interval '24 hours')), '[]'::jsonb));
end $$;
''')

p.replace_once('apps/store/app/settings.tsx',
'''import Constants from 'expo-constants';
import { Redirect, useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Text } from 'react-native';
''',
'''import Constants from 'expo-constants';
import { useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Text } from 'react-native';
''')

p.replace_once('apps/store/app/settings.tsx',
'''  const [error, setError] = useState<string | null>(null);
  const leave = async () => {
''',
'''  const [error, setError] = useState<string | null>(null);
  // Go back to the home screen under this one (it opens sign-in), so no second copy of it is stacked and no back arrow is left there.
  useEffect(() => { if (status === 'signed_out') router.dismissTo('/'); }, [status, router]);
  const leave = async () => {
''')

p.replace_once('apps/store/app/settings.tsx',
'''    setBusy(false);
    if (r.ok) router.replace('/'); else setError(r.message);
  };
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  return (
''',
'''    setBusy(false);
    if (r.ok) router.dismissTo('/'); else setError(r.message);
  };
  return (
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesWaiting, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
''',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''
/** One order in one of the four lists, with what can be done next: Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; onChanged: () => Promise<void> }) => {
''',
'''
/** One order in one of the lists, with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; onChanged: () => Promise<void> }) => {
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''    <Card>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm }}>
        <H2>{bookingId(order.id)}</H2>
        <Muted>{t('store.waiting', { count: minutesWaiting(order, nowMs) })}</Muted>
      </View>
''',
'''    <Card>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', columnGap: spacing.sm }}>
        <H2>{bookingId(order.id)}</H2>
        <Muted>{order.declinedAtMs === null ? t('store.waiting', { count: minutesSince(order.createdAtMs, nowMs) }) : t('store.declinedAgo', { count: minutesSince(order.declinedAtMs, nowMs) })}</Muted>
      </View>
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''      ) : null}
      {order.list !== 'new' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
      {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
''',
'''      ) : null}
      {order.list !== 'new' && order.list !== 'declined' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
      {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''
/** The four lists: side by side on a wide tablet, one at a time (picked with a chip) on a narrow screen. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
''',
'''
/** The lists: a tablet in landscape shows each list in its own column; a narrower screen shows one at a time, picked with a chip. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const ring = useRing(board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.railCard * storeLists.length;
  const nowMs = Date.now();
''',
'''  const ring = useRing(board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.orderColumn * storeLists.length;
  const nowMs = Date.now();
''')

p.replace_once('docs/MASTER_PLAN.md',
'''
Status: draft for approval · Last updated 2026-12-30 (vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''',
'''
Status: draft for approval · Last updated 2026-12-31 (Kitchen / BackStore has a Declined list; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **Invite shop staff**, **Join shop**, **Leave shop**, **Restaurant** | Vendor app, Team screen: the button that invites Shop staff; Kitchen / BackStore: the buttons Shop staff tap to accept an invitation or to leave; website, Admin, Categories: the slide toggle that makes shops of a category see Kitchen (on) or BackStore (off) | Same section and "Who uses what", Shop staff; approved by the user 2026-12-30; built (migration 0113) |
''',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **Declined** | Kitchen / BackStore: the list of orders the shop declined while they were New, kept for 24 hours, read only | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built (migration 0114) |
| **Invite shop staff**, **Join shop**, **Leave shop**, **Restaurant** | Vendor app, Team screen: the button that invites Shop staff; Kitchen / BackStore: the buttons Shop staff tap to accept an invitation or to leave; website, Admin, Categories: the slide toggle that makes shops of a category see Kitchen (on) or BackStore (off) | Same section and "Who uses what", Shop staff; approved by the user 2026-12-30; built (migration 0113) |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time (both decided 2026-12-31 by the user).

''')

p.replace_once('docs/STATUS.md',
'''
Last updated: 2026-12-30
Current version: 0.0.14
''',
'''
Last updated: 2026-12-31
Current version: 0.0.14
''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114, NOT yet applied to TEST; until then the list stays empty): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('docs/STATUS.md',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: run npm install, build the tablet app (bash scripts/dev-store-build.sh), try checklist items 96, 97 and 98; then Lalamove, then Auto.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: apply migration 0114 to TEST (needs the user's OK), finish checklist items 96, 97 and 98; then Lalamove, then Auto.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Decline a New order: it moves to Declined (migration 0114). Turn the tablet to landscape: each list has its own column. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''')

p.replace_once('packages/db-tests/src/harness.ts',
'''  await db.exec(migration('0113_kitchen_backstore.sql'));
  await db.exec(`
''',
'''  await db.exec(migration('0113_kitchen_backstore.sql'));
  await db.exec(migration('0114_declined_list.sql'));
  await db.exec(`
''')

p.replace_once('packages/db-tests/src/kitchenBackstore.test.ts',
'''  shop_name: string; kitchen: boolean; is_vendor: boolean; drivers: { driver_id: string; open_jobs: number }[];
  orders: { id: string; status: string; ready_at: string | null; fulfilment: string; driver_id: string | null; collect_minor: number | null; currency: string; items: { title: string; quantity: number; choices: string[] }[] }[];
};
''',
'''  shop_name: string; kitchen: boolean; is_vendor: boolean; drivers: { driver_id: string; open_jobs: number }[];
  orders: { id: string; status: string; ready_at: string | null; declined_at: string | null; fulfilment: string; driver_id: string | null; collect_minor: number | null; currency: string; items: { title: string; quantity: number; choices: string[] }[] }[];
};
''')

p.replace_once('packages/db-tests/src/kitchenBackstore.test.ts',
'''    expect((await db.query('select 1 from vendor_strikes')).rows).toHaveLength(0);
    expect(await told(ID.vendorA)).toContain('order.cancelled');
  });
''',
'''    expect((await db.query('select 1 from vendor_strikes')).rows).toHaveLength(0);
    expect((await board(mint))!.orders).toMatchObject([{ id, status: 'cancelled', collect_minor: null, items: [{ title: 'Noodles' }] }]); // the list Declined
    expect((await board(mint))!.orders[0]!.declined_at).not.toBeNull();
    expect(await told(ID.vendorA)).toContain('order.cancelled');
  });

  it('Declined holds only orders declined while New, for 24 hours', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const [byVendor, byCustomer, afterAccepting] = [await place(), await place(), await place()];
    await as(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${byVendor}'`); // Decline in the vendor app
    await as(db, ID.custA, `update orders set status = 'cancelled' where id = '${byCustomer}'`);
    await answer(mint, afterAccepting, true);
    await as(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${afterAccepting}'`);
    expect((await board(mint))!.orders.map((o) => o.id)).toEqual([byVendor]);
    expect(await answer(mint, byVendor, true)).toContain('illegal order transition');
    expect(await errorOf(db, ID.vendorA, `update orders set declined_at = null where id = '${byVendor}'`)).toContain('order details are fixed');
    await su(`alter table orders disable trigger user; update orders set declined_at = now() - interval '25 hours' where id = '${byVendor}'; alter table orders enable trigger user`);
    expect((await board(mint))!.orders).toEqual([]);
  });
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'store.preparing': 'Preparing',
  'store.pickup': 'Pickup',
''',
'''  'store.preparing': 'Preparing',
  'store.declined': 'Declined',
  'store.declinedAgo': 'Declined {{count}} min ago',
  'store.pickup': 'Pickup',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'store.preparing': 'กำลังเตรียม',
  'store.pickup': 'ลูกค้ามารับ',
''',
'''  'store.preparing': 'กำลังเตรียม',
  'store.declined': 'ปฏิเสธแล้ว',
  'store.declinedAgo': 'ปฏิเสธเมื่อ {{count}} นาทีที่แล้ว',
  'store.pickup': 'ลูกค้ามารับ',
''')

p.replace_once('packages/tokens/src/index.ts',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''')

p.replace_once('packages/types/src/store.test.ts',
'''import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { minutesWaiting, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';
''',
'''import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { minutesSince, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';
''')

p.replace_once('packages/types/src/store.test.ts',
'''      .toEqual(['new', 'preparing', 'ready', 'on_my_way', 'on_my_way']);
    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
''',
'''      .toEqual(['new', 'preparing', 'ready', 'on_my_way', 'on_my_way']);
    expect(at('cancelled', false, 'pickup')).toBe('declined');
    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
''')

p.replace_once('packages/types/src/store.test.ts',
'''    expect(board).toMatchObject({ shopName: 'Noodle House', kitchen: true, isVendor: false, drivers: [{ openJobs: 2 }], orders: [{ list: 'new', collectMinor: 24000, items: [{ choices: 'Large, Egg' }] }] });
    expect(minutesWaiting(board.orders[0]!, Date.parse('2026-12-30T10:07:59Z'))).toBe(7);
    expect(minutesWaiting(board.orders[0]!, Date.parse('2026-12-30T09:59:00Z'))).toBe(0);
  });
''',
'''    expect(board).toMatchObject({ shopName: 'Noodle House', kitchen: true, isVendor: false, drivers: [{ openJobs: 2 }], orders: [{ list: 'new', collectMinor: 24000, items: [{ choices: 'Large, Egg' }] }] });
    expect(minutesSince(board.orders[0]!.createdAtMs, Date.parse('2026-12-30T10:07:59Z'))).toBe(7);
    expect(minutesSince(board.orders[0]!.createdAtMs, Date.parse('2026-12-30T09:59:00Z'))).toBe(0);
  });
''')

p.replace_once('packages/types/src/store.ts',
'''  orders: z.array(z.object({
    id: z.string().uuid(), status: OrderStatusSchema, created_at: z.string(), ready_at: z.string().nullable(), fulfilment: z.enum(fulfilments),
    driver_id: z.string().uuid().nullable(), collect_minor: z.number().int().nullable(), currency: z.string().length(3),
''',
'''  orders: z.array(z.object({
    id: z.string().uuid(), status: OrderStatusSchema, created_at: z.string(), ready_at: z.string().nullable(), declined_at: z.string().nullable().optional(), fulfilment: z.enum(fulfilments),
    driver_id: z.string().uuid().nullable(), collect_minor: z.number().int().nullable(), currency: z.string().length(3),
''')

p.replace_once('packages/types/src/store.ts',
'''
/** The four lists of the app, in the order an order goes through them. */
export const storeLists = ['new', 'preparing', 'ready', 'on_my_way'] as const;
export type StoreList = (typeof storeLists)[number];
export const storeListLabel: Readonly<Record<StoreList, TranslationKey>> = { new: 'store.new', preparing: 'store.preparing', ready: 'order.status.ready', on_my_way: 'action.onMyWay' };

''',
'''
/** The lists of the app: the four an order goes through, then the ones the shop declined in the last 24 hours (migration 0114). */
export const storeLists = ['new', 'preparing', 'ready', 'on_my_way', 'declined'] as const;
export type StoreList = (typeof storeLists)[number];
export const storeListLabel: Readonly<Record<StoreList, TranslationKey>> = { new: 'store.new', preparing: 'store.preparing', ready: 'order.status.ready', on_my_way: 'action.onMyWay', declined: 'store.declined' };

''')

p.replace_once('packages/types/src/store.ts',
'''export type StoreOrderView = {
  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
''',
'''export type StoreOrderView = {
  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number; declinedAtMs: number | null;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
''')

p.replace_once('packages/types/src/store.ts',
'''  if (order.status === 'requested') return 'new';
  if (order.status === 'accepted') return order.ready ? 'ready' : 'preparing';
''',
'''  if (order.status === 'requested') return 'new';
  if (order.status === 'cancelled') return 'declined';
  if (order.status === 'accepted') return order.ready ? 'ready' : 'preparing';
''')

p.replace_once('packages/types/src/store.ts',
'''    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
    createdAtMs: Date.parse(o.created_at), driverId: o.driver_id, collectMinor: o.collect_minor, currency: o.currency,
    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
''',
'''    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
    createdAtMs: Date.parse(o.created_at), declinedAtMs: o.declined_at ? Date.parse(o.declined_at) : null, driverId: o.driver_id, collectMinor: o.collect_minor, currency: o.currency,
    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
''')

p.replace_once('packages/types/src/store.ts',
'''
/** Whole minutes since the order was placed, never below zero (the tablet's clock may be behind). */
export const minutesWaiting = (order: Pick<StoreOrderView, 'createdAtMs'>, nowMs: number): number => Math.max(0, Math.floor((nowMs - order.createdAtMs) / 60_000));

''',
'''
/** Whole minutes since a moment, never below zero (the tablet's clock may be behind). */
export const minutesSince = (thenMs: number, nowMs: number): number => Math.max(0, Math.floor((nowMs - thenMs) / 60_000));

''')

p.replace_once('readme.txt',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0113. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0114. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''')

p.replace_once('readme.txt',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0113 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0114 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-30  New app Kitchen / BackStore with Manual (apps/store, migration 0113, applied to TEST; patch 310): lists New, Preparing, Ready and On my way; rings until a new order is answered; Accept, Decline, Ready, Assign a Team driver; a pickup is handed over with a proof photo and the customer's code. Run npm install after this change.
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: new list Declined (migration 0114, patch 315, not yet applied to TEST): the orders the shop declined while they were New, for 24 hours, read only.
  2026-12-31  Kitchen / BackStore: a tablet in landscape shows every list in its own column, also on smaller tablets (from 1000 points wide); a narrower screen keeps the tabs (patch 315).
  2026-12-31  Fix: after signing out and in again, or after Leave shop, a back arrow stood next to the title Kitchen or BackStore (patch 315).
  2026-12-30  New app Kitchen / BackStore with Manual (apps/store, migration 0113, applied to TEST; patch 310): lists New, Preparing, Ready and On my way; rings until a new order is answered; Accept, Decline, Ready, Assign a Team driver; a pickup is handed over with a proof photo and the customer's code. Run npm install after this change.
''')

p.apply()
