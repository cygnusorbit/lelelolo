import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101'; // instant request
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const rows = async <T,>(sql: string): Promise<T[]> => (await db.query<T>(sql)).rows;
const sweep = async (): Promise<number> => Number((await rows<{ n: number }>('select app.sweep_dispatch() as n'))[0]?.n ?? 0);
const request = (lat = 13.7563, lng = 100.5018) =>
  as<{ id: string }>(db, ID.custA, `select public.create_request('${CAT_PLUMB}', 'Leaking tap', 50000, 'cash', ${lat}, ${lng}) as id`).then((r) => r[0]?.id ?? '');
const rung = async (vendor: string, request?: string) =>
  rows<{ title: string; data: Record<string, unknown> }>(`select title, data from notifications where user_id = '${vendor}' and data->>'kind' = 'request_now'${request ? ` and data->>'requestId' = '${request}'` : ''}`);
const titles = async (user: string) => (await rows<{ title: string }>(`select title from notifications where user_id = '${user}' order by created_at, id`)).map((r) => r.title);
/** Makes the order a booked, accepted job starting `minutes` from now (negative = already started). */
const book = async (minutes: number, status = 'accepted') => {
  const times = `booked_start = now() + interval '${minutes} minutes', booked_end = now() + interval '${minutes + 60} minutes'`;
  await su(`update orders set ${times}, status = '${status === 'requested' ? 'requested' : 'accepted'}' where id = '${ID.orderA}'`);
  if (status !== 'requested' && status !== 'accepted') await su(`update orders set status = '${status}' where id = '${ID.orderA}'`); // the allowed steps: accepted, then on the way or cancelled
};
const asMaster = (sql: string) => as(db, ID.master, sql);
const alerts = async () => rows<{ kind: string }>(`select kind from slot_alerts where order_id = '${ID.orderA}' order by kind`);

const fresh = async () => {
  db = await makeDb();
  await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
};
beforeEach(fresh);

