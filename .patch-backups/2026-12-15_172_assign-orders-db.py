"""Phase 36A: Assign orders to Team drivers, database part (migration 0048). Plan: MASTER_PLAN Release 1.5 "Vendor's own drivers and team":
assign each order to themselves or a team member; team members see only jobs assigned to them; the customer sees the assigned driver; same proof of delivery.
User decisions 2026-12-15: a driver sees the customer's name and exact address (no phone); the driver marks Done with a proof photo and the completion
code; only the vendor marks Paid."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("172_assign-orders-db")

p.create("supabase/migrations/0048_assign_orders.sql", r"""-- 0048: Assign orders to Team drivers (Phase 36A).
-- orders.assigned_driver is empty when the vendor does the job. A driver is "working" an order only while still on that vendor's Team, so a driver who
-- leaves or is removed loses sight of every order at once; open orders go back to the vendor and finished ones keep the name for the history.
-- A driver may: read the order, its items and photos, the customer's exact location once accepted, write the live pin, add photos, move the status
-- on_the_way -> arrived -> started -> done, and confirm completion with the code. A driver may NOT: cancel, accept, change price or assignment,
-- propose extras, mark paid, or chat (the chat stays between customer and vendor).

alter table orders add column assigned_driver uuid references profiles(id) on delete set null;
create index orders_assigned_driver_idx on orders (assigned_driver) where assigned_driver is not null;

-- True for the signed-in driver of an order of this vendor, who is still on that vendor's Team.
create function app.drives(p_vendor uuid, p_driver uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select p_driver is not null and p_driver = auth.uid()
     and exists (select 1 from team_members m where m.vendor_id = p_vendor and m.driver_id = p_driver)
$$;

-- ===== Who can read and write what =====
drop policy orders_party on orders;
create policy orders_party on orders for select to authenticated
  using (customer_id = auth.uid() or vendor_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master() or app.is_staff_of(franchise_id));
drop policy orders_vendor_update on orders;
create policy orders_vendor_update on orders for update to authenticated
  using (vendor_id = auth.uid() or customer_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master())
  with check (vendor_id = auth.uid() or customer_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master());

drop policy private_loc_vendor_after_accept on order_private_location;
create policy private_loc_vendor_after_accept on order_private_location for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status <> 'requested' and o.status <> 'cancelled'));

drop policy live_loc_vendor_write on vendor_live_location;
create policy live_loc_vendor_write on vendor_live_location for all to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status = 'on_the_way'))
  with check (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status = 'on_the_way'));

drop policy items_party_read on order_items;
create policy items_party_read on order_items for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or app.is_master() or app.is_staff_of(o.franchise_id))));
drop policy extras_party_read on order_extras;
create policy extras_party_read on order_extras for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or app.is_master() or app.is_staff_of(o.franchise_id))));
drop policy order_photos_read on order_photos;
create policy order_photos_read on order_photos for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)))
         or app.is_master() or app.is_staff_of(franchise_id));

-- Photo files (storage) follow the same rule: the folder is the order id.
create or replace function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)
           or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;

-- The assignment and the driver's limits are enforced in the database, not in the app.
create function app.guard_assignment() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is null or internal or app.is_master() then return new; end if;
  if new.assigned_driver is distinct from old.assigned_driver then raise exception 'orders are assigned with Assign only'; end if;
  if caller is distinct from old.vendor_id and app.drives(old.vendor_id, old.assigned_driver)
     and new.status is distinct from old.status and new.status not in ('on_the_way', 'arrived', 'started', 'done') then
    raise exception 'drivers can only move a job forward; the vendor accepts and cancels';
  end if;
  return new;
end $$;
create trigger orders_guard_assignment before update on orders for each row execute function app.guard_assignment();

-- Open orders go back to the vendor when the driver leaves the Team or is removed.
create function app.free_driver_orders() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = null where assigned_driver = old.driver_id and vendor_id = old.vendor_id and status not in ('done', 'cancelled');
  perform set_config('app.order_internal', '', true);
  return old;
