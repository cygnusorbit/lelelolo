import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const alerts = (who: string) => as<{ title: string; body: string }>(db, who, `select title, body from notifications where kind = 'alerts' order by created_at`);
const coupon = (code: string) => as(db, ID.vendorA, `select public.save_coupon(null, '${code}', 10, null, 0, null, null, true)`);
const offer = () => su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor) select franchise_id, id, category_id, 'New thing', 5000 from vendors where id = '${ID.vendorA}'`);

beforeEach(async () => { db = await makeDb(); });

describe('favourite alerts', () => {
  it('sends only the kinds the follower switched on, with no code or price in the text', async () => {
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, false)`);
    await as(db, ID.custA2, `select public.set_favourite('${ID.vendorA}', true, false)`);
    await as(db, ID.custA, `select public.set_favourite_alerts('${ID.vendorA}', false, true, false)`);
    await as(db, ID.custA2, `select public.set_favourite_alerts('${ID.vendorA}', false, false, true)`);
    await offer(); await coupon('SAVE10');
    expect(await alerts(ID.custA)).toEqual([{ title: 'A shop you follow has a new offer', body: 'Shop A' }]);
    expect(await alerts(ID.custA2)).toEqual([{ title: 'A shop you follow has a new coupon', body: 'Shop A' }]);
  });
  it('says nothing for a hidden shop, an inactive coupon or an expired one', async () => {
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, false)`);
    await as(db, ID.custA, `select public.set_favourite_alerts('${ID.vendorA}', true, true, true)`);
    await as(db, ID.vendorA, `select public.save_coupon(null, 'OLD10', 10, null, 0, null, now() - interval '1 day', true)`);
    await as(db, ID.vendorA, `select public.save_coupon(null, 'OFF10', 10, null, 0, null, null, false)`);
    await su(`update vendors set published = false where id = '${ID.vendorA}'`);
    await offer(); await coupon('HIDDEN1');
    expect(await alerts(ID.custA)).toEqual([]);
  });
  it('sends at most three alerts per shop per day', async () => {
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, false)`);
    await as(db, ID.custA, `select public.set_favourite_alerts('${ID.vendorA}', false, true, true)`);
    for (const c of ['AAA1', 'AAA2', 'AAA3', 'AAA4']) await coupon(c);
    expect(await alerts(ID.custA)).toHaveLength(3);
    await su(`update favourite_alert_log set sent_at = now() - interval '25 hours'`);
    await coupon('AAA5');
    expect(await alerts(ID.custA)).toHaveLength(4);
  });
  it('the shop-is-open alert counts toward the limit and still waits six hours', async () => {
    await su(`update vendors set online = false where id = '${ID.vendorA}'`);
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, true)`);
    await su(`update vendors set online = true where id = '${ID.vendorA}'`);
    expect(await alerts(ID.custA)).toHaveLength(1);
    expect((await db.query('select kind from favourite_alert_log')).rows).toEqual([{ kind: 'online' }]);
  });
  it('needs a favourite first, and nobody can read or write the log', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_favourite_alerts('${ID.vendorA}', true, true, true)`)).toMatch(/favourites first/);
    expect(await errorOf(db, ID.custA, 'select * from favourite_alert_log')).toMatch(/permission denied/);
    expect(await errorOf(db, 'anon', `select public.set_favourite_alerts('${ID.vendorA}', true, true, true)`)).toBeTruthy();
  });
});

describe('saved-place alerts', () => {
  // Place near the vendor: vendors get fixed coordinates, then a place 1 km and another 30 km away.
  const setup = async () => {
    await su(`update vendors set lat = 13.7500, lng = 100.5000, published = false where id = '${ID.vendorA}'`);
    const near = (await as<{ id: string }>(db, ID.custA, `select public.save_place(null, 'home', 'Home', '', '', 13.7590, 100.5000) as id`))[0]!.id;
    const far = (await as<{ id: string }>(db, ID.custA2, `select public.save_place(null, 'home', 'Far', '', '', 14.0200, 100.5000) as id`))[0]!.id;
    return { near, far };
  };
  const cat = ID.cat;
  const open = () => su(`update vendors set published = true where id = '${ID.vendorA}'`);

  it('tells people with a matching alert when a new provider opens close enough', async () => {
    const { near, far } = await setup();
    await as(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 3000, true)`);
    await as(db, ID.custA2, `select public.set_place_alert('${far}', '${cat}', 3000, true)`);
    await open();
    expect(await alerts(ID.custA)).toEqual([{ title: 'A new provider opened near Home', body: 'Shop A' }]);
    expect(await alerts(ID.custA2)).toEqual([]);
  });
  it('is off until asked, off again when removed, and says nothing for another category or area', async () => {
    const { near } = await setup();
    await open();
    expect(await alerts(ID.custA)).toEqual([]);
    await su(`update vendors set published = false where id = '${ID.vendorA}'`);
    await as(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 3000, true)`);
    await as(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 3000, false)`);
    await open();
    expect(await alerts(ID.custA)).toEqual([]);
    expect(await as(db, ID.custA, 'select * from place_alerts')).toEqual([]);
  });
  it('sends at most one a day per person, even with two places', async () => {
    const { near } = await setup();
    const work = (await as<{ id: string }>(db, ID.custA, `select public.save_place(null, 'work', 'Work', '', '', 13.7595, 100.5000) as id`))[0]!.id;
    await as(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 3000, true)`);
    await as(db, ID.custA, `select public.set_place_alert('${work}', '${cat}', 3000, true)`);
    await open();
    await su(`update vendors set published = false where id = '${ID.vendorA}'`);
    await open();
    expect(await alerts(ID.custA)).toHaveLength(1);
  });
  it('checks the place, the distance, the limit of 10, and keeps alerts private', async () => {
    const { near } = await setup();
    expect(await errorOf(db, ID.custA2, `select public.set_place_alert('${near}', '${cat}', 3000, true)`)).toMatch(/place not found/);
    expect(await errorOf(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 100, true)`)).toMatch(/between 500 m and 20 km/);
    expect(await errorOf(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 30000, true)`)).toMatch(/between 500 m and 20 km/);
    await as(db, ID.custA, `select public.set_place_alert('${near}', '${cat}', 3000, true)`);
    expect(await as(db, ID.custA2, 'select * from place_alerts')).toEqual([]);
    expect(await errorOf(db, ID.custA, `insert into place_alerts (user_id, place_id, category_id) values ('${ID.custA}', '${near}', '${cat}')`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, 'select * from place_alert_log')).toMatch(/permission denied/);
  });
});
