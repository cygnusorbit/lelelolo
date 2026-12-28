import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101';
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const outbox = async () => (await db.query<{ user_id: string; title: string; data: Record<string, string> }>('select user_id, title, data from push_outbox order by created_at, title')).rows;
const withTokens = (...users: string[]) => su(users.map((u, i) => `insert into device_push_tokens (user_id, token, platform, app) values ('${u}', 'ExponentPushToken[t${i}${u.slice(-2)}]', 'ios', 'customer')`).join(';'));

beforeEach(async () => {
  db = await makeDb();
  await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
});

describe('push outbox', () => {
  it('queues nothing for people who have no registered device', async () => {
    await as(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','hello')`);
    expect(await outbox()).toHaveLength(0);
  });
  it('a chat message notifies only the other member and never carries the message text', async () => {
    await withTokens(ID.custA, ID.vendorA);
    await as(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','my secret address is 12 Soi 5')`);
    const rows = await outbox();
    expect(rows).toEqual([{ user_id: ID.vendorA, title: 'New message', data: { conversationId: ID.conv, orderId: ID.orderA, messageKey: 'chat.new_message', messageParams: {} } }]);
    expect(JSON.stringify((await db.query('select * from push_outbox')).rows)).not.toContain('secret');
  });
  it('status changes notify the customer, and cancel notifies both when the caller is unknown', async () => {
    await withTokens(ID.custA, ID.vendorA);
    for (const st of ['accepted', 'on_the_way', 'arrived']) await su(`update orders set status = '${st}' where id = '${ID.orderA}'`);
    const rows = await outbox();
    expect(rows.every((r) => r.user_id === ID.custA)).toBe(true);
    expect(rows.map((r) => r.title).sort()).toEqual(['Order accepted', 'Your provider has arrived', 'Your provider is on the way']);
    await db.exec('delete from push_outbox');
    await su(`update orders set status = 'cancelled' where id = '${ID.orderA}'`);
    expect((await outbox()).map((r) => r.user_id).sort()).toEqual([ID.custA, ID.vendorA].sort());
  });
  it('a new order tells the provider, and a new offer tells the customer', async () => {
    await withTokens(ID.custA, ID.vendorA);
    await as(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${ID.offerA}","quantity":1}]'::jsonb, null, 'cash')`);
    expect((await outbox()).map((r) => [r.user_id, r.title])).toEqual([[ID.vendorA, 'New order request']]);
    await db.exec('delete from push_outbox');
    const [req] = await as<{ id: string }>(db, ID.custA, `select public.create_request('${CAT_PLUMB}', 'Leaking tap', 50000, 'cash', 13.7563, 100.5018) as id`);
    await as(db, ID.vendorA, `select public.respond_to_request('${req?.id}', 44500, 15)`);
    const rows = await outbox();
    // Phase 18: creating the request also rings the provider in range; the offer then tells the customer. Neither text has the price.
    expect(rows.map((r) => [r.user_id, r.title])).toEqual([[ID.vendorA, 'New job request nearby'], [ID.custA, 'New offer']]);
    expect(JSON.stringify(rows)).not.toContain('44500');
  });
  it('the apps cannot read or write the queue', async () => {
    await withTokens(ID.custA);
    expect(await errorOf(db, ID.custA, 'select * from push_outbox')).toContain('permission denied');
    expect(await errorOf(db, ID.custA, `insert into push_outbox (user_id, title) values ('${ID.custA}', 'spam')`)).toContain('permission denied');
    expect(await errorOf(db, 'anon', 'select * from push_outbox')).toContain('permission denied');
  });
});
