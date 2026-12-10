import { beforeEach, describe, expect, it } from 'vitest';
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