end $$;
create trigger team_members_free_orders after delete on team_members for each row execute function app.free_driver_orders();

-- ===== Functions =====
create function public.assign_order(p_order uuid, p_driver uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id <> caller then raise exception 'order not found'; end if;
  if o.status <> 'accepted' then raise exception 'an order can be assigned after you accept it and before it is on the way'; end if;
  if p_driver is not null and not exists (select 1 from team_members where vendor_id = caller and driver_id = p_driver) then
    raise exception 'that driver is not on your Team';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = p_driver where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

-- Who is on an order, for the people who may see them: the customer, vendor and Master see the driver; the driver and Master see the customer's name.
create function public.order_people(p_order uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; is_driver boolean; seen_driver jsonb; seen_customer jsonb;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  is_driver := app.drives(o.vendor_id, o.assigned_driver);
  if o.id is null or not (caller in (o.customer_id, o.vendor_id) or is_driver or app.is_master() or app.is_staff_of(o.franchise_id)) then raise exception 'order not found'; end if;
  if o.assigned_driver is not null and o.status not in ('requested', 'cancelled') then
    select jsonb_build_object('id', p.id, 'name', p.display_name) into seen_driver from profiles p where p.id = o.assigned_driver;
  end if;
  if is_driver or app.is_master() or app.is_staff_of(o.franchise_id) then
    select jsonb_build_object('name', p.display_name) into seen_customer from profiles p where p.id = o.customer_id;
  end if;
  return jsonb_build_object('driver', seen_driver, 'customer', seen_customer);
end $$;

-- Photos: the vendor or the assigned driver (was: the vendor only). The message text is unchanged because the app and tests match on it.
create or replace function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or (o.vendor_id <> caller and not app.drives(o.vendor_id, o.assigned_driver)) then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;

-- Completion: the vendor or the assigned driver enters the code the customer shows; the customer can confirm without it.
create or replace function public.confirm_completion(p_order uuid, p_code text default null) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; real_code text; method text; worker boolean;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  worker := auth.uid() = o.vendor_id or app.drives(o.vendor_id, o.assigned_driver);
  if not worker and auth.uid() is distinct from o.customer_id then raise exception 'not allowed'; end if;
  if o.status not in ('started', 'done') then raise exception 'the job has not started yet'; end if;
  if o.completion_confirmed_at is not null then return; end if;
  if worker then
    select code into real_code from order_completion_codes where order_id = p_order;
    if p_code is null or p_code is distinct from real_code then raise exception 'wrong code'; end if;
    method := 'code';
  else
    method := 'customer';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set completion_confirmed_at = now(), completion_method = method where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

revoke all on function public.assign_order(uuid, uuid), public.order_people(uuid) from public, anon;
grant execute on function public.assign_order(uuid, uuid), public.order_people(uuid) to authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts",
               "  await db.exec(migration('0047_team_invite_preview.sql'));\n",
               "  await db.exec(migration('0047_team_invite_preview.sql'));\n  await db.exec(migration('0048_assign_orders.sql'));\n", done_if="0048_assign_orders")

p.create("packages/db-tests/src/assignOrders.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
beforeEach(async () => {
  db = await makeDb();
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990001', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  await db.exec(`update profiles set display_name = 'Noi Driver' where id = '${driver}'; update profiles set display_name = 'Customer Som' where id = '${ID.custA}'`);
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return db.query(sql); };
const status = (who: string, to: string) => errorOf(db, who, `update orders set status = '${to}' where id = '${ID.orderA}' returning id`);
const accept = () => as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
const assign = (who: string, order: string, to: string | null) => errorOf(db, who, `select public.assign_order('${order}', ${to === null ? 'null' : `'${to}'`})`);
const mine = async (who: string) => (await as<{ id: string }>(db, who, 'select id from orders')).map((r) => r.id);

describe('Assign: who may assign what', () => {
  it('only the vendor of an accepted order, only to a Team member, or to nobody', async () => {
    expect(await assign(ID.vendorA, ID.orderA, driver)).toContain('after you accept it');
    await accept();
    expect(await assign(ID.custA, ID.orderA, driver)).toContain('order not found');
    expect(await assign(ID.vendorA2, ID.orderA, driver)).toContain('order not found');
    expect(await assign(driver, ID.orderA, driver)).toContain('order not found');
    expect(await assign(ID.vendorA, ID.orderA, ID.custA)).toContain('not on your Team');
    expect(await assign(ID.vendorA, ID.orderA, driver)).toBeNull();
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: driver });
    expect(await assign(ID.vendorA, ID.orderA, null)).toBeNull();
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: null });
  });
  it('cannot be assigned any other way', async () => {
    await accept();
    expect(await errorOf(db, ID.vendorA, `update orders set assigned_driver = '${driver}' where id = '${ID.orderA}'`)).toContain('Assign only');
    expect(await errorOf(db, ID.custA, `update orders set assigned_driver = '${driver}' where id = '${ID.orderA}'`)).not.toBeNull();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await errorOf(db, driver, `update orders set assigned_driver = null where id = '${ID.orderA}'`)).toContain('Assign only');
  });
});