describe('dispatch settings', () => {
  it('start at 3, 5 and 10 km, widening after 2 and 4 minutes, reminders 30 minutes before and 10 minutes after', async () => {
    const [s] = await as(db, ID.vendorA, 'select * from dispatch_settings');
    expect(s).toMatchObject({ radius_1_m: 3000, radius_2_m: 5000, radius_3_m: 10000, widen_1_seconds: 120, widen_2_seconds: 240, leave_lead_minutes: 30, late_grace_minutes: 10 });
  });
  it('only the Master changes them, and the values are checked', async () => {
    const call = (a: string) => `select public.set_dispatch_settings(${a})`;
    expect(await errorOf(db, ID.master, call('2000, 6000, 12000, 90, 200, 45, 15'))).toBeNull();
    expect(await as(db, ID.custA, 'select radius_1_m, leave_lead_minutes from dispatch_settings')).toEqual([{ radius_1_m: 2000, leave_lead_minutes: 45 }]);
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await errorOf(db, who, call('3000, 5000, 10000, 120, 240, 30, 10'))).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', call('3000, 5000, 10000, 120, 240, 30, 10'))).not.toBeNull();
    expect(await errorOf(db, ID.master, call('100, 5000, 10000, 120, 240, 30, 10'))).toMatch(/between 500 m and 50 km/);
    expect(await errorOf(db, ID.master, call('5000, 5000, 10000, 120, 240, 30, 10'))).toMatch(/larger than the one before/);
    expect(await errorOf(db, ID.master, call('3000, 5000, 10000, 240, 240, 30, 10'))).toMatch(/second widening/);
    expect(await errorOf(db, ID.master, call('3000, 5000, 10000, 120, 900, 30, 10'))).toMatch(/out of range/);
    expect(await errorOf(db, ID.master, call('3000, 5000, 10000, 120, 240, 2, 10'))).toMatch(/out of range/);
    expect(await errorOf(db, ID.master, call('3000, 5000, 10000, 120, 240, 30, 0'))).toMatch(/out of range/);
    expect(await errorOf(db, ID.master, call('null, 5000, 10000, 120, 240, 30, 10'))).toMatch(/between 500 m and 50 km/);
  });
  it('nobody can write the table directly', async () => {
    for (const who of [ID.master, ID.vendorA, ID.custA]) expect(await errorOf(db, who, `update dispatch_settings set radius_1_m = 9000`)).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select * from dispatch_settings')).not.toBeNull();
  });
  it('the search distance follows the settings', async () => {
    const id = await request(); // provider A is about 1.1 km from the rounded point
    expect(await as(db, ID.vendorA, 'select id from public.open_requests_for_vendor()')).toHaveLength(1);
    await asMaster(`select public.set_dispatch_settings(500, 5000, 10000, 120, 240, 30, 10)`);
    expect(await as(db, ID.vendorA, 'select id from public.open_requests_for_vendor()')).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '3 minutes' where id = '${id}'`); // second step: 5 km
    expect(await as(db, ID.vendorA, 'select id from public.open_requests_for_vendor()')).toHaveLength(1);
  });
});

describe('Request now rings nearby providers', () => {
  it('rings the online providers in range once, with no price, note or place in the text', async () => {
    const id = await request();
    const ringsA = await rung(ID.vendorA, id);
    expect(ringsA).toHaveLength(1);
    expect(ringsA[0]?.title).toBe('New job request nearby');
    expect(JSON.stringify(ringsA[0])).not.toMatch(/Leaking|50000|13\.7/);
    expect(ringsA[0]?.data).toMatchObject({ requestId: id, kind: 'request_now' });
    expect(Number(ringsA[0]?.data['expiresAtMs'])).toBeGreaterThan(Date.now());
    expect(await rung(ID.vendorA2)).toHaveLength(0); // offline
    expect(await rung(ID.vendorB)).toHaveLength(0); // other franchise and not approved
    expect(await rung(ID.custA)).toHaveLength(0);
  });
  it('is queued for the phone only when the provider has a registered phone', async () => {
    await su(`insert into device_push_tokens (user_id, token, platform, app) values ('${ID.vendorA}', 'ExponentPushToken[ring]', 'ios', 'vendor')`);
    const id = await request();
    const queued = await rows<{ title: string; title_th: string; data: Record<string, unknown> }>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, data from push_outbox where user_id = '${ID.vendorA}'`);
    expect(queued).toHaveLength(1);
    expect(queued[0]).toMatchObject({ title: 'New job request nearby', data: { requestId: id, kind: 'request_now' } });
    expect(queued[0]?.title_th).toBeTruthy();
    expect(await rows(`select 1 from push_outbox where user_id = '${ID.vendorA2}'`)).toHaveLength(0);
  });
  it('rings the providers who are newly in range when the search widens, and nobody twice', async () => {
    await su(`update vendors set online = true, lat = 13.69 where id = '${ID.vendorA2}'`); // about 11 km south of the rounded point: never in range
    await su(`update vendors set lat = 13.71 where id = '${ID.vendorA}'`);
    const id = await request(13.785, 100.5); // rounds to 13.79: provider A is about 8.9 km away, inside only the last step
    expect(await rung(ID.vendorA)).toHaveLength(0);
    expect(await sweep()).toBe(0);
    await su(`update service_requests set created_at = now() - interval '5 minutes' where id = '${id}'`);
    expect(await sweep()).toBe(1);
    expect(await rung(ID.vendorA, id)).toHaveLength(1);
    expect(await sweep()).toBe(0); // the same provider is not rung again
    expect(await rung(ID.vendorA)).toHaveLength(1);
    expect(await rung(ID.vendorA2)).toHaveLength(0); // never inside the last step
  });
  it('the middle step rings providers between the first and second distance', async () => {
    await su(`update vendors set lat = 13.75 where id = '${ID.vendorA}'`);
    const id = await request(13.785, 100.5); // rounds to 13.79: about 4.4 km
    expect(await rung(ID.vendorA)).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '3 minutes' where id = '${id}'`);
    await sweep();
    expect(await rung(ID.vendorA, id)).toHaveLength(1);
  });
  it('does not ring for requests that are cancelled, chosen or out of time', async () => {
    await su(`update vendors set lat = 13.71 where id = '${ID.vendorA}'`);
    const gone = await request(13.785, 100.5);
    await as(db, ID.custA, `select public.cancel_request('${gone}')`);
    const late = await request(13.785, 100.5);
    await su(`update service_requests set created_at = now() - interval '11 minutes', expires_at = now() - interval '1 minute' where id = '${late}'`);
    expect(await sweep()).toBe(0);
    expect(await rung(ID.vendorA)).toHaveLength(0);
  });
  it('the ring list is private', async () => {
    await request();
    for (const who of [ID.vendorA, ID.custA, ID.master]) expect(await errorOf(db, who, 'select * from request_rings')).not.toBeNull();
    for (const who of [ID.vendorA, ID.master]) expect(await errorOf(db, who, 'select app.sweep_dispatch()')).not.toBeNull();
  });
});

describe('booked-slot reminders', () => {
  it('tells the provider to leave soon once, only for an accepted booking inside the lead time', async () => {
    await book(40);
    expect(await sweep()).toBe(0);
    await book(20);
    expect(await sweep()).toBe(1);
    expect(await titles(ID.vendorA)).toContain('Time to leave soon');
    expect(await titles(ID.custA)).not.toContain('Time to leave soon');
    expect(await alerts()).toEqual([{ kind: 'leave_now' }]);
    expect(await sweep()).toBe(0);
    expect((await titles(ID.vendorA)).filter((t) => t === 'Time to leave soon')).toHaveLength(1);
  });
  it('the lead time follows the settings', async () => {
    await asMaster(`select public.set_dispatch_settings(3000, 5000, 10000, 120, 240, 5, 10)`);
    await book(20);
    expect(await sweep()).toBe(0);
    await book(4);
    expect(await sweep()).toBe(1);
  });
  it('does not remind for orders that are waiting, on the way, cancelled or have no time', async () => {
    for (const status of ['requested', 'on_the_way', 'cancelled']) {
      await fresh(); // an order cannot move backwards, so each case starts from a new database
      await book(20, status);
      await sweep();
      expect(await alerts()).toEqual([]);
    }
    await fresh();
    await su(`update orders set status = 'accepted' where id = '${ID.orderA}'`); // accepted, but no time
    await sweep();
    expect(await alerts()).toEqual([]);
    expect(await titles(ID.vendorA)).not.toContain('Time to leave soon');
  });
  it('warns the customer and the provider once when the provider has not set off after the start and grace', async () => {
    await book(-5);
    await sweep();
    expect((await alerts()).map((a) => a.kind)).not.toContain('running_late'); // still inside the 10 minute grace
    await book(-15);
    expect(await sweep()).toBe(2);
    expect(await titles(ID.custA)).toContain('Your provider may be late');
    expect(await titles(ID.vendorA)).toContain('You are running late');
    expect(await alerts()).toEqual([{ kind: 'running_late' }]);
    expect(await sweep()).toBe(0);
    expect((await titles(ID.custA)).filter((t) => t === 'Your provider may be late')).toHaveLength(1);
  });
  it('no late warning once the provider is on the way, and none for an old booking', async () => {
    await book(-15, 'on_the_way');
    await sweep();
    expect(await alerts()).toEqual([]);
    await fresh();
    await book(-7 * 60);
    await sweep();
    expect(await alerts()).toEqual([]);
  });
  it('a new booked time starts the reminders again', async () => {
    await book(-15);
    await sweep();
    expect(await alerts()).toEqual([{ kind: 'running_late' }]);
    await su(`update orders set booked_start = now() + interval '20 minutes', booked_end = now() + interval '80 minutes' where id = '${ID.orderA}'`);
    expect(await alerts()).toEqual([]);
    await sweep();
    expect(await alerts()).toEqual([{ kind: 'leave_now' }]);
  });
  it('only the Master and the franchise staff can read the alert log', async () => {
    await book(-15);
    await sweep();
    expect(await as(db, ID.staffA, 'select kind from slot_alerts')).toHaveLength(1);
    expect(await as(db, ID.master, 'select kind from slot_alerts')).toHaveLength(1);
    for (const who of [ID.vendorA, ID.custA]) expect(await as(db, who, 'select kind from slot_alerts')).toHaveLength(0);
    expect(await errorOf(db, ID.master, `insert into slot_alerts (order_id, kind, franchise_id) values ('${ID.orderA}', 'leave_now', '${ID.fA}')`)).not.toBeNull();
  });
});
