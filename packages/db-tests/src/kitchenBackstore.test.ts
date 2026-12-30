import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

type Board = {
  shop_name: string; kitchen: boolean; is_vendor: boolean; drivers: { driver_id: string; open_jobs: number }[];
  orders: { id: string; status: string; ready_at: string | null; declined_at: string | null; fulfilment: string; driver_id: string | null; collect_minor: number | null; currency: string; items: { title: string; quantity: number; choices: string[] }[] }[];
};
let db: PGlite;
let noodles: string;
beforeEach(async () => {
  db = await makeDb();
  await su(`update vendors set address = '1 Test Road' where id = '${ID.vendorA}'`);
  noodles = (await db.query<{ id: string }>(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, type) values ('${ID.fA}','${ID.vendorA}','${ID.cat}','Noodles',12000,'product') returning id`)).rows[0]!.id;
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const newPerson = async (phone: string) => (await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('${phone}', '{"role":"vendor"}'::jsonb) returning id`)).rows[0]!.id;
const invites = async (who: string) => (await as<{ r: { id: string; shop_name: string }[] }>(db, who, 'select public.my_shop_invites() as r'))[0]!.r;
const staffOf = async (vendor: string, phone: string) => {
  const id = await newPerson(phone);
  await as(db, vendor, `select public.invite_shop_staff('${phone}')`);
  await as(db, id, `select public.join_shop('${(await invites(id))[0]!.id}')`);
  return id;
};
const board = async (who: string) => (await as<{ b: Board | null }>(db, who, 'select public.store_board() as b'))[0]!.b;
const place = async () => {
  return (await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${noodles}","quantity":2}]'::jsonb, null, 'cash', null, null, 'pickup') as id`))[0]!.id;
};
const statusOf = async (id: string) => (await db.query<{ status: string; cancel_reason: string | null }>(`select status, cancel_reason from orders where id = '${id}'`)).rows[0]!;
const told = async (who: string) => (await db.query<{ k: string }>(`select data->>'messageKey' as k from notifications where user_id = '${who}' order by created_at`)).rows.map((r) => r.k);
const roleOf = async (id: string) => (await db.query<{ role: string }>(`select role::text as role from profiles where id = '${id}'`)).rows[0]!.role;
const answer = (who: string, id: string, yes: boolean) => errorOf(db, who, `select public.store_answer('${id}', ${yes})`);
const ready = (who: string, id: string, yes = true) => errorOf(db, who, `select public.store_ready('${id}', ${yes})`);
const driverOf = async (vendor: string, phone: string) => {
  const id = await newPerson(phone);
  const token = (await as<{ t: string }>(db, vendor, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, id, `select public.accept_team_invite('${token}')`);
  return id;
};
const deliveryOrder = async () => { const id = await place(); await su(`alter table orders disable trigger user; update orders set fulfilment = 'delivery' where id = '${id}'; alter table orders enable trigger user`); return id; };

describe('Shop staff: inviting and joining', () => {
  it('only an approved vendor with Pro can invite, by phone number', async () => {
    expect(await errorOf(db, ID.custA, `select public.invite_shop_staff('0812345678')`)).toContain('only approved vendors');
    expect(await errorOf(db, ID.vendorB, `select public.invite_shop_staff('0812345678')`)).toContain('only approved vendors');
    expect(await errorOf(db, 'anon', `select public.invite_shop_staff('0812345678')`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.invite_shop_staff('123')`)).toContain('8 to 15 digits');
    await su('update pro_settings set everyone_pro = false');
    expect(await errorOf(db, ID.vendorA, `select public.invite_shop_staff('0812345678')`)).toContain('Pro feature');
  });

  it('only the invited phone sees and accepts the invitation, then works for that one shop', async () => {
    const mint = await newPerson('+66812345678');
    const other = await newPerson('+66899999999');
    await as(db, ID.vendorA, `select public.invite_shop_staff('081 234 5678')`);
    const offer = (await invites(mint))[0]!;
    expect(offer.shop_name).toBe('Shop A');
    expect(await invites(other)).toEqual([]);
    expect(await errorOf(db, other, `select public.join_shop('${offer.id}')`)).toContain('not valid any more');
    expect(await errorOf(db, ID.custA, `select public.join_shop('${offer.id}')`)).toContain('cannot join a shop');
    expect(await errorOf(db, ID.vendorA2, `select public.join_shop('${offer.id}')`)).toContain('already has a shop');
    expect(await errorOf(db, mint, `select public.join_shop('${offer.id}')`)).toBeNull();
    expect(await roleOf(mint)).toBe('shop_staff');
    expect(await told(ID.vendorA)).toContain('staff.joined');
    await as(db, ID.vendorA2, `select public.invite_shop_staff('0812345678')`);
    expect(await invites(mint)).toEqual([]);
    const second = (await db.query<{ id: string }>(`select id from shop_staff_invites where vendor_id = '${ID.vendorA2}'`)).rows[0]!.id;
    expect(await errorOf(db, mint, `select public.join_shop('${second}')`)).toContain('already work for a shop');
  });

  it('the vendor cancels an invitation and removes staff; staff can leave; nobody else can', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const nok = await staffOf(ID.vendorA, '+66812345679');
    const list = (await as<{ r: { staff: { staff_id: string }[]; invites: { id: string }[] } }>(db, ID.vendorA, 'select public.my_shop_staff() as r'))[0]!.r;
    expect(list.staff.map((s) => s.staff_id).sort()).toEqual([mint, nok].sort());
    expect(list.invites).toEqual([]);
    expect(await errorOf(db, ID.vendorA2, `select public.remove_shop_staff('${mint}')`)).toContain('not your shop staff');
    expect(await errorOf(db, mint, `select public.my_shop_staff()`)).toContain('only vendors');
    await as(db, ID.vendorA, `select public.remove_shop_staff('${mint}')`);
    await as(db, nok, 'select public.leave_shop()');
    for (const id of [mint, nok]) { expect(await roleOf(id)).toBe('vendor'); expect(await board(id)).toBeNull(); }
    await as(db, ID.vendorA, `select public.invite_shop_staff('0812345678')`);
    const open = (await invites(mint))[0]!;
    expect(await errorOf(db, ID.vendorA2, `select public.cancel_shop_staff_invite('${open.id}')`)).toContain('not found');
    await as(db, ID.vendorA, `select public.cancel_shop_staff_invite('${open.id}')`);
    expect(await invites(mint)).toEqual([]);
  });

  it('the tables are closed', async () => {
    for (const t of ['shop_staff', 'shop_staff_invites']) expect(await errorOf(db, ID.vendorA, `select * from ${t}`)).toContain('permission denied');
  });
});

describe('The order lists', () => {
  it('shows product orders to the vendor and the staff of that shop, without prices or customer data', async () => {
    const id = await place();
    await su(`alter table orders disable trigger user; update orders set payment_method = 'promptpay' where id = '${id}'; alter table orders enable trigger user`);
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const elsewhere = await staffOf(ID.vendorA2, '+66812345679');
    for (const who of [ID.vendorA, mint]) {
      const b = (await board(who))!;
      expect(b.orders.map((o) => o.id)).toEqual([id]); // the seeded service order at the customer's place is not here
      expect(b.orders[0]).toMatchObject({ status: 'requested', fulfilment: 'pickup', collect_minor: null, items: [{ title: 'Noodles', quantity: 2, choices: [] }] });
      expect(JSON.stringify(b)).not.toMatch(/customer|price|12000|24000|Cust A/);
      expect(b.is_vendor).toBe(who === ID.vendorA);
    }
    expect((await board(elsewhere))!.orders).toEqual([]);
    expect(await board(ID.custA)).toBeNull();
    expect(await errorOf(db, 'anon', 'select public.store_board()')).not.toBeNull();
    // The staff member still cannot read orders, items or the private location themselves.
    for (const t of ['orders', 'order_items', 'order_private_location', 'order_completion_codes']) expect(await as(db, mint, `select * from ${t}`)).toEqual([]);
  });

  it('shows the amount only on a pickup paid in cash', async () => {
    await place();
    await deliveryOrder();
    const o = (await board(ID.vendorA))!.orders;
    expect(o.map((x) => [x.fulfilment, x.collect_minor]).sort()).toEqual([['delivery', null], ['pickup', 24000]]);
  });

  it('is Kitchen when the Master switched Restaurant on for the category, else BackStore', async () => {
    expect((await board(ID.vendorA))!.kitchen).toBe(false);
    await as(db, ID.vendorA, `update categories set is_restaurant = true where id = '${ID.cat}'`);
    expect((await board(ID.vendorA))!.kitchen).toBe(false);
    await as(db, ID.master, `update categories set is_restaurant = true where id = '${ID.cat}'`);
    expect((await board(ID.vendorA))!.kitchen).toBe(true);
  });
});

describe('Working an order', () => {
  it('tells the staff once about a new order, and staff accept it', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await told(mint)).toEqual(['order.new_request']);
    expect(await answer(ID.vendorA2, id, true)).toContain('order not found');
    expect(await answer(ID.custA, id, true)).toContain('order not found');
    expect(await answer(mint, id, true)).toBeNull();
    expect((await statusOf(id)).status).toBe('accepted');
    expect(await told(ID.custA)).toContain('order.accepted');
    expect(await answer(mint, id, true)).toContain('illegal order transition');
    expect(await answer(mint, id, false)).toContain('illegal order transition'); // after accepting only the vendor can cancel
  });

  it('a decline by staff counts as declined by the vendor and gives no strike', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await answer(mint, id, false)).toBeNull();
    expect(await statusOf(id)).toEqual({ status: 'cancelled', cancel_reason: 'vendor' });
    expect((await db.query('select 1 from vendor_strikes')).rows).toHaveLength(0);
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

  it('Ready and back to Preparing; only through the function; the pickup customer is told', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await ready(mint, id)).toContain('illegal order transition');
    await answer(mint, id, true);
    expect(await errorOf(db, ID.vendorA, `update orders set ready_at = now() where id = '${id}'`)).toContain('order details are fixed');
    expect(await ready(mint, id)).toBeNull();
    expect((await board(mint))!.orders[0]!.ready_at).not.toBeNull();
    expect(await told(ID.custA)).toContain('order.ready_pickup');
    expect(await ready(mint, id, false)).toBeNull();
    expect((await board(mint))!.orders[0]!.ready_at).toBeNull();
  });

  it('Manual: staff give the order to a driver of the Team, who hears when it is ready and goes On my way', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const driver = await driverOf(ID.vendorA, '+66811111111');
    const stranger = await driverOf(ID.vendorA2, '+66822222222');
    const id = await deliveryOrder();
    const assign = (who: string, d: string) => errorOf(db, who, `select public.assign_order('${id}', '${d}')`);
    expect(await assign(mint, driver)).toContain('after you accept');
    await answer(mint, id, true);
    expect(await assign(mint, stranger)).toContain('not on your Team');
    expect(await assign(stranger, stranger)).toContain('order not found');
    expect(await assign(mint, driver)).toBeNull();
    const b = (await board(mint))!;
    expect(b.drivers).toMatchObject([{ driver_id: driver, open_jobs: 1 }]);
    expect(b.orders[0]!.driver_id).toBe(driver);
    await ready(mint, id);
    expect(await told(driver)).toEqual(['job.new', 'job.ready']);
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/a.jpg')`)).toContain('only a pickup');
    expect(await errorOf(db, driver, `update orders set status = 'on_the_way' where id = '${id}'`)).toBeNull();
    expect((await board(mint))!.orders[0]!.status).toBe('on_the_way');
    expect(await ready(mint, id, false)).toContain('illegal order transition');
  });

  it('a pickup is handed over with a proof photo and the code', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    const hand = (code: string, photo = `${id}/p.jpg`) => errorOf(db, mint, `select public.store_hand_over('${id}', '${photo}', ${code})`);
    const code = (await db.query<{ code: string }>(`select code from order_completion_codes where order_id = '${id}'`)).rows[0]!.code;
    await answer(mint, id, true);
    expect(await hand(`'${code}'`)).toContain('illegal order transition'); // not Ready yet
    await ready(mint, id);
    expect(await hand(`'${code === '0000' ? '0001' : '0000'}'`)).toContain('wrong code');
    expect(await hand(`'${code}'`, 'elsewhere/p.jpg')).toContain('invalid photo path');
    expect((await statusOf(id)).status).toBe('accepted'); // nothing half done
    expect(await hand(`'${code}'`)).toBeNull();
    const o = (await db.query<{ status: string; m: string; n: number }>(`select status, completion_method as m, proof_photo_count as n from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ status: 'done', m: 'code', n: 1 });
    expect((await board(mint))!.orders).toEqual([]);
  });

  it('a pickup the vendor already started in the vendor app can still be handed over, also without the code', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    await answer(mint, id, true);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'started' where id = '${id}'`)).toBeNull();
    expect((await board(mint))!.orders[0]!.status).toBe('started');
    expect(await ready(mint, id)).toContain('illegal order transition');
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/p.jpg')`)).toBeNull();
    const o = (await db.query<{ status: string; confirmed: boolean; n: number }>(`select status, completion_confirmed_at is not null as confirmed, proof_photo_count as n from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ status: 'done', confirmed: false, n: 1 }); // without the code the customer still confirms it themselves
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/q.jpg')`)).toContain('illegal order transition');
  });

  it('photo files: Shop staff only for a pickup of their own shop', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const elsewhere = await staffOf(ID.vendorA2, '+66812345679');
    const pickup = await place();
    const delivery = await deliveryOrder();
    const may = async (who: string, id: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '${who}', false)`); return (await db.query<{ ok: boolean }>(`select app.order_folder_access('${id}', true) as ok`)).rows[0]!.ok; };
    expect([await may(mint, pickup), await may(mint, delivery), await may(elsewhere, pickup)]).toEqual([true, false, false]);
  });
});

describe('Shop staff have no other power', () => {
  it('cannot change orders, the shop or prices', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    await as(db, mint, `update orders set status = 'accepted' where id = '${id}'`);
    expect((await statusOf(id)).status).toBe('requested');
    await as(db, mint, `update offers set price_minor = 1 where id = '${noodles}'`);
    await as(db, mint, `update vendors set shop_name = 'Mine' where id = '${ID.vendorA}'`);
    expect((await db.query(`select 1 from offers o join vendors v on v.id = o.vendor_id where o.id = '${noodles}' and o.price_minor = 12000 and v.shop_name = 'Shop A'`)).rows).toHaveLength(1);
    expect(await errorOf(db, mint, `select public.my_team()`)).toContain('only vendors');
    expect(await errorOf(db, mint, `select public.order_people('${id}')`)).toContain('order not found');
  });
});