describe('Driver mode: what a driver sees and does', () => {
  it('sees nothing until assigned, then only that order with its items and exact location', async () => {
    await accept();
    expect(await mine(driver)).toEqual([]);
    expect(await as(db, driver, 'select * from order_private_location')).toHaveLength(0);
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await mine(driver)).toEqual([ID.orderA]);
    expect(await as(db, driver, 'select * from order_private_location')).toHaveLength(1);
    expect((await as(db, driver, 'select id from order_items')).length).toBe((await su(`select id from order_items where order_id = '${ID.orderA}'`)).rows.length);
    expect(await as(db, driver, 'select * from conversations')).toHaveLength(0);
  });
  it('does the whole job: on my way, live pin, arrive, start, proof photo, done, completion code', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await status(driver, 'on_the_way')).toBeNull();
    expect(await errorOf(db, driver, `update vendor_live_location set lat = 13.71 where order_id = '${ID.orderA}'`)).toBeNull();
    expect(await status(driver, 'arrived')).toBeNull();
    expect(await status(driver, 'started')).toBeNull();
    expect(await status(driver, 'done')).toContain('proof photo');
    expect(await errorOf(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`)).toBeNull();
    expect(await as(db, ID.custA, 'select path from order_photos')).toHaveLength(1);
    expect(await status(driver, 'done')).toBeNull();
    expect(await errorOf(db, driver, `select public.confirm_completion('${ID.orderA}', 'wrong')`)).toContain('wrong code');
    const code = (await su(`select code from order_completion_codes where order_id = '${ID.orderA}'`)).rows[0] as { code: string };
    expect(await errorOf(db, driver, `select public.confirm_completion('${ID.orderA}', '${code.code}')`)).toBeNull();
    expect((await su(`select completion_method from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ completion_method: 'code' });
  });
  it('cannot cancel, change the price, mark paid, propose extras, or touch another vendor\'s order', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await status(driver, 'cancelled')).toContain('only move a job forward');
    expect(await errorOf(db, driver, `update orders set locked_price_minor = 1 where id = '${ID.orderA}'`)).not.toBeNull();
    await status(driver, 'on_the_way'); await status(driver, 'arrived'); await status(driver, 'started');
    expect(await errorOf(db, driver, `select public.mark_paid('${ID.orderA}')`)).toContain('not allowed');
    expect(await errorOf(db, driver, `insert into order_extras (order_id, description, amount_minor) values ('${ID.orderA}', 'x', 100)`)).not.toBeNull();
    expect(await errorOf(db, driver, `update orders set status = 'done' where id = '${ID.orderB}'`)).toBeNull(); // updates no rows: not visible to the driver
    expect((await su(`select status from orders where id = '${ID.orderB}'`)).rows[0]).not.toEqual({ status: 'done' });
  });
  it('another driver on the same Team does not see the order', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990002', '{"role":"vendor"}'::jsonb) returning id`);
    const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
    await as(db, u.rows[0]!.id, `select public.accept_team_invite('${token}')`);
    expect(await mine(u.rows[0]!.id)).toEqual([]);
  });
});

