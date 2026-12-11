import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const STAFF_B = '00000000-0000-0000-0000-0000000000b2';
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const count = async (who: string, table: string, where = 'true'): Promise<number> => Number((await as<{ n: string }>(db, who, `select count(*) as n from ${table} where ${where}`))[0]?.n ?? 0);
const give = (user: string) => su(`insert into device_push_tokens (user_id, token, platform, app) values ('${user}', 'ExponentPushToken[${user}]', 'ios', 'customer')`);
const accept = () => su(`update orders set status = 'accepted' where id = '${ID.orderA}'`);

beforeEach(async () => {
  db = await makeDb();
  await su(`insert into profiles (id, role, franchise_id, display_name, phone) values ('${STAFF_B}','franchise','${ID.fB}','Staff B','+668')`);
});

describe('notification centre and settings', () => {
  it('keeps every notification for the person, even with no phone token, and sends a push only when there is a token', async () => {
    await accept();
    expect(await count(ID.custA, 'notifications')).toBe(1);
    expect(await count(ID.custA, 'notifications', `kind = 'orders'`)).toBe(1);
    expect((await db.query(`select 1 from push_outbox where user_id = '${ID.custA}'`)).rows).toHaveLength(0);
    await give(ID.custA);
    await su(`update orders set status = 'on_the_way' where id = '${ID.orderA}'`);
    expect(await count(ID.custA, 'notifications')).toBe(2);
    expect((await db.query(`select 1 from push_outbox where user_id = '${ID.custA}'`)).rows).toHaveLength(1);
  });
  it('nobody reads another person\'s notifications', async () => {
    await accept();
    expect(await count(ID.custA2, 'notifications')).toBe(0);
    expect(await count(ID.vendorA, 'notifications', `user_id = '${ID.custA}'`)).toBe(0);
  });
  it('a switched-off type is still listed but sends no push', async () => {
    await give(ID.custA);
    await as(db, ID.custA, `select public.set_notification_prefs(false, true, true, true)`);
    await accept();
    expect(await count(ID.custA, 'notifications')).toBe(1);
    expect((await db.query(`select 1 from push_outbox where user_id = '${ID.custA}'`)).rows).toHaveLength(0);
    await as(db, ID.custA, `select public.set_notification_prefs(true, true, true, true)`);
    await su(`update orders set status = 'on_the_way' where id = '${ID.orderA}'`);
    expect((await db.query(`select 1 from push_outbox where user_id = '${ID.custA}'`)).rows).toHaveLength(1);
  });
  it('chat notifications follow the chat switch', async () => {
    await give(ID.vendorA);
    await as(db, ID.vendorA, `select public.set_notification_prefs(true, false, true, true)`);
    const before = await count(ID.vendorA, 'notifications', `kind = 'chat'`);
    await as(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','hi')`);
    expect(await count(ID.vendorA, 'notifications', `kind = 'chat'`)).toBe(before + 1);
    expect((await db.query(`select 1 from push_outbox where user_id = '${ID.vendorA}'`)).rows).toHaveLength(0);
  });
  it('marks notifications read: all or some, only mine', async () => {
    await accept();
    await su(`update orders set status = 'on_the_way' where id = '${ID.orderA}'`);
    const ids = (await as<{ id: string }>(db, ID.custA, `select id from notifications order by created_at`)).map((r) => r.id);
    const first = ids[0];
    if (!first) throw new Error('no notifications');
    expect((await as<{ n: number }>(db, ID.custA, `select public.mark_notifications_read(array['${first}']::uuid[]) as n`))[0]?.n).toBe(1);
    expect((await as<{ n: number }>(db, ID.custA2, `select public.mark_notifications_read() as n`))[0]?.n).toBe(0);
    expect((await as<{ n: number }>(db, ID.custA, `select public.mark_notifications_read() as n`))[0]?.n).toBe(1);
    expect(await count(ID.custA, 'notifications', 'read_at is null')).toBe(0);
  });
  it('direct writes to the new tables are refused', async () => {
    expect(await errorOf(db, ID.custA, `insert into notification_prefs (user_id, chat) values ('${ID.custA}', false)`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `update notifications set read_at = now()`)).toMatch(/permission denied/);
    expect(await errorOf(db, 'anon', `select public.set_notification_prefs(true,true,true,true)`)).toMatch(/permission denied/);
  });
});

describe('blocking', () => {
  const say = (who: string) => `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${who}','hello again')`;
  it('a blocked person cannot message the blocker and the blocker cannot message them; unblock restores chat', async () => {
    await as(db, ID.vendorA, `select public.block_user('${ID.custA}')`);
    expect(await errorOf(db, ID.custA, say(ID.custA))).toMatch(/cannot message this person/);
    expect(await errorOf(db, ID.vendorA, say(ID.vendorA))).toMatch(/cannot message this person/);
    await as(db, ID.vendorA, `select public.unblock_user('${ID.custA}')`);
    expect(await errorOf(db, ID.custA, say(ID.custA))).toBeNull();
  });
  it('rules: not yourself, a real person, only my own list is visible', async () => {
    expect(await errorOf(db, ID.custA, `select public.block_user('${ID.custA}')`)).toMatch(/cannot block yourself/);
    expect(await errorOf(db, ID.custA, `select public.block_user('00000000-0000-0000-0000-000000000999')`)).toMatch(/user not found/);
    await as(db, ID.custA, `select public.block_user('${ID.vendorA}')`);
    await as(db, ID.custA, `select public.block_user('${ID.vendorA}')`);
    expect(await count(ID.custA, 'user_blocks')).toBe(1);
    expect(await count(ID.vendorA, 'user_blocks')).toBe(0);
    expect(await errorOf(db, 'anon', `select public.block_user('${ID.vendorA}')`)).toMatch(/permission denied/);
  });
});

describe('reports about people, offers and messages', () => {
  const report = (who: string, type: string, target: string, reason = 'spam', note = 'null') => as(db, who, `select public.report_content('${type}', '${target}', '${reason}', ${note})`);
  it('files a report once per person and target, and checks the input', async () => {
    await report(ID.custA, 'offer', ID.offerA);
    await report(ID.custA, 'offer', ID.offerA);
    expect(await count(ID.custA, 'content_reports')).toBe(1);
    expect(await errorOf(db, ID.custA, `select public.report_content('car', '${ID.offerA}', 'spam', null)`)).toMatch(/unknown target/);
    expect(await errorOf(db, ID.custA, `select public.report_content('offer', '${ID.offerA}', 'rude', null)`)).toMatch(/unknown reason/);
    expect(await errorOf(db, ID.custA, `select public.report_content('offer', '00000000-0000-0000-0000-000000000999', 'spam', null)`)).toMatch(/target not found/);
    expect(await errorOf(db, ID.custA, `select public.report_content('user', '${ID.custA}', 'spam', null)`)).toMatch(/cannot report yourself/);
    expect(await errorOf(db, ID.custA, `select public.report_content('offer', '${ID.offerA2}', 'spam', '${'x'.repeat(501)}')`)).toMatch(/note is too long/);
  });
  it('can report a person and a chat message', async () => {
    const msg = (await db.query<{ id: string }>(`select id from messages limit 1`)).rows[0]?.id;
    if (!msg) throw new Error('no message');
    await report(ID.vendorA, 'user', ID.custA, 'unsafe');
    await report(ID.custA, 'message', msg, 'other', `'rude'`);
    expect(await count(ID.master, 'content_reports')).toBe(2);
  });
  it('staff see their own franchise only; the reporter sees their own; a stranger sees none', async () => {
    await report(ID.custA, 'offer', ID.offerA);
    await report(ID.custB, 'user', ID.vendorB);
    expect(await count(ID.staffA, 'content_reports')).toBe(1);
    expect(await count(STAFF_B, 'content_reports')).toBe(1);
    expect(await count(ID.custA2, 'content_reports')).toBe(0);
    expect(await count(ID.master, 'content_reports')).toBe(2);
  });
  it('only staff of that franchise or the master can resolve', async () => {
    await report(ID.custA, 'offer', ID.offerA);
    const id = (await db.query<{ id: string }>(`select id from content_reports`)).rows[0]?.id ?? '';
    expect(await errorOf(db, STAFF_B, `select public.resolve_content_report('${id}', 'actioned')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.resolve_content_report('${id}', 'dismissed')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.resolve_content_report('${id}', 'bogus')`)).toMatch(/unknown action/);
    await as(db, ID.staffA, `select public.resolve_content_report('${id}', 'actioned')`);
    expect((await db.query<{ status: string }>(`select status from content_reports`)).rows[0]?.status).toBe('actioned');
  });
});

describe('feedback and support', () => {
  it('stores a message with the sender franchise and checks it', async () => {
    await as(db, ID.custA, `select public.send_feedback('support', '  My order is late  ', 'orders', 'customer')`);
    const row = (await db.query<{ message: string; franchise_id: string; status: string }>(`select message, franchise_id, status from feedback_messages`)).rows[0];
    expect(row).toMatchObject({ message: 'My order is late', franchise_id: ID.fA, status: 'open' });
    expect(await errorOf(db, ID.custA, `select public.send_feedback('support', '   ')`)).toMatch(/message is empty/);
    expect(await errorOf(db, ID.custA, `select public.send_feedback('rant', 'x')`)).toMatch(/unknown kind/);
    expect(await errorOf(db, ID.custA, `select public.send_feedback('feedback', '${'x'.repeat(2001)}')`)).toMatch(/too long/);
    expect(await errorOf(db, 'anon', `select public.send_feedback('feedback', 'hi')`)).toMatch(/permission denied/);
  });
  it('limits how fast one person can send', async () => {
    for (let i = 0; i < 10; i++) await as(db, ID.custA, `select public.send_feedback('feedback', 'm${i}')`);
    expect(await errorOf(db, ID.custA, `select public.send_feedback('feedback', 'one more')`)).toMatch(/too many messages/);
  });
  it('the franchise staff and the master read and close; others cannot', async () => {
    await as(db, ID.custA, `select public.send_feedback('support', 'help')`);
    const id = (await db.query<{ id: string }>(`select id from feedback_messages`)).rows[0]?.id ?? '';
    expect(await count(ID.staffA, 'feedback_messages')).toBe(1);
    expect(await count(STAFF_B, 'feedback_messages')).toBe(0);
    expect(await count(ID.custA2, 'feedback_messages')).toBe(0);
    expect(await errorOf(db, STAFF_B, `select public.close_feedback('${id}')`)).toMatch(/not allowed/);
    await as(db, ID.staffA, `select public.close_feedback('${id}')`);
    expect((await db.query<{ status: string }>(`select status from feedback_messages`)).rows[0]?.status).toBe('closed');
  });
});

describe('consent, data export and account deletion', () => {
  it('records consent and keeps the first terms date', async () => {
    await as(db, ID.custA, `select public.set_consents(true, true)`);
    const first = (await db.query<{ t: string }>(`select terms_accepted_at::text as t from user_consents`)).rows[0]?.t;
    await as(db, ID.custA, `select public.set_consents(false, true)`);
    const row = (await db.query<{ analytics: boolean; t: string }>(`select analytics, terms_accepted_at::text as t from user_consents`)).rows[0];
    expect(row).toEqual({ analytics: false, t: first });
  });
  it('export holds only my own data', async () => {
    const mine = (await as<{ d: { profile: { display_name: string }; orders: unknown[]; messages_sent: { body: string }[]; coins: number | string } }>(db, ID.custA, `select public.export_my_data() as d`))[0]?.d;
    expect(mine?.profile.display_name).toBe('Cust A');
    expect(mine?.orders).toHaveLength(1);
    expect(mine?.messages_sent.map((m) => m.body)).toEqual(['hello']);
    expect(Number(mine?.coins)).toBe(100);
    const other = (await as<{ d: { orders: unknown[]; messages_sent: unknown[] } }>(db, ID.custA2, `select public.export_my_data() as d`))[0]?.d;
    expect(other?.orders).toHaveLength(0);
    expect(other?.messages_sent).toHaveLength(0);
    expect(await errorOf(db, 'anon', `select public.export_my_data()`)).toMatch(/permission denied/);
  });
  it('a deletion request takes a shop off the map at once and can be cancelled', async () => {
    await as(db, ID.vendorA, `select public.request_account_deletion()`);
    expect((await db.query<{ online: boolean; published: boolean }>(`select online, published from vendors where id = '${ID.vendorA}'`)).rows[0]).toEqual({ online: false, published: false });
    expect(await count(ID.vendorA, 'deletion_requests', `status = 'requested'`)).toBe(1);
    expect(await count(ID.custA, 'deletion_requests')).toBe(0);
    await as(db, ID.vendorA, `select public.cancel_account_deletion()`);
    expect(await count(ID.vendorA, 'deletion_requests', `status = 'cancelled'`)).toBe(1);
    await as(db, ID.custA, `select public.request_account_deletion()`);
    expect(await count(ID.master, 'deletion_requests')).toBe(2);
  });
});
