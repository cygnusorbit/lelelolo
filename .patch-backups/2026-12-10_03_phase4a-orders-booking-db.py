#!/usr/bin/env python3
"""
Patch 2026-12-10_03_phase4a-orders-booking-db
Phase 4a: migration 0003 (order items, time-slot booking, price lock hardening, extra charges, chat upgrades), booking rules in packages/types, and 23 new security tests.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_03_phase4a-orders-booking-db.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_03_phase4a-orders-booking-db")

p.create("supabase/migrations/0003_orders_booking_chat.sql", r'''-- 0003: orders with items, time-slot booking, price lock hardening, extra charges, chat upgrades.
-- Follows docs/MASTER_PLAN.md section 6 (data model) and section 7 (Release 1).
-- Tested by packages/db-tests (in-process Postgres). Realtime publication is skipped when it does not exist.

-- ===== Columns =====
alter table franchises add column timezone text not null default 'Asia/Bangkok';
alter table vendors add column schedule jsonb not null default '[]'::jsonb;      -- [{weekday 0=Sun..6, start 'HH:MM', end 'HH:MM'}] in the franchise timezone
alter table offers add column duration_minutes integer check (duration_minutes is null or duration_minutes > 0);

create type app.payment_method as enum ('cash','bank_transfer','promptpay');
create type app.extra_status as enum ('proposed','approved','declined');

alter table orders
  add column payment_method app.payment_method not null default 'cash',
  add column booked_start timestamptz,
  add column booked_end timestamptz,
  add constraint orders_booking_range check ((booked_start is null) = (booked_end is null) and (booked_start is null or booked_end > booked_start));
create index orders_vendor_booked_idx on orders (vendor_id, booked_start);

-- What was ordered. A snapshot: later edits to an offer never change an existing order.
create table order_items (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  offer_id uuid references offers(id),
  title text not null,
  price_minor integer not null check (price_minor >= 0),
  quantity integer not null check (quantity between 1 and 99)
);

-- Extra charges: the vendor proposes, ONLY the customer can approve (price lock).
create table order_extras (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  description text not null check (char_length(description) between 1 and 200),
  amount_minor integer not null check (amount_minor > 0),
  status app.extra_status not null default 'proposed',
  created_at timestamptz not null default now(),
  decided_at timestamptz
);
create index order_extras_order_idx on order_extras (order_id);

alter table conversation_members add column last_read_at timestamptz;
alter table messages add column image_path text;
alter table messages add constraint messages_body_len check (char_length(body) between 1 and 2000);
create index messages_conv_created_idx on messages (conversation_id, created_at);

-- ===== Order rules (replaces the 0001 function; adds immutability + extras guard) =====
create or replace function app.enforce_order_rules() returns trigger language plpgsql as $$
declare caller uuid := auth.uid();
begin
  -- Who, where, when and how to pay never change after the order is placed (cancel and re-order instead).
  if caller is not null and not app.is_master() then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  -- Approved extras can only be changed by the extras trigger (nested), never by a direct update.
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  -- A customer (who is not the vendor and not master) may only cancel, and cannot touch proof counts.
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() then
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
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- One vendor cannot be double-booked. Definer rights so the check sees other customers' orders; a lock closes the race.
create function app.enforce_booking_free() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.booked_start is null or new.status = 'cancelled' then return new; end if;
  perform pg_advisory_xact_lock(hashtext(new.vendor_id::text));
  if exists (
    select 1 from orders o
    where o.vendor_id = new.vendor_id and o.id <> new.id and o.status <> 'cancelled' and o.booked_start is not null
      and tstzrange(o.booked_start, o.booked_end) && tstzrange(new.booked_start, new.booked_end)
  ) then
    raise exception 'that time slot is already booked';
  end if;
  return new;
end $$;
create trigger orders_booking_free before insert on orders for each row execute function app.enforce_booking_free();

-- ===== Extra charge rules =====
create function app.enforce_extra_rules() returns trigger language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; caller uuid := auth.uid();
begin
  select * into o from orders where id = new.order_id;
  if o.id is null then raise exception 'order not found'; end if;
  if tg_op = 'INSERT' then
    if caller is not null and caller <> o.vendor_id then raise exception 'only the provider can propose an extra charge'; end if;
    if o.status not in ('accepted','on_the_way','arrived','started') then raise exception 'extra charges can only be proposed on an active order'; end if;
    new.status := 'proposed'; new.decided_at := null; new.franchise_id := o.franchise_id;
    return new;
  end if;
  if old.status <> 'proposed' then raise exception 'this extra charge was already decided'; end if;
  if new.order_id is distinct from old.order_id or new.description is distinct from old.description
     or new.amount_minor is distinct from old.amount_minor or new.franchise_id is distinct from old.franchise_id then
    raise exception 'extra charge details cannot change';
  end if;
  if new.status = 'proposed' then raise exception 'choose approve or decline'; end if;
  if caller is not null and caller <> o.customer_id then raise exception 'only the customer can approve or decline an extra charge'; end if;
  if o.status in ('done','cancelled') then raise exception 'the order is closed'; end if;
  new.decided_at := now();
  return new;
end $$;
create trigger order_extras_rules before insert or update on order_extras for each row execute function app.enforce_extra_rules();

create function app.sync_extras_total() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update orders set approved_extras_minor =
    coalesce((select sum(amount_minor) from order_extras where order_id = new.order_id and status = 'approved'), 0)
  where id = new.order_id;
  return new;
end $$;
create trigger order_extras_sync after insert or update on order_extras for each row execute function app.sync_extras_total();

-- ===== Row-level security =====
alter table order_items enable row level security;
alter table order_extras enable row level security;

create policy items_party_read on order_items for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))));

create policy extras_party_read on order_extras for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))));
create policy extras_vendor_propose on order_extras for insert to authenticated
  with check (exists (select 1 from orders o where o.id = order_id and o.vendor_id = auth.uid()));
create policy extras_customer_decide on order_extras for update to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()))
  with check (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()));

-- Orders are created ONLY through place_order() so the price is computed on the server, never sent by the app.
drop policy orders_customer_insert on orders;
revoke insert on orders from authenticated;
grant select, insert, update, delete on order_items, order_extras to authenticated;
revoke insert, update, delete on order_items from authenticated;

-- Members may update only their own last_read_at, never move themselves into another conversation.
revoke update on conversation_members from authenticated;
grant update (last_read_at) on conversation_members to authenticated;
create policy conv_members_update_own on conversation_members for update to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());

-- ===== RPC functions (public schema so the apps can call them) =====
create function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0;
  ends timestamptz; l_start timestamp; l_end timestamp; dow integer; smin integer; emin integer;
  new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can place orders'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 or jsonb_array_length(p_items) > 20 then
    raise exception 'choose at least one service';
  end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then
    raise exception 'invalid location';
  end if;

  for item in select * from jsonb_array_elements(p_items) loop
    qty := (item->>'quantity')::integer;
    if qty is null or qty < 1 or qty > 99 then raise exception 'invalid quantity'; end if;
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    if off.id is null then raise exception 'service not found'; end if;
    total := total + off.price_minor * qty;
    minutes := minutes + coalesce(off.duration_minutes, 60) * qty;
  end loop;

  if p_start is not null then
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    select * into fr from franchises where id = v.franchise_id;
    l_start := p_start at time zone fr.timezone;
    l_end := ends at time zone fr.timezone;
    if l_start::date <> l_end::date then raise exception 'a booking must finish on the same day'; end if;
    dow := extract(dow from l_start)::integer;
    smin := extract(hour from l_start)::integer * 60 + extract(minute from l_start)::integer;
    emin := extract(hour from l_end)::integer * 60 + extract(minute from l_end)::integer;
    if not exists (
      select 1 from jsonb_array_elements(v.schedule) s
      where (s->>'weekday')::integer = dow
        and smin >= split_part(s->>'start', ':', 1)::integer * 60 + split_part(s->>'start', ':', 2)::integer
        and emin <= split_part(s->>'end', ':', 1)::integer * 60 + split_part(s->>'end', ':', 2)::integer
    ) then
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng)
  values (v.franchise_id, caller, p_vendor, total, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity)
    values (new_id, v.franchise_id, off.id, off.title, off.price_minor, (item->>'quantity')::integer);
  end loop;

  if p_lat is not null then
    insert into order_private_location (order_id, lat, lng) values (new_id, p_lat, p_lng);
  end if;

  -- Reuse a chat the two already have from before the order, otherwise open a new one.
  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (v.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  else
    update conversations set order_id = new_id where id = conv;
  end if;
  return new_id;
end $$;

-- Chat before ordering: finds or opens the pre-order chat between the caller (a customer) and a provider.
create function public.open_conversation(p_vendor uuid) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; v vendors%rowtype; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can start a chat'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  select c.id into conv from conversations c
  where exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by (c.order_id is null) desc, c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id) values (v.franchise_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  end if;
  return conv;
end $$;

-- Busy time ranges of one provider in the caller's own franchise. No customer details are returned.
create function public.vendor_busy_slots(p_vendor uuid, p_from timestamptz, p_to timestamptz)
returns table (start_at timestamptz, end_at timestamptz) language sql stable security definer set search_path = public as $$
  select o.booked_start, o.booked_end from orders o
  join vendors v on v.id = o.vendor_id
  where o.vendor_id = p_vendor and o.status <> 'cancelled' and o.booked_start is not null
    and o.booked_end > p_from and o.booked_start < p_to
    and v.approved and v.published
    and (app.is_master() or v.franchise_id = app.my_franchise())
  order by o.booked_start
$$;

revoke all on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision) from public, anon;
revoke all on function public.open_conversation(uuid) from public, anon;
revoke all on function public.vendor_busy_slots(uuid, timestamptz, timestamptz) from public, anon;
grant execute on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision) to authenticated;
grant execute on function public.open_conversation(uuid) to authenticated;
grant execute on function public.vendor_busy_slots(uuid, timestamptz, timestamptz) to authenticated;

-- Live chat/orders in the apps (skipped where the realtime publication does not exist, e.g. the test engine).
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table messages, orders, order_extras;
  end if;
end $$;
''')

p.create("packages/types/src/booking.ts", r'''import { z } from 'zod';
import { paymentMethods } from './domain';
import { slotsOverlap, toMinutes, type ScheduleSlot } from './availability';

/** Matches the database: an offer without a duration books 60 minutes (place_order in 0003). */
export const DEFAULT_DURATION_MINUTES = 60;
export const SLOT_STEP_MINUTES = 30;
const MS_PER_MINUTE = 60_000;

export type CalendarDay = { year: number; month: number; day: number }; // month 1-12, the provider's local calendar date
export type TimeRange = { startMs: number; endMs: number };

export type BookableItem = { durationMinutes?: number | undefined; quantity: number };

/** Total booking length: each service's duration times its quantity. */
export const bookingDurationMinutes = (items: readonly BookableItem[]): number =>
  items.reduce((sum, i) => sum + (i.durationMinutes ?? DEFAULT_DURATION_MINUTES) * i.quantity, 0);

export const weekdayOf = (day: CalendarDay): number => new Date(Date.UTC(day.year, day.month - 1, day.day)).getUTCDay();

/** UTC milliseconds of local midnight, for a fixed offset from UTC in minutes (Bangkok = +420). The database stays the authority. */
export const localMidnightMs = (day: CalendarDay, utcOffsetMinutes: number): number =>
  Date.UTC(day.year, day.month - 1, day.day) - utcOffsetMinutes * MS_PER_MINUTE;

export type BookableStartsInput = {
  schedule: readonly ScheduleSlot[];
  day: CalendarDay;
  utcOffsetMinutes: number;
  durationMinutes: number;
  busy: readonly TimeRange[];
  nowMs: number;
  stepMinutes?: number;
};

/** Start times (UTC ms) a customer can pick on one day: inside the weekly hours, in the future, and not overlapping a booked slot. */
export const bookableStarts = (input: BookableStartsInput): number[] => {
  const { schedule, day, utcOffsetMinutes, durationMinutes, busy, nowMs, stepMinutes = SLOT_STEP_MINUTES } = input;
  if (durationMinutes <= 0 || stepMinutes <= 0) return [];
  const midnight = localMidnightMs(day, utcOffsetMinutes);
  const found = new Set<number>();
  for (const slot of schedule) {
    if (slot.weekday !== weekdayOf(day)) continue;
    const open = toMinutes(slot.start);
    const close = toMinutes(slot.end);
    for (let t = open; t + durationMinutes <= close; t += stepMinutes) {
      const startMs = midnight + t * MS_PER_MINUTE;
      const endMs = startMs + durationMinutes * MS_PER_MINUTE;
      if (startMs <= nowMs) continue;
      if (busy.some((b) => slotsOverlap({ start: startMs, end: endMs }, { start: b.startMs, end: b.endMs }))) continue;
      found.add(startMs);
    }
  }
  return [...found].sort((a, b) => a - b);
};

/** "HH:MM" of a UTC instant in the provider's local time. */
export const formatLocalTime = (ms: number, utcOffsetMinutes: number): string => {
  const d = new Date(ms + utcOffsetMinutes * MS_PER_MINUTE);
  return `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
};

/** The next `count` local calendar days starting from the day that contains nowMs. */
export const upcomingDays = (nowMs: number, utcOffsetMinutes: number, count: number): CalendarDay[] => {
  const local = new Date(nowMs + utcOffsetMinutes * MS_PER_MINUTE);
  const base = Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate());
  return Array.from({ length: count }, (_, i) => {
    const d = new Date(base + i * 86_400_000);
    return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
  });
};

// ----- What the app sends to the place_order function -----
export const PlaceOrderInputSchema = z.object({
  vendorId: z.string().uuid(),
  items: z.array(z.object({ offerId: z.string().uuid(), quantity: z.number().int().min(1).max(99) })).min(1, 'Choose at least one service').max(20),
  startMs: z.number().int().positive().nullable(),
  paymentMethod: z.enum(paymentMethods),
  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }).nullable().default(null),
});
export type PlaceOrderInput = z.infer<typeof PlaceOrderInputSchema>;

/** Arguments for supabase.rpc('place_order', ...). The app never sends a price: the server computes it. */
export const placeOrderRpcArgs = (input: PlaceOrderInput) => ({
  p_vendor: input.vendorId,
  p_items: input.items.map((i) => ({ offer_id: i.offerId, quantity: i.quantity })),
  p_start: input.startMs === null ? null : new Date(input.startMs).toISOString(),
  p_payment: input.paymentMethod,
  p_lat: input.location?.lat ?? null,
  p_lng: input.location?.lng ?? null,
});
''')

p.create("packages/types/src/orderView.ts", r'''import { z } from 'zod';
import { PaymentMethodSchema } from './domain';
import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';

// ----- Rows as the database returns them (snake_case), validated before the apps use them -----
export const OrderRowSchema = z.object({
  id: z.string().uuid(),
  vendor_id: z.string().uuid(),
  customer_id: z.string().uuid(),
  status: OrderStatusSchema,
  locked_price_minor: z.number().int(),
  approved_extras_minor: z.number().int(),
  payment_method: PaymentMethodSchema,
  booked_start: z.string().nullable(),
  booked_end: z.string().nullable(),
  proof_photo_count: z.number().int(),
  created_at: z.string(),
});
export const OrderItemRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), quantity: z.number().int(),
});
export const extraStatuses = ['proposed', 'approved', 'declined'] as const;
export const ExtraRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), description: z.string(), amount_minor: z.number().int(),
  status: z.enum(extraStatuses), created_at: z.string(),
});
export const MessageRowSchema = z.object({
  id: z.string().uuid(), conversation_id: z.string().uuid(), sender_id: z.string().uuid(), body: z.string(), created_at: z.string(),
});

export type OrderView = {
  id: string; vendorId: string; customerId: string; status: OrderStatus;
  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
  bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number;
};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
export type MessageView = { id: string; conversationId: string; senderId: string; body: string; createdAtMs: number };

const ms = (iso: string): number => Date.parse(iso);
const msOrNull = (iso: string | null): number | null => (iso === null ? null : ms(iso));

/** Price lock: the total is the locked price plus customer-approved extras. Nothing else can change it. */
export const toOrderView = (row: z.infer<typeof OrderRowSchema>): OrderView => ({
  id: row.id, vendorId: row.vendor_id, customerId: row.customer_id, status: row.status,
  lockedPriceMinor: row.locked_price_minor, approvedExtrasMinor: row.approved_extras_minor,
  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
  bookedStartMs: msOrNull(row.booked_start), bookedEndMs: msOrNull(row.booked_end),
  proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at),
});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
export const toMessageView = (row: z.infer<typeof MessageRowSchema>): MessageView => ({ id: row.id, conversationId: row.conversation_id, senderId: row.sender_id, body: row.body, createdAtMs: ms(row.created_at) });

// ----- Wording -----
export const statusLabel: Readonly<Record<OrderStatus, string>> = {
  requested: 'Waiting for the provider', accepted: 'Accepted', on_the_way: 'On the way', arrived: 'Arrived',
  started: 'In progress', done: 'Done', cancelled: 'Cancelled',
};
export const paymentLabel = { cash: 'Cash', bank_transfer: 'Bank transfer', promptpay: 'PromptPay' } as const;

/** Whole baht without decimals, otherwise two decimals. Written by hand so it behaves the same on every phone. */
export const formatBaht = (minor: number): string => {
  const negative = minor < 0;
  const abs = Math.abs(minor);
  const whole = Math.floor(abs / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const cents = abs % 100;
  return `${negative ? '-' : ''}฿${whole}${cents === 0 ? '' : `.${String(cents).padStart(2, '0')}`}`;
};

// ----- What each side may do next (the database enforces the same rules) -----
export type OrderAction = { to: OrderStatus; label: string; blockedReason?: string };

export const customerCanCancel = (status: OrderStatus): boolean => canTransition(status, 'cancelled');

export const vendorActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] => {
  const next: Readonly<Record<OrderStatus, readonly OrderAction[]>> = {
    requested: [{ to: 'accepted', label: 'Accept' }, { to: 'cancelled', label: 'Decline' }],
    accepted: [{ to: 'on_the_way', label: 'On my way' }, { to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    on_the_way: [{ to: 'arrived', label: 'I have arrived' }, { to: 'cancelled', label: 'Cancel order' }],
    arrived: [{ to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    started: [
      proofPhotoCount >= 1 ? { to: 'done', label: 'Mark as done' } : { to: 'done', label: 'Mark as done', blockedReason: 'Add a proof photo first' },
      { to: 'cancelled', label: 'Cancel order' },
    ],
    done: [], cancelled: [],
  };
  return [...next[status]];
};

/** Turns database error text into words a customer or provider can act on. */
export const friendlyOrderError = (message: string): string => {
  const rules: readonly (readonly [RegExp, string])[] = [
    [/already booked/i, 'That time was just taken. Please pick another time'],
    [/not working at that time/i, 'The provider is not working at that time. Pick a time inside their hours'],
    [/choose a time in the future/i, 'Pick a time that has not passed yet'],
    [/finish on the same day/i, 'That booking would run past midnight. Pick an earlier time'],
    [/not in your area/i, 'This provider is not in your area yet'],
    [/not available/i, 'This provider is not available right now'],
    [/sign in first|jwt|not authenticated/i, 'Please sign in first'],
    [/only customers/i, 'Only customer accounts can do this'],
    [/proof photo required/i, 'Add a proof photo before marking the job done'],
    [/illegal order transition/i, 'This order has already moved on. Refresh and try again'],
    [/already decided/i, 'This extra charge was already answered'],
    [/service not found/i, 'That service is no longer offered'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
  ];
  const hit = rules.find(([re]) => re.test(message));
  return hit ? hit[1] : 'Something went wrong. Please try again';
};
''')

p.create("packages/types/src/booking.test.ts", r'''import { describe, expect, it } from 'vitest';
import {
  PlaceOrderInputSchema, bookableStarts, bookingDurationMinutes, formatBaht, formatLocalTime, friendlyOrderError, localMidnightMs,
  placeOrderRpcArgs, toOrderView, upcomingDays, vendorActions, weekdayOf, customerCanCancel, OrderRowSchema,
} from './index';

const BKK = 420;
const day = { year: 2026, month: 12, day: 11 }; // a Friday
const allDay = [{ weekday: 5, start: '08:00', end: '12:00' }];
const noon = (d: typeof day) => localMidnightMs(d, BKK) + 12 * 3_600_000;

describe('booking time slots', () => {
  it('knows the weekday and local midnight', () => {
    expect(weekdayOf(day)).toBe(5);
    expect(formatLocalTime(localMidnightMs(day, BKK) + 9.5 * 3_600_000, BKK)).toBe('09:30');
  });
  it('offers every 30 minutes that still fits before closing', () => {
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: 0 });
    expect(s.map((t) => formatLocalTime(t, BKK))).toEqual(['08:00', '08:30', '09:00', '09:30', '10:00', '10:30', '11:00']);
  });
  it('hides booked slots but keeps back-to-back ones', () => {
    const busy = [{ startMs: localMidnightMs(day, BKK) + 9 * 3_600_000, endMs: localMidnightMs(day, BKK) + 10 * 3_600_000 }];
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy, nowMs: 0 }).map((t) => formatLocalTime(t, BKK));
    expect(s).toEqual(['08:00', '10:00', '10:30', '11:00']);
  });
  it('hides times that have passed', () => {
    const now = localMidnightMs(day, BKK) + 10 * 3_600_000;
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: now }).map((t) => formatLocalTime(t, BKK));
    expect(s).toEqual(['10:30', '11:00']);
  });
  it('nothing on a day the provider does not work, or when the job is longer than the day', () => {
    expect(bookableStarts({ schedule: allDay, day: { year: 2026, month: 12, day: 12 }, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: 0 })).toEqual([]);
    expect(bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 300, busy: [], nowMs: 0 })).toEqual([]);
    expect(bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 0, busy: [], nowMs: 0 })).toEqual([]);
  });
  it('adds up durations with the 60 minute default', () => {
    expect(bookingDurationMinutes([{ durationMinutes: 90, quantity: 1 }, { quantity: 2 }])).toBe(210);
  });
  it('lists the next days in local time', () => {
    const days = upcomingDays(noon(day), BKK, 3);
    expect(days).toEqual([{ year: 2026, month: 12, day: 11 }, { year: 2026, month: 12, day: 12 }, { year: 2026, month: 12, day: 13 }]);
    const lateUtc = Date.UTC(2026, 11, 10, 18, 0); // 01:00 on the 11th in Bangkok
    expect(upcomingDays(lateUtc, BKK, 1)[0]).toEqual(day);
  });
});

describe('placing an order from the app', () => {
  const vendorId = '123e4567-e89b-12d3-a456-426614174000';
  const offerId = '223e4567-e89b-12d3-a456-426614174000';
  it('sends ids and quantities but never a price', () => {
    const input = PlaceOrderInputSchema.parse({ vendorId, items: [{ offerId, quantity: 2 }], startMs: Date.UTC(2026, 11, 11, 3), paymentMethod: 'promptpay' });
    const args = placeOrderRpcArgs(input);
    expect(args).toEqual({ p_vendor: vendorId, p_items: [{ offer_id: offerId, quantity: 2 }], p_start: '2026-12-11T03:00:00.000Z', p_payment: 'promptpay', p_lat: null, p_lng: null });
    expect(JSON.stringify(args)).not.toMatch(/price/i);
  });
  it('rejects an empty cart, bad quantity and unknown payment', () => {
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [], startMs: null, paymentMethod: 'cash' }).success).toBe(false);
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [{ offerId, quantity: 0 }], startMs: null, paymentMethod: 'cash' }).success).toBe(false);
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [{ offerId, quantity: 1 }], startMs: null, paymentMethod: 'bitcoin' }).success).toBe(false);
  });
});

describe('order view helpers', () => {
  it('total is locked price plus approved extras', () => {
    const row = OrderRowSchema.parse({
      id: '123e4567-e89b-12d3-a456-426614174000', vendor_id: '223e4567-e89b-12d3-a456-426614174000', customer_id: '323e4567-e89b-12d3-a456-426614174000',
      status: 'accepted', locked_price_minor: 30000, approved_extras_minor: 5000, payment_method: 'cash', booked_start: '2026-12-11T03:00:00Z', booked_end: null, proof_photo_count: 0, created_at: '2026-12-10T10:00:00Z',
    });
    expect(toOrderView(row)).toMatchObject({ totalMinor: 35000, bookedStartMs: Date.UTC(2026, 11, 11, 3), bookedEndMs: null });
  });
  it('formats baht', () => {
    expect(formatBaht(30000)).toBe('฿300');
    expect(formatBaht(123456789)).toBe('฿1,234,567.89');
    expect(formatBaht(5)).toBe('฿0.05');
    expect(formatBaht(-150)).toBe('-฿1.50');
  });
  it('vendor actions follow the order rules and need a proof photo to finish', () => {
    expect(vendorActions('requested', 0).map((a) => a.to)).toEqual(['accepted', 'cancelled']);
    expect(vendorActions('started', 0)[0]).toMatchObject({ to: 'done', blockedReason: 'Add a proof photo first' });
    expect(vendorActions('started', 1)[0]?.blockedReason).toBeUndefined();
    expect(vendorActions('done', 1)).toEqual([]);
    expect(vendorActions('cancelled', 0)).toEqual([]);
  });
  it('customers can cancel until the job is finished', () => {
    expect(customerCanCancel('requested')).toBe(true);
    expect(customerCanCancel('started')).toBe(true);
    expect(customerCanCancel('done')).toBe(false);
  });
  it('turns database errors into plain words and hides unknown ones', () => {
    expect(friendlyOrderError('that time slot is already booked')).toMatch(/pick another time/);
    expect(friendlyOrderError('the provider is not working at that time')).toMatch(/inside their hours/);
    expect(friendlyOrderError('connection to server at "10.0.0.1" failed')).toBe('Something went wrong. Please try again');
  });
});
''')

p.replace_once("packages/types/src/index.ts", r'''export * from './domain';
export * from './orders';
export * from './privacy';
export * from './availability';
''', r'''export * from './domain';
export * from './orders';
export * from './booking';
export * from './orderView';
export * from './privacy';
export * from './availability';
''')

p.replace_once("packages/types/src/availability.ts", r'''export type ScheduleSlot = { weekday: number; start: string; end: string }; // weekday 0=Sun..6=Sat, HH:MM

const toMinutes = (hhmm: string): number => {
  const [h, m] = hhmm.split(':').map(Number);
  return (h ?? 0) * 60 + (m ?? 0);
''', r'''export type ScheduleSlot = { weekday: number; start: string; end: string }; // weekday 0=Sun..6=Sat, HH:MM

export const toMinutes = (hhmm: string): number => {
  const [h, m] = hhmm.split(':').map(Number);
  return (h ?? 0) * 60 + (m ?? 0);
''')

p.replace_once("packages/db-tests/src/harness.ts", r'''  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''', r'''  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''')
p.replace_once("packages/db-tests/src/harness.ts", r'''      ('${ID.offerA}','${ID.fA}','${ID.vendorA}','${ID.cat}','Fix tap',30000),
      ('${ID.offerA2}','${ID.fA}','${ID.vendorA2}','${ID.cat}','Fix pipe',50000);
    insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values
      ('${ID.orderA}','${ID.fA}','${ID.custA}','${ID.vendorA}',30000),
''', r'''      ('${ID.offerA}','${ID.fA}','${ID.vendorA}','${ID.cat}','Fix tap',30000),
      ('${ID.offerA2}','${ID.fA}','${ID.vendorA2}','${ID.cat}','Fix pipe',50000);
    update vendors set schedule = (select jsonb_agg(jsonb_build_object('weekday', d, 'start', '08:00', 'end', '20:00')) from generate_series(0, 6) d);
    update offers set duration_minutes = 60 where id = '${ID.offerA}';
    insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values
      ('${ID.orderA}','${ID.fA}','${ID.custA}','${ID.vendorA}',30000),
''')

p.create("packages/db-tests/src/orders.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

// Tomorrow at HH:MM in the franchise timezone (default Asia/Bangkok), as a SQL timestamptz expression.
const tomorrowAt = (hour: number, minute = 0): string =>
  `((date_trunc('day', now() at time zone 'Asia/Bangkok') + interval '1 day' + interval '${hour} hours ${minute} minutes') at time zone 'Asia/Bangkok')`;
const one = (offer: string, quantity = 1): string => `'[{"offer_id":"${offer}","quantity":${quantity}}]'::jsonb`;
const place = (who: string, db: PGlite, startSql: string, items = one(ID.offerA), vendor: string = ID.vendorA, payment = 'cash') =>
  as<{ id: string }>(db, who, `select public.place_order('${vendor}', ${items}, ${startSql}, '${payment}') as id`);
const placeErr = (who: string, db: PGlite, startSql: string, items = one(ID.offerA), vendor: string = ID.vendorA) =>
  errorOf(db, who, `select public.place_order('${vendor}', ${items}, ${startSql}, 'cash')`);

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

describe('placing an order (price is computed on the server)', () => {
  it('creates the order, items snapshot, locked price and a chat', async () => {
    const [row] = await place(ID.custA, db, tomorrowAt(10), one(ID.offerA, 2));
    const id = row?.id ?? '';
    const order = await as<{ locked_price_minor: number; status: string; customer_id: string }>(db, ID.custA, `select * from orders where id = '${id}'`);
    expect(order[0]).toMatchObject({ locked_price_minor: 60000, status: 'requested', customer_id: ID.custA });
    const items = await as<{ title: string; price_minor: number; quantity: number }>(db, ID.custA, `select title, price_minor, quantity from order_items where order_id = '${id}'`);
    expect(items).toEqual([{ title: 'Fix tap', price_minor: 30000, quantity: 2 }]);
    const conv = await as<{ order_id: string }>(db, ID.vendorA, `select order_id from conversations where order_id = '${id}'`);
    expect(conv).toHaveLength(1);
  });
  it('sums several services and uses each duration (default 60 minutes)', async () => {
    await db.exec(`insert into offers (id, franchise_id, vendor_id, category_id, title, price_minor, duration_minutes) values ('00000000-0000-0000-0000-0000000000d3','${ID.fA}','${ID.vendorA}','${ID.cat}','Fix sink',45000,90)`);
    const items = `'[{"offer_id":"${ID.offerA}","quantity":1},{"offer_id":"00000000-0000-0000-0000-0000000000d3","quantity":1}]'::jsonb`;
    const [row] = await place(ID.custA, db, tomorrowAt(9), items);
    const o = await as<{ locked_price_minor: number; minutes: number }>(db, ID.custA, `select locked_price_minor, extract(epoch from (booked_end - booked_start))/60 as minutes from orders where id = '${row?.id}'`);
    expect(Number(o[0]?.locked_price_minor)).toBe(75000);
    expect(Number(o[0]?.minutes)).toBe(150);
  });
  it('an order without a time slot is allowed (asap / unscheduled)', async () => {
    const [row] = await place(ID.custA, db, 'null');
    expect(row?.id).toBeTruthy();
  });
  it('rounds the location for the vendor and keeps the exact one private until acceptance', async () => {
    const [row] = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', ${one(ID.offerA)}, null, 'cash', 13.756331, 100.501762) as id`);
    const o = await as<{ rounded_lat: number; rounded_lng: number }>(db, ID.vendorA, `select rounded_lat, rounded_lng from orders where id = '${row?.id}'`);
    expect(o[0]).toEqual({ rounded_lat: 13.76, rounded_lng: 100.5 });
    expect(await as(db, ID.vendorA, `select * from order_private_location where order_id = '${row?.id}'`)).toHaveLength(0);
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${row?.id}'`);
    expect(await as(db, ID.vendorA, `select * from order_private_location where order_id = '${row?.id}'`)).toHaveLength(1);
  });
  it('the app cannot insert orders directly or choose its own price', async () => {
    expect(await errorOf(db, ID.custA, `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${ID.custA}','${ID.vendorA}',1)`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `insert into order_items (order_id, franchise_id, title, price_minor, quantity) values ('${ID.orderA}','${ID.fA}','x',1,1)`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.vendorA, `update order_items set price_minor = 1`)).toMatch(/permission denied/);
  });
  it('anonymous users, vendors and other franchises cannot order', async () => {
    expect(await placeErr('anon', db, 'null')).toMatch(/permission denied/);
    expect(await placeErr(ID.vendorA2, db, 'null')).toMatch(/only customers/);
    expect(await placeErr(ID.custB, db, 'null')).toMatch(/not in your area/);
    expect(await placeErr(ID.custB, db, 'null', one(ID.offerA), ID.vendorB)).toMatch(/not available/);
  });
  it('rejects bad input: another vendor\'s service, quantity, empty list, bad location', async () => {
    expect(await placeErr(ID.custA, db, 'null', one(ID.offerA2))).toMatch(/service not found/);
    expect(await placeErr(ID.custA, db, 'null', one(ID.offerA, 0))).toMatch(/invalid quantity/);
    expect(await placeErr(ID.custA, db, 'null', one(ID.offerA, 100))).toMatch(/invalid quantity/);
    expect(await placeErr(ID.custA, db, 'null', `'[]'::jsonb`)).toMatch(/at least one service/);
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${one(ID.offerA)}, null, 'cash', 200, 100)`)).toMatch(/invalid location/);
  });
});

describe('time-slot booking', () => {
  it('rejects overlapping slots for the same provider but allows back-to-back ones', async () => {
    await place(ID.custA, db, tomorrowAt(10));
    expect(await placeErr(ID.custA2, db, tomorrowAt(10, 30))).toMatch(/already booked/);
    expect(await placeErr(ID.custA2, db, tomorrowAt(9, 30))).toMatch(/already booked/);
    expect(await placeErr(ID.custA2, db, tomorrowAt(11))).toBeNull();
    expect(await placeErr(ID.custA2, db, tomorrowAt(9))).toBeNull();
  });
  it('a cancelled order frees its slot', async () => {
    const [row] = await place(ID.custA, db, tomorrowAt(10));
    await as(db, ID.custA, `update orders set status = 'cancelled' where id = '${row?.id}'`);
    expect(await placeErr(ID.custA2, db, tomorrowAt(10))).toBeNull();
  });
  it('rejects the past, outside working hours and bookings that run past closing', async () => {
    expect(await placeErr(ID.custA, db, `now() - interval '1 hour'`)).toMatch(/future/);
    expect(await placeErr(ID.custA, db, tomorrowAt(6))).toMatch(/not working/);
    expect(await placeErr(ID.custA, db, tomorrowAt(19, 30))).toMatch(/not working/);
    expect(await placeErr(ID.custA, db, tomorrowAt(19))).toBeNull();
  });
  it('a vendor with no weekly hours cannot be booked for a time', async () => {
    await db.exec(`update vendors set schedule = '[]' where id = '${ID.vendorA}'`);
    expect(await placeErr(ID.custA, db, tomorrowAt(10))).toMatch(/not working/);
  });
  it('busy slots show times only, to the same franchise only', async () => {
    await place(ID.custA, db, tomorrowAt(10));
    const range = `${tomorrowAt(0)}, ${tomorrowAt(23)}`;
    const mine = await as<Record<string, unknown>>(db, ID.custA2, `select * from public.vendor_busy_slots('${ID.vendorA}', ${range})`);
    expect(mine).toHaveLength(1);
    expect(Object.keys(mine[0] ?? {}).sort()).toEqual(['end_at', 'start_at']);
    expect(await as(db, ID.custB, `select * from public.vendor_busy_slots('${ID.vendorA}', ${range})`)).toHaveLength(0);
    expect(await errorOf(db, 'anon', `select * from public.vendor_busy_slots('${ID.vendorA}', ${range})`)).toMatch(/permission denied/);
  });
  it('who, when, where and payment are fixed once placed', async () => {
    const [row] = await place(ID.custA, db, tomorrowAt(10));
    const id = row?.id;
    for (const sql of [
      `update orders set booked_start = booked_start + interval '1 day', booked_end = booked_end + interval '1 day'`,
      `update orders set payment_method = 'promptpay'`,
      `update orders set customer_id = '${ID.custA2}'`,
      `update orders set vendor_id = '${ID.vendorA2}'`,
      `update orders set rounded_lat = 1`,
    ]) {
      expect(await errorOf(db, ID.vendorA, `${sql} where id = '${id}'`), sql).toMatch(/order details are fixed/);
      expect(await errorOf(db, ID.custA, `${sql} where id = '${id}'`), sql).toMatch(/order details are fixed/);
    }
  });
});

describe('extra charges (price lock)', () => {
  const accepted = async (): Promise<string> => {
    const [row] = await place(ID.custA, db, tomorrowAt(10));
    const id = row?.id ?? '';
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${id}'`);
    return id;
  };
  const propose = (id: string, amount = 20000) => as<{ id: string }>(db, ID.vendorA, `insert into order_extras (order_id, franchise_id, description, amount_minor) values ('${id}','${ID.fA}','Extra pipe',${amount}) returning id`);
  const total = async (id: string) => (await as<{ t: number }>(db, ID.custA, `select locked_price_minor + approved_extras_minor as t from orders where id = '${id}'`))[0]?.t;

  it('the total does not change until the customer approves', async () => {
    const id = await accepted();
    const [x] = await propose(id);
    expect(await total(id)).toBe(30000);
    await as(db, ID.custA, `update order_extras set status = 'approved' where id = '${x?.id}'`);
    expect(await total(id)).toBe(50000);
  });
  it('a declined extra adds nothing and cannot be decided twice', async () => {
    const id = await accepted();
    const [x] = await propose(id);
    await as(db, ID.custA, `update order_extras set status = 'declined' where id = '${x?.id}'`);
    expect(await total(id)).toBe(30000);
    expect(await errorOf(db, ID.custA, `update order_extras set status = 'approved' where id = '${x?.id}'`)).toMatch(/already decided/);
  });
  it('the provider cannot approve their own extra or edit the order total', async () => {
    const id = await accepted();
    const [x] = await propose(id);
    expect(await as(db, ID.vendorA, `update order_extras set status = 'approved' where id = '${x?.id}' returning id`)).toHaveLength(0);
    const still = await as<{ status: string }>(db, ID.custA, `select status from order_extras where id = '${x?.id}'`);
    expect(still[0]?.status).toBe('proposed');
    expect(await errorOf(db, ID.vendorA, `update orders set approved_extras_minor = 999999 where id = '${id}'`)).toMatch(/extras change only/);
    expect(await errorOf(db, ID.custA, `update orders set approved_extras_minor = 5 where id = '${id}'`)).toMatch(/extras change only/);
  });
  it('the customer cannot propose extras or change the amount of one', async () => {
    const id = await accepted();
    expect(await errorOf(db, ID.custA, `insert into order_extras (order_id, franchise_id, description, amount_minor) values ('${id}','${ID.fA}','x',1)`)).not.toBeNull();
    const [x] = await propose(id);
    expect(await errorOf(db, ID.custA, `update order_extras set amount_minor = 1, status = 'approved' where id = '${x?.id}'`)).toMatch(/cannot change/);
  });
  it('extras can only be proposed on an active order, by that order\'s provider', async () => {
    const [row] = await place(ID.custA, db, tomorrowAt(10));
    expect(await errorOf(db, ID.vendorA, `insert into order_extras (order_id, franchise_id, description, amount_minor) values ('${row?.id}','${ID.fA}','x',1)`)).toMatch(/active order/);
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${row?.id}'`);
    expect(await errorOf(db, ID.vendorA2, `insert into order_extras (order_id, franchise_id, description, amount_minor) values ('${row?.id}','${ID.fA}','x',1)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into order_extras (order_id, franchise_id, description, amount_minor) values ('${row?.id}','${ID.fA}','x',0)`)).not.toBeNull();
  });
  it('another customer and another franchise never see extras', async () => {
    const id = await accepted();
    await propose(id);
    expect(await as(db, ID.custA, `select * from order_extras`)).toHaveLength(1);
    expect(await as(db, ID.custA2, `select * from order_extras`)).toHaveLength(0);
    expect(await as(db, ID.custB, `select * from order_extras`)).toHaveLength(0);
    expect(await as(db, ID.vendorB, `select * from order_items`)).toHaveLength(0);
  });
});

describe('chat', () => {
  it('open_conversation is idempotent and only for customers in the provider\'s area', async () => {
    const [a] = await as<{ c: string }>(db, ID.custA, `select public.open_conversation('${ID.vendorA}') as c`);
    const [b] = await as<{ c: string }>(db, ID.custA, `select public.open_conversation('${ID.vendorA}') as c`);
    expect(a?.c).toBeTruthy();
    expect(b?.c).toBe(a?.c);
    expect(await errorOf(db, ID.custB, `select public.open_conversation('${ID.vendorA}')`)).toMatch(/not in your area/);
    expect(await errorOf(db, ID.vendorA, `select public.open_conversation('${ID.vendorA2}')`)).toMatch(/only customers/);
    expect(await errorOf(db, 'anon', `select public.open_conversation('${ID.vendorA}')`)).toMatch(/permission denied/);
  });
  it('a chat opened before ordering becomes the order chat', async () => {
    const [a] = await as<{ c: string }>(db, ID.custA2, `select public.open_conversation('${ID.vendorA}') as c`);
    await as(db, ID.custA2, `insert into messages (conversation_id, sender_id, body) values ('${a?.c}','${ID.custA2}','is Saturday free?')`);
    const [o] = await place(ID.custA2, db, tomorrowAt(10));
    const conv = await as<{ id: string }>(db, ID.custA2, `select id from conversations where order_id = '${o?.id}'`);
    expect(conv[0]?.id).toBe(a?.c);
    expect(await as(db, ID.vendorA, `select * from messages where conversation_id = '${a?.c}'`)).toHaveLength(1);
  });
  it('only members read or send; messages are 1-2000 characters and cannot be edited or deleted', async () => {
    expect(await errorOf(db, ID.custA2, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA2}','hi')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','')`)).toMatch(/messages_body_len/);
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','${'x'.repeat(2001)}')`)).toMatch(/messages_body_len/);
    expect(await as(db, ID.custA, `update messages set body = 'edited' returning id`)).toHaveLength(0);
    await as(db, ID.custA, `delete from messages`);
    expect((await db.query<{ n: number }>('select count(*)::int as n from messages')).rows[0]?.n).toBe(1);
  });
  it('a member can mark their own chat read but cannot join another conversation', async () => {
    expect(await as(db, ID.custA, `update conversation_members set last_read_at = now() where conversation_id = '${ID.conv}' returning user_id`)).toHaveLength(1);
    const other = await as(db, ID.custA, `update conversation_members set last_read_at = now() where user_id = '${ID.vendorA}' returning user_id`);
    expect(other).toHaveLength(0);
    expect(await errorOf(db, ID.custA2, `update conversation_members set user_id = '${ID.custA2}'`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA2, `insert into conversation_members values ('${ID.conv}','${ID.custA2}')`)).not.toBeNull();
  });
});
''')

p.apply()