describe('Who sees whom', () => {
  it('the customer and vendor see the driver; the driver sees the customer name; strangers see nothing', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    const people = async (who: string) => (await as<{ r: { driver: { name: string } | null; customer: { name: string } | null } }>(db, who, `select public.order_people('${ID.orderA}') as r`))[0]!.r;
    expect(await people(ID.custA)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: null });
    expect(await people(ID.vendorA)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: null });
    expect(await people(driver)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: { name: 'Customer Som' } });
    expect(await errorOf(db, ID.custA2, `select public.order_people('${ID.orderA}')`)).toContain('order not found');
    expect(await errorOf(db, ID.vendorB, `select public.order_people('${ID.orderA}')`)).toContain('order not found');
  });
});

describe('Leaving or removal', () => {
  it('frees open orders at once and ends the driver\'s view; done orders keep the name for the history', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    await as(db, ID.vendorA, `select public.remove_team_member('${driver}')`);
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: null });
    expect(await mine(driver)).toEqual([]);
  });
  it('a finished order stays assigned but the driver who left cannot read it', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    for (const to of ['on_the_way', 'arrived', 'started']) await status(driver, to);
    await as(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`);
    expect(await status(driver, 'done')).toBeNull();
    await as(db, driver, 'select public.leave_team()');
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: driver });
    expect(await mine(driver)).toEqual([]);
  });
});
""")

p.create("packages/types/src/orderPeople.ts", r"""import { z } from 'zod';

/** Who is on an order, as the database function public.order_people (migration 0048) answers. The customer name is only given to the driver and the Master. */
export const OrderPeopleRowSchema = z.object({
  driver: z.object({ id: z.string().uuid(), name: z.string().nullable() }).nullable(),
  customer: z.object({ name: z.string().nullable() }).nullable(),
});
export type OrderPeopleView = { driver: { id: string; name: string | null } | null; customerName: string | null };
export const toOrderPeopleView = (row: z.infer<typeof OrderPeopleRowSchema>): OrderPeopleView => ({
  driver: row.driver, customerName: row.customer === null ? null : row.customer.name,
});
""")
p.create("packages/types/src/orderPeople.test.ts", r"""import { describe, expect, it } from 'vitest';
import { OrderPeopleRowSchema, toOrderPeopleView } from './orderPeople';

describe('order people', () => {
  it('maps a driver and a customer name', () => {
    const row = OrderPeopleRowSchema.parse({ driver: { id: '00000000-0000-0000-0000-000000000001', name: 'Noi' }, customer: { name: 'Som' } });
    expect(toOrderPeopleView(row)).toEqual({ driver: { id: '00000000-0000-0000-0000-000000000001', name: 'Noi' }, customerName: 'Som' });
  });
  it('maps nobody', () => {
    expect(toOrderPeopleView(OrderPeopleRowSchema.parse({ driver: null, customer: null }))).toEqual({ driver: null, customerName: null });
  });
  it('rejects a driver without an id', () => {
    expect(OrderPeopleRowSchema.safeParse({ driver: { name: 'x' }, customer: null }).success).toBe(false);
  });
});
""")
p.replace_once("packages/types/src/index.ts", "export * from './team';\n", "export * from './team';\nexport * from './orderPeople';\n", done_if="./orderPeople")

OV = "packages/types/src/orderView.ts"
p.replace_once(OV, "  customer_paid_confirmed_at: z.string().nullable().optional(),\n  franchises:",
               "  customer_paid_confirmed_at: z.string().nullable().optional(),\n  // Phase 36 (migration 0048). Optional so rows from an older database still read.\n  assigned_driver: z.string().uuid().nullable().optional(),\n  franchises:", done_if="assigned_driver: z.string()")
p.replace_once(OV, "  vendorMarkedPaid: boolean; paymentConfirmed: boolean;\n};",
               "  vendorMarkedPaid: boolean; paymentConfirmed: boolean;\n  /** The Team driver the vendor assigned, or null when the vendor does the job. */\n  assignedDriverId: string | null;\n};", done_if="assignedDriverId: string | null")
p.replace_once(OV, "paymentConfirmed: (row.customer_paid_confirmed_at ?? null) !== null,\n});",
               "paymentConfirmed: (row.customer_paid_confirmed_at ?? null) !== null,\n  assignedDriverId: row.assigned_driver ?? null,\n});", done_if="assignedDriverId: row.assigned_driver")

OA = "packages/supabase/src/orders.ts"
p.replace_once(OA, "  DEFAULT_TIME_ZONE, ExtraRowSchema, OrderItemRowSchema, OrderRowSchema, PlaceOrderInputSchema, ScheduleSlotSchema, placeOrderRpcArgs,\n  toExtraView, toItemView, toOrderView,\n  type ExtraView, type OrderItemView, type OrderStatus, type OrderView,",
               "  DEFAULT_TIME_ZONE, ExtraRowSchema, OrderItemRowSchema, OrderPeopleRowSchema, OrderRowSchema, PlaceOrderInputSchema, ScheduleSlotSchema, placeOrderRpcArgs,\n  toExtraView, toItemView, toOrderPeopleView, toOrderView,\n  type ExtraView, type OrderItemView, type OrderPeopleView, type OrderStatus, type OrderView,", done_if="OrderPeopleRowSchema")
p.replace_once(OA, "  async setStatus(orderId: string, status: OrderStatus): Promise<ApiResult<true>> {",
               """  /** Vendor: give an accepted order to a Team driver, or pass null to do it yourself (migration 0048). */
  async assign(orderId: string, driverId: string | null): Promise<ApiResult<true>> {
    const { error } = await client.rpc('assign_order', { p_order: orderId, p_driver: driverId });
    return error ? failed(error) : ok(true);
  },

  /** The driver on an order, for the customer, vendor and driver; the customer's name, for the driver only. */
  async people(orderId: string): Promise<ApiResult<OrderPeopleView>> {
    const { data, error } = await client.rpc('order_people', { p_order: orderId });
    if (error) return failed(error);
    const parsed = OrderPeopleRowSchema.safeParse(data);
    return parsed.success ? ok(toOrderPeopleView(parsed.data)) : unexpected();
  },

  async setStatus(orderId: string, status: OrderStatus): Promise<ApiResult<true>> {""", done_if="async assign(orderId")

p.replace_once("docs/STATUS.md", "- Phase 35B (2026-12-15):",
               "- Phase 36A (2026-12-15): Assign orders, database part (migration 0048, not yet applied to TEST): `orders.assigned_driver`; `assign_order` (vendor, accepted orders, Team members only, or null to do it yourself); a driver, while on that vendor's Team, reads the order, items, photos and exact location, writes the live pin, adds photos, moves the status on_the_way/arrived/started/done and enters the completion code; a driver cannot cancel, accept, change price or assignment, propose extras or mark paid; open orders return to the vendor when the driver leaves or is removed; `order_people` (customer and vendor see the driver's name; the driver sees the customer's name, no phone). User decisions 2026-12-15: name and exact address, no phone; the driver marks Done with proof photo and the code, the vendor marks Paid. Gaps: no driver photo (profiles has no photo column), no push to the driver when assigned, no busy/free map. Screens: 36B vendor app, 36C customer app.\n- Phase 35B (2026-12-15):",
               done_if="Phase 36A (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 36A (migration 0048): the database for Assign. A vendor can give an accepted order to a Team driver; the driver sees only that job (items, exact location, photos), can move it on the way, arrived, started and done with a proof photo and the completion code, and cannot cancel, change the price or mark it paid. The customer and vendor can see the driver's name. Screens come next (36B, 36C).\n",
               done_if="Phase 36A (migration 0048)")
p.apply()
