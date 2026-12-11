import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101'; // instant request
let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
});

const CAT_CLEAN = '00000000-0000-4000-8000-000000000102'; // not instant
const advance = async (...to: string[]) => { for (const st of to) await su(`update orders set status = '${st}' where id = '${ID.orderA}'`); };
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };

// Seeded provider A is online at 13.75, 100.5 in category Plumbing.
const request = (who: string = ID.custA, cat: string = CAT_PLUMB, lat = 13.7563, lng = 100.5018) =>
  as<{ id: string }>(db, who, `select public.create_request('${cat}', 'Leaking tap', 50000, 'cash', ${lat}, ${lng}) as id`).then((r) => r[0]?.id ?? '');
const open = async (who: string) => as<{ id: string; distance_m: number; rounded_lat: number; rounded_lng: number }>(db, who, 'select * from public.open_requests_for_vendor()');

describe('Request now: creating and finding requests', () => {
  it('a customer can request an instant service; the provider sees only a rounded area', async () => {
    const id = await request();
    const seen = await open(ID.vendorA);
    expect(seen.map((r) => r.id)).toEqual([id]);
    expect(seen[0]).toMatchObject({ rounded_lat: 13.76, rounded_lng: 100.5 });
    expect(JSON.stringify(seen)).not.toContain('13.7563');
    expect(await as(db, ID.vendorA, 'select * from service_requests')).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select * from request_private_location')).toHaveLength(0);
    expect(await as(db, ID.custA, 'select * from request_private_location')).toHaveLength(1);
  });
  it('only customers, only instant categories, only valid input', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).toContain('only customers');
    expect(await errorOf(db, 'anon', `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_CLEAN}', '', null, 'cash', 13.7, 100.5)`)).toContain('cannot be requested instantly');
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 99, 100.5)`)).toContain('invalid location');
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '${'x'.repeat(501)}', null, 'cash', 13.7, 100.5)`)).not.toBeNull();
  });
  it('at most three open requests per customer', async () => {
    await request(); await request(); await request();
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).toContain('too many open requests');
  });
  it('providers who are offline, in another franchise, another category, or too far never see it', async () => {
    await request();
    expect(await open(ID.vendorA2)).toHaveLength(0);            // offline
    expect(await open(ID.vendorB)).toHaveLength(0);             // other franchise
    await su(`update vendors set category_id = null where id = '${ID.vendorA}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);             // no category
    await su(`update vendors set category_id = '${CAT_PLUMB}', lat = 14.5 where id = '${ID.vendorA}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);             // ~86 km away
    expect(await open(ID.custA)).toHaveLength(0);               // not a provider
  });
  it('the search widens over time: 3 km, then 5 km, then 10 km, and the request expires', async () => {
    const id = await request(); // provider A is about 1.4 km away from the rounded point
    await su(`update vendors set lat = 13.80 where id = '${ID.vendorA}'`); // ~4.4 km north
    expect(await open(ID.vendorA)).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '3 minutes', expires_at = now() + interval '7 minutes' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(1);
    await su(`update vendors set lat = 13.84 where id = '${ID.vendorA}'`); // ~8.9 km
    expect(await open(ID.vendorA)).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '5 minutes', expires_at = now() + interval '5 minutes' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(1);
    await su(`update service_requests set expires_at = now() - interval '1 second' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
});

describe('Request now: offers and choosing', () => {
  const respond = (who: string, id: string, price = 45000, eta = 20) => as<{ r: string }>(db, who, `select public.respond_to_request('${id}', ${price}, ${eta}) as r`);

  it('a provider answers with price and arrival time; the customer sees offers cheapest first with distance', async () => {
    const id = await request();
    await su(`update vendors set online = true, lat = 13.77, lng = 100.5 where id = '${ID.vendorA2}'`);
    await respond(ID.vendorA, id, 45000, 20);
    await respond(ID.vendorA2, id, 30000, 40);
    const offers = await as<{ shop_name: string; price_minor: number; eta_minutes: number; distance_m: number }>(db, ID.custA, `select * from public.request_offers_for('${id}')`);
    expect(offers.map((o) => [o.shop_name, o.price_minor, o.eta_minutes])).toEqual([['Shop A2 (offline)', 30000, 40], ['Shop A', 45000, 20]]);
    expect(offers.every((o) => o.distance_m > 0)).toBe(true);
    expect(await as(db, ID.custA2, `select * from public.request_offers_for('${id}')`)).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select id from request_offers')).toHaveLength(1);
  });
  it('answering again updates the same offer; bad numbers and closed requests are refused', async () => {
    const id = await request();
    await respond(ID.vendorA, id, 45000, 20);
    await respond(ID.vendorA, id, 40000, 15);
    expect(Number((await db.query<{ n: string }>(`select count(*) n from request_offers`)).rows[0]?.n)).toBe(1);
    expect((await db.query<{ p: number }>(`select price_minor p from request_offers`)).rows[0]?.p).toBe(40000);
    expect(await errorOf(db, ID.vendorA, `select public.respond_to_request('${id}', -1, 20)`)).toContain('invalid price');
    expect(await errorOf(db, ID.vendorA, `select public.respond_to_request('${id}', 100, 0)`)).toContain('invalid arrival time');
    expect(await errorOf(db, ID.vendorA2, `select public.respond_to_request('${id}', 100, 20)`)).toContain('no longer open');
    expect(await errorOf(db, ID.custA, `select public.respond_to_request('${id}', 100, 20)`)).not.toBeNull();
  });
  it('choosing an offer creates an accepted order at exactly that price, with the exact location and a chat', async () => {
    const id = await request();
    const [{ r: offerId } = { r: '' }] = await respond(ID.vendorA, id, 45000, 20);
    const [{ o } = { o: '' }] = await as<{ o: string }>(db, ID.custA, `select public.choose_request_offer('${offerId}') as o`);
    const order = (await db.query<Record<string, unknown>>(`select * from orders where id = '${o}'`)).rows[0];
    expect(order).toMatchObject({ status: 'accepted', locked_price_minor: 45000, vendor_id: ID.vendorA, customer_id: ID.custA, rounded_lat: 13.76 });
    expect((await db.query<Record<string, unknown>>(`select title, price_minor from order_items where order_id = '${o}'`)).rows[0]).toMatchObject({ title: 'Plumbing: Leaking tap', price_minor: 45000 });
    expect(await as(db, ID.vendorA, `select lat from order_private_location where order_id = '${o}'`)).toEqual([{ lat: 13.7563 }]);
    expect(await as(db, ID.vendorA, `select 1 from conversations where order_id = '${o}'`)).toHaveLength(1);
    expect(await as(db, ID.vendorA, 'select 1 from service_requests')).toHaveLength(0);
    expect((await db.query<{ status: string }>(`select status from service_requests where id = '${id}'`)).rows[0]?.status).toBe('matched');
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
  it('other offers are declined, an offer cannot be chosen twice, and only the owner can choose', async () => {
    const id = await request();
    await su(`update vendors set online = true, lat = 13.77, lng = 100.5 where id = '${ID.vendorA2}'`);
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    const [{ r: b } = { r: '' }] = await respond(ID.vendorA2, id);
    expect(await errorOf(db, ID.custA2, `select public.choose_request_offer('${a}')`)).toContain('offer not found');
    expect(await errorOf(db, ID.vendorA, `select public.choose_request_offer('${a}')`)).toContain('offer not found');
    await as(db, ID.custA, `select public.choose_request_offer('${a}')`);
    expect(await errorOf(db, ID.custA, `select public.choose_request_offer('${b}')`)).toContain('no longer open');
    const statuses = (await db.query<{ status: string }>(`select status from request_offers order by status`)).rows.map((r) => r.status);
    expect(statuses).toEqual(['chosen', 'declined']);
  });
  it('an expired or cancelled request cannot be chosen; cancelling declines the offers', async () => {
    const id = await request();
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    await su(`update service_requests set expires_at = now() - interval '1 second' where id = '${id}'`);
    expect(await errorOf(db, ID.custA, `select public.choose_request_offer('${a}')`)).toContain('no longer open');
    const id2 = await request();
    await respond(ID.vendorA, id2);
    await as(db, ID.custA, `select public.cancel_request('${id2}')`);
    expect((await db.query<{ s: string }>(`select status s from request_offers where request_id = '${id2}'`)).rows[0]?.s).toBe('declined');
    expect(await errorOf(db, ID.custA2, `select public.cancel_request('${id2}')`)).toContain('request not found');
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
  it('a provider can withdraw their offer, and it disappears for the customer', async () => {
    const id = await request();
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    const mine = await as<{ my_offer_id: string | null; my_offer_status: string | null }>(db, ID.vendorA, 'select my_offer_id, my_offer_status from public.open_requests_for_vendor()');
    expect(mine).toEqual([{ my_offer_id: a, my_offer_status: 'offered' }]);
    await as(db, ID.vendorA, `select public.withdraw_request_offer('${a}')`);
    expect(await as(db, ID.custA, `select * from public.request_offers_for('${id}')`)).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA2, `select public.withdraw_request_offer('${a}')`)).toContain('offer not found');
  });
  it('requests and offers cannot be written to directly', async () => {
    expect(await errorOf(db, ID.custA, `insert into service_requests (franchise_id, customer_id, category_id, rounded_lat, rounded_lng) values ('${ID.fA}','${ID.custA}','${CAT_PLUMB}',1,1)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into request_offers (request_id, franchise_id, vendor_id, price_minor, eta_minutes) values (gen_random_uuid(),'${ID.fA}','${ID.vendorA}',1,1)`)).not.toBeNull();
  });
});

describe('proof photos', () => {
  const photo = (who: string, path: string, kind = 'proof') => errorOf(db, who, `select public.add_order_photo('${ID.orderA}', '${kind}', '${path}', 13.7, 100.5)`);
  const start = () => advance('accepted', 'started');

  it('only the provider, only after arriving, only inside the order folder', async () => {
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).toContain('once you have arrived');
    await start();
    expect(await photo(ID.custA, `${ID.orderA}/a.jpg`)).toContain('only the provider');
    expect(await photo(ID.vendorA2, `${ID.orderA}/a.jpg`)).toContain('only the provider');
    expect(await photo(ID.vendorA, `${ID.orderB}/a.jpg`)).toContain('invalid photo path');
    expect(await photo(ID.vendorA, `../a.jpg`)).toContain('invalid photo path');
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).toBeNull();
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).not.toBeNull(); // same file twice
  });
  it('the proof count follows the proof photos only and cannot be set by hand', async () => {
    await start();
    await photo(ID.vendorA, `${ID.orderA}/b.jpg`, 'before');
    expect((await db.query<{ c: number }>(`select proof_photo_count c from orders where id = '${ID.orderA}'`)).rows[0]?.c).toBe(0);
    await photo(ID.vendorA, `${ID.orderA}/p.jpg`, 'proof');
    expect((await db.query<{ c: number }>(`select proof_photo_count c from orders where id = '${ID.orderA}'`)).rows[0]?.c).toBe(1);
    expect(await errorOf(db, ID.vendorA, `update orders set proof_photo_count = 9 where id = '${ID.orderA}'`)).toContain('counted from uploads');
    expect(await errorOf(db, ID.custA, `update orders set proof_photo_count = 9 where id = '${ID.orderA}'`)).not.toBeNull();
  });
  it('both sides see the photos, nobody else does, nobody writes directly', async () => {
    await start();
    await photo(ID.vendorA, `${ID.orderA}/p.jpg`);
    expect(await as(db, ID.custA, 'select path from order_photos')).toHaveLength(1);
    expect(await as(db, ID.vendorA, 'select path from order_photos')).toHaveLength(1);
    expect(await as(db, ID.custA2, 'select path from order_photos')).toHaveLength(0);
    expect(await as(db, ID.vendorB, 'select path from order_photos')).toHaveLength(0);
    expect(await as(db, ID.staffA, 'select path from order_photos')).toHaveLength(1);
    expect(await errorOf(db, ID.vendorA, `insert into order_photos (order_id, franchise_id, kind, path, taken_by) values ('${ID.orderA}','${ID.fA}','proof','${ID.orderA}/x.jpg','${ID.vendorA}')`)).not.toBeNull();
  });
  it('storage: the provider uploads into the order folder, the customer can only read; strangers get nothing', async () => {
    const ins = (who: string, name: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name) values ('order-photos', '${name}')`);
    expect(await ins(ID.vendorA, `${ID.orderA}/p.jpg`)).toBeNull();
    expect(await ins(ID.custA, `${ID.orderA}/c.jpg`)).not.toBeNull();
    expect(await ins(ID.vendorA, `${ID.orderB}/p.jpg`)).not.toBeNull();
    expect(await ins(ID.vendorA, `not-a-uuid/p.jpg`)).not.toBeNull();
    const read = (who: string) => as(db, who, `select 1 from storage.objects where bucket_id = 'order-photos'`);
    expect(await read(ID.custA)).toHaveLength(1);
    expect(await read(ID.vendorA)).toHaveLength(1);
    expect(await read(ID.custA2)).toHaveLength(0);
    expect(await read(ID.vendorB)).toHaveLength(0);
    expect(await read('anon')).toHaveLength(0);
  });
});

describe('chat photos', () => {
  const send = (who: string, extra: string, body = '') => errorOf(db, who, `insert into messages (conversation_id, sender_id, body, image_path) values ('${ID.conv}','${who}','${body}',${extra})`);
  it('a member can send a photo with or without text; the path must be inside the chat folder', async () => {
    expect(await send(ID.custA, `'${ID.conv}/a.jpg'`)).toBeNull();
    expect(await send(ID.vendorA, `'${ID.conv}/b.jpg'`, 'here')).toBeNull();
    expect(await send(ID.custA, `'${ID.orderA}/a.jpg'`)).toContain('invalid photo path');
    expect(await send(ID.custA, `'../a.jpg'`)).toContain('invalid photo path');
    expect(await send(ID.custA, 'null')).not.toBeNull(); // empty text without a photo is still refused
  });
  it('storage: only chat members read or write the chat folder', async () => {
    const ins = (who: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name) values ('chat-photos', '${ID.conv}/p.jpg')`);
    expect(await ins(ID.custA)).toBeNull();
    expect(await ins(ID.vendorA)).toBeNull();
    expect(await ins(ID.custA2)).not.toBeNull();
    expect(await as(db, ID.vendorA, `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(2);
    expect(await as(db, ID.custA2, `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(0);
    expect(await as(db, 'anon', `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(0);
  });
});

describe('live tracking', () => {
  it('the live location row is removed as soon as the provider arrives, cancels, or the order ends', async () => {
    await advance('accepted', 'on_the_way');
    await as(db, ID.vendorA, `update vendor_live_location set lat = 13.71 where order_id = '${ID.orderA}'`);
    expect(await as(db, ID.custA, 'select lat from vendor_live_location')).toEqual([{ lat: 13.71 }]);
    await as(db, ID.vendorA, `update orders set status = 'arrived' where id = '${ID.orderA}'`);
    expect((await db.query(`select 1 from vendor_live_location where order_id = '${ID.orderA}'`)).rows).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA, `insert into vendor_live_location (order_id, lat, lng) values ('${ID.orderA}', 1, 1)`)).not.toBeNull();
  });
  it('only the provider of that order writes the location, only the customer reads it, only while on the way', async () => {
    await advance('accepted', 'on_the_way');
    expect(await as(db, ID.custA2, 'select 1 from vendor_live_location')).toHaveLength(0);
    expect(await as(db, ID.vendorA2, `update vendor_live_location set lat = 1 returning 1`)).toHaveLength(0);
    expect(await as(db, ID.custA, `update vendor_live_location set lat = 1 returning 1`)).toHaveLength(0);
  });
});

describe('idle providers', () => {
  it('go offline after the idle time, unless their heartbeat keeps arriving', async () => {
    await su(`update vendors set online = true where id = '${ID.vendorA2}'`);
    await su(`update vendors set last_seen_at = now() - interval '2 hours' where id in ('${ID.vendorA}', '${ID.vendorA2}')`);
    await as(db, ID.vendorA, 'select public.vendor_heartbeat()');
    const n = await db.query<{ n: number }>('select app.expire_idle_vendors(30) as n');
    expect(n.rows[0]?.n).toBe(1);
    const state = (await db.query<{ id: string; online: boolean }>('select id, online from vendors where id in ($1, $2)', [ID.vendorA, ID.vendorA2])).rows;
    expect(state.find((r) => r.id === ID.vendorA)?.online).toBe(true);
    expect(state.find((r) => r.id === ID.vendorA2)?.online).toBe(false);
  });
  it('nobody can call the expiry function from an app', async () => {
    expect(await errorOf(db, ID.vendorA, 'select app.expire_idle_vendors(0)')).not.toBeNull();
  });
});
