import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const rows = async <T,>(sql: string): Promise<T[]> => (await db.query<T>(sql)).rows;
const q = (v: string | null) => (v === null ? 'null' : `'${v.replace(/'/g, "''")}'`);

const campaign = (who: string = ID.staffA, franchise: string = ID.fA, o: { name?: string; channel?: string; language?: string; template?: string | null; sendAt?: string } = {}) =>
  as<{ id: string }>(db, who, `select public.create_campaign('${franchise}', ${q(o.name ?? 'Hardware shops')}, '${o.channel ?? 'sms'}', '${o.language ?? 'en'}', ${q(o.template ?? null)}, ${o.sendAt ? `'${o.sendAt}'::timestamptz` : 'null'}) as id`).then((r) => r[0]?.id ?? '');
const people = (id: string, list: unknown[], who = ID.staffA, consent = 'Trade group list, March 2026') =>
  as<{ r: Record<string, number> }>(db, who, `select public.add_campaign_recipients('${id}', ${q(JSON.stringify(list))}::jsonb, ${q(consent)}) as r`).then((r) => r[0]?.r);
const tokenOf = async (contact: string) => (await rows<{ token: string }>(`select token from invite_recipients where contact = '${contact}'`))[0]?.token ?? '';
const messages = (where = 'true') => rows<{ step: string; status: string; skip_reason: string | null; body: string; contact: string }>(`select step, status, skip_reason, body, contact from campaign_messages where ${where} order by created_at, step`);
const setup = async () => {
  const id = await campaign();
  await people(id, [{ name: 'Somchai', contact: '081 234 5678' }]);
  return { id, token: await tokenOf('+66812345678') };
};

beforeEach(async () => { db = await makeDb(); });

describe('campaigns: who can create', () => {
  it('the franchise staff and the Master can; nobody else, and not for another franchise', async () => {
    expect(await campaign()).not.toBe('');
    expect(await campaign(ID.master)).not.toBe('');
    for (const who of [ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.create_campaign('${ID.fA}', 'x', 'sms', 'en', null, null)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.create_campaign('${ID.fB}', 'x', 'sms', 'en', null, null)`)).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', `select public.create_campaign('${ID.fA}', 'x', 'sms', 'en', null, null)`)).not.toBeNull();
  });
  it('checks name, channel, language and the message length', async () => {
    const call = (n: string, c: string, l: string, t = 'null') => errorOf(db, ID.staffA, `select public.create_campaign('${ID.fA}', '${n}', '${c}', '${l}', ${t}, null)`);
    expect(await call('', 'sms', 'en')).toMatch(/name/);
    expect(await call('x', 'fax', 'en')).toMatch(/channel/);
    expect(await call('x', 'poster', 'en')).toMatch(/channel/);
    expect(await call('x', 'sms', 'fr')).toMatch(/language/);
    expect(await call('x', 'sms', 'en', `'${'a'.repeat(401)}'`)).toMatch(/too long/);
  });
  it('staff see only their own franchise', async () => {
    await campaign();
    expect(await as(db, ID.staffA, 'select id from invite_campaigns')).toHaveLength(1);
    expect(await as(db, ID.master, 'select id from invite_campaigns')).toHaveLength(1);
    for (const who of [ID.vendorA, ID.custA, ID.vendorB]) expect(await as(db, who, 'select id from invite_campaigns')).toHaveLength(0);
  });
});

describe('uploading people', () => {
  it('needs a consent source and a sensible list', async () => {
    const id = await campaign();
    expect(await errorOf(db, ID.staffA, `select public.add_campaign_recipients('${id}', '[]'::jsonb, '')`)).toMatch(/agreed to be contacted/);
    expect(await errorOf(db, ID.staffA, `select public.add_campaign_recipients('${id}', '{"a":1}'::jsonb, 'trade list')`)).toMatch(/not valid/);
    expect(await errorOf(db, ID.staffA, `select public.add_campaign_recipients('${id}', ${q(JSON.stringify(Array.from({ length: 501 }, (_, i) => ({ contact: `08123${String(i).padStart(5, '0')}` }))))}::jsonb, 'trade list')`)).toMatch(/500 at most/);
  });
  it('only the campaign\'s own staff or the Master can add people', async () => {
    const id = await campaign();
    for (const who of [ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.add_campaign_recipients('${id}', '[]'::jsonb, 'trade list')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, `select public.add_campaign_recipients('${id}', '[]'::jsonb, 'trade list')`)).toBeNull();
  });
  it('turns phone numbers into one form, counts what it skips, and queues the invite with a tracking and a stop link', async () => {
    const id = await campaign(ID.staffA, ID.fA, { channel: 'sms' });
    const r = await people(id, [
      { name: 'Somchai', contact: '081-234-5678' }, { name: 'Same person again', contact: '+66 81 234 5678' }, { name: 'Bad', contact: 'abc' },
      'not an object', { name: 'Napa', contact: '0898887777' },
    ]);
    expect(r).toEqual({ added: 2, invalid: 2, opted_out: 0, duplicate: 1, over_limit: 0 });
    const m = await messages();
    expect(m.map((x) => [x.step, x.status, x.contact])).toEqual([['invite', 'queued', '+66812345678'], ['invite', 'queued', '+66898887777']]);
    const token = await tokenOf('+66812345678');
    expect(token).toMatch(/^[0-9a-f]{16}$/);
    expect(m[0]?.body).toContain(`https://lelelolo.com/invite/${token}`);
    expect(m[0]?.body).toMatch(/Hi Somchai/);
    expect(m[0]?.body).toMatch(/Stop these messages: https:\/\/lelelolo\.com\/invite\//);
  });
  it('checks emails and LINE ids for their channel', async () => {
    const e = await campaign(ID.staffA, ID.fA, { channel: 'email' });
    expect(await people(e, [{ contact: 'Shop@Example.com' }, { contact: '0812345678' }])).toMatchObject({ added: 1, invalid: 1 });
    expect(await messages(`channel = 'email'`)).toHaveLength(1);
    expect((await messages()).map((x) => x.contact)).toEqual(['shop@example.com']);
    const l = await campaign(ID.staffA, ID.fA, { channel: 'line' });
    expect(await people(l, [{ contact: '@shopline' }, { contact: 'a b' }])).toMatchObject({ added: 1, invalid: 1 });
  });
  it('writes the message in the campaign\'s language and template, else the franchise invite message, else the platform wording', async () => {
    const own = await campaign(ID.staffA, ID.fA, { template: 'Hello {name}! Join: {link}' });
    await people(own, [{ name: 'Somchai', contact: '0812345678' }]);
    const own1 = (await messages())[0]?.body ?? '';
    expect(own1).toMatch(/^Hello Somchai! Join: https:\/\/lelelolo\.com\/invite\/[0-9a-f]{16}\n/);
    await su(`insert into translations (entity, entity_id, field, language_code, text_value) values ('franchise', '${ID.fA}', 'body', 'th', 'ชวนร่วม {link}')`);
    const th = await campaign(ID.staffA, ID.fA, { language: 'th', name: 'ไทย' });
    await people(th, [{ contact: '0899999999' }]);
    expect((await messages(`contact = '+66899999999'`))[0]?.body).toMatch(/^ชวนร่วม https:\/\/lelelolo\.com\/invite\/[0-9a-f]{16}\nหยุดรับข้อความ: /);
    const plain = await campaign(ID.staffA, ID.fA, { language: 'en', name: 'plain' });
    await people(plain, [{ contact: '0877777777' }]);
    expect((await messages(`contact = '+66877777777'`))[0]?.body).toMatch(/^Hi there, you are invited to put your services on lelelolo/);
  });
  it('a template without {link} still gets the link', async () => {
    const id = await campaign(ID.staffA, ID.fA, { template: 'Join us today' });
    await people(id, [{ contact: '0812345678' }]);
    expect((await messages())[0]?.body).toMatch(/^Join us today https:\/\/lelelolo\.com\/invite\/[0-9a-f]{16}\n/);
  });
  it('a person gets at most three messages in 30 days across campaigns (the Master can change the number)', async () => {
    for (let i = 0; i < 3; i += 1) expect(await people(await campaign(ID.staffA, ID.fA, { name: `c${i}` }), [{ contact: '0812345678' }])).toMatchObject({ added: 1 });
    expect(await people(await campaign(ID.staffA, ID.fA, { name: 'c3' }), [{ contact: '0812345678' }])).toMatchObject({ added: 0, over_limit: 1 });
    expect(await messages(`skip_reason = 'message limit'`)).toHaveLength(1);
    expect(await errorOf(db, ID.master, `select public.set_campaign_settings('https://lelelolo.com', 5, 2, 3)`)).toBeNull();
    expect(await people(await campaign(ID.staffA, ID.fA, { name: 'c4' }), [{ contact: '0812345678' }])).toMatchObject({ added: 1 });
  });
  it('a stopped campaign takes no more people and drops what was waiting', async () => {
    const id = await campaign();
    await people(id, [{ contact: '0812345678' }]);
    expect(await errorOf(db, ID.vendorA, `select public.stop_campaign('${id}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.stop_campaign('${id}')`)).toBeNull();
    expect((await messages())[0]).toMatchObject({ status: 'skipped', skip_reason: 'campaign stopped' });
    expect(await errorOf(db, ID.staffA, `select public.add_campaign_recipients('${id}', '[]'::jsonb, 'trade list')`)).toMatch(/closed/);
  });
});

describe('sending by hand', () => {
  it('marks due messages as sent and stamps the invite time; a message that is not due yet stays queued', async () => {
    const now = await campaign(ID.staffA, ID.fA, { name: 'now' });
    await people(now, [{ contact: '0812345678' }]);
    const later = await campaign(ID.staffA, ID.fA, { name: 'later', sendAt: '2099-01-01T00:00:00Z' });
    await people(later, [{ contact: '0899999999' }]);
    const ids = (await rows<{ id: string }>('select id from campaign_messages')).map((r) => r.id);
    expect(await as(db, ID.staffA, `select public.mark_messages_sent(array[${ids.map((i) => `'${i}'::uuid`).join(',')}]) as n`)).toEqual([{ n: 1 }]);
    expect((await messages(`contact = '+66812345678'`))[0]?.status).toBe('sent');
    expect((await messages(`contact = '+66899999999'`))[0]?.status).toBe('queued');
    expect((await rows<{ invited_at: string | null }>(`select invited_at from invite_recipients where contact = '+66812345678'`))[0]?.invited_at).not.toBeNull();
  });
  it('other franchises\' staff and providers cannot mark them', async () => {
    const id = await campaign();
    await people(id, [{ contact: '0812345678' }]);
    const [m] = await rows<{ id: string }>('select id from campaign_messages');
    for (const who of [ID.vendorA, ID.custA]) expect(await as(db, who, `select public.mark_messages_sent(array['${m?.id}'::uuid]) as n`)).toEqual([{ n: 0 }]);
    expect((await messages())[0]?.status).toBe('queued');
  });
});

describe('opening, stopping and the do-not-contact list', () => {
  it('opening the link needs no sign-in, counts, and shows only the language and the white-label brand', async () => {
    const { token } = await setup();
    expect(await as(db, 'anon', `select public.open_invite('${token}') as r`)).toMatchObject([{ r: { valid: true, language: 'en', brand: null, opted_out: false } }]);
    await su(`update franchises set plan = 'white_label', display_name = 'Sukhumvit Home Pros' where id = '${ID.fA}'`);
    expect((await as<{ r: { brand: string } }>(db, 'anon', `select public.open_invite('${token}') as r`))[0]?.r.brand).toBe('Sukhumvit Home Pros');
    expect((await rows<{ open_count: number; opened_at: string | null }>('select open_count, opened_at from invite_recipients'))[0]).toMatchObject({ open_count: 2 });
    for (const bad of ['', 'nope', 'ffffffffffffffff', 'x'.repeat(16)]) expect(await as(db, 'anon', `select public.open_invite('${bad}') as r`)).toEqual([{ r: { valid: false } }]);
  });
  it('the stop link puts the person on the list, drops waiting messages and blocks every later campaign', async () => {
    const { token } = await setup();
    expect(await errorOf(db, 'anon', `select public.opt_out_invite('${token}')`)).toBeNull();
    expect((await messages())[0]).toMatchObject({ status: 'skipped', skip_reason: 'opted out' });
    expect(await as(db, 'anon', `select public.open_invite('${token}') as r`)).toMatchObject([{ r: { opted_out: true } }]);
    const other = await campaign(ID.staffA, ID.fA, { name: 'other' });
    expect(await people(other, [{ contact: '0812345678' }])).toMatchObject({ added: 0, opted_out: 1 });
    expect(await errorOf(db, 'anon', `select public.opt_out_invite('garbage')`)).toBeNull();
  });
  it('a message already marked as ready is skipped, not sent, if the person stopped in between', async () => {
    const { token } = await setup();
    const [m] = await rows<{ id: string }>('select id from campaign_messages');
    await su(`update invite_recipients set opted_out_at = now() where token = '${token}'`);
    expect(await as(db, ID.staffA, `select public.mark_messages_sent(array['${m?.id}'::uuid]) as n`)).toEqual([{ n: 0 }]);
    expect((await messages())[0]).toMatchObject({ status: 'skipped', skip_reason: 'opted out' });
  });
  it('staff and the Master add a person to the list; the list itself is for the Master only', async () => {
    const { } = await setup();
    expect(await errorOf(db, ID.staffA, `select public.add_do_not_contact('081 234 5678')`)).toBeNull();
    expect((await messages())[0]).toMatchObject({ status: 'skipped', skip_reason: 'opted out' });
    expect(await errorOf(db, ID.staffA, `select public.add_do_not_contact('???')`)).toMatch(/looks wrong/);
    for (const who of [ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.add_do_not_contact('0812345678')`)).toMatch(/not allowed/);
    expect(await as(db, ID.master, 'select contact from do_not_contact')).toEqual([{ contact: '+66812345678' }]);
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await as(db, who, 'select contact from do_not_contact')).toHaveLength(0);
  });
});

describe('the funnel', () => {
  const claim = (who: string, token: string) => errorOf(db, who, `select public.claim_invite('${token}')`);
  const funnel = (id: string, who: string = ID.staffA) => as<{ f: Record<string, number> }>(db, who, `select public.campaign_funnel('${id}') as f`).then((r) => r[0]?.f);

  it('a provider who opens the link in the partner app signs up the invite; only providers, once, first invite wins', async () => {
    const { token } = await setup();
    expect(await claim(ID.custA, token)).toMatch(/only providers/);
    expect(await claim(ID.vendorB, 'nothing')).toMatch(/invite not found/);
    expect(await claim(ID.vendorB, 'ffffffffffffffff')).toMatch(/invite not found/);
    expect(await claim(ID.vendorB, token)).toBeNull();
    expect(await claim(ID.vendorB, token)).toBeNull(); // the same provider again: nothing changes
    expect(await claim(ID.vendorA2, token)).toMatch(/already used/);
    expect(await claim('anon', token)).not.toBeNull();
    expect((await rows<{ user_id: string; signed_up_at: string | null }>('select user_id, signed_up_at from invite_recipients'))[0]).toMatchObject({ user_id: ID.vendorB });
  });
  it('records approval and the first finished job, and queues "you are live" and the tip', async () => {
    const { id, token } = await setup();
    await claim(ID.vendorB, token);
    expect(await errorOf(db, ID.master, `update vendors set approved = true where id = '${ID.vendorB}'`)).toBeNull();
    expect((await messages()).map((m) => [m.step, m.status])).toEqual([['invite', 'queued'], ['live', 'queued'], ['tip', 'queued']]);
    expect((await messages(`step = 'live'`))[0]?.body).toMatch(/your lelelolo shop is live/);
    await su(`update orders set status = 'accepted' where id = '${ID.orderB}'`);
    await su(`update orders set status = 'started' where id = '${ID.orderB}'`);
    await su(`update orders set proof_photo_count = 1 where id = '${ID.orderB}'`);
    await su(`update orders set status = 'done' where id = '${ID.orderB}'`);
    expect(await funnel(id)).toMatchObject({ people: 1, signed_up: 1, approved: 1, first_job: 1, active_30_days: 0 });
  });
  it('a person who stopped gets no "you are live" message', async () => {
    const { token } = await setup();
    await claim(ID.vendorB, token);
    await su(`select public.opt_out_invite('${token}')`);
    await su(`update vendors set approved = true where id = '${ID.vendorB}'`);
    expect((await messages(`step in ('live', 'tip')`)).map((m) => m.skip_reason)).toEqual(['opted out', 'opted out']);
  });
  it('counts each stage for staff and the Master only', async () => {
    const { id, token } = await setup();
    await as(db, 'anon', `select public.open_invite('${token}')`);
    const [m] = await rows<{ id: string }>('select id from campaign_messages');
    await as(db, ID.staffA, `select public.mark_messages_sent(array['${m?.id}'::uuid])`);
    expect(await funnel(id)).toEqual({ people: 1, invited: 1, opened: 1, scans: 0, signed_up: 0, approved: 0, first_job: 0, active_30_days: 0, opted_out: 0, waiting: 0 });
    expect(await funnel(id, ID.master)).toMatchObject({ invited: 1 });
    for (const who of [ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.campaign_funnel('${id}')`)).toMatch(/not allowed/);
  });
});

describe('follow-ups (the once-a-minute sweep)', () => {
  const sweep = async () => Number((await rows<{ n: number }>('select app.sweep_campaigns() as n'))[0]?.n ?? 0);
  const sentDaysAgo = async (days: number) => {
    const [m] = await rows<{ id: string }>('select id from campaign_messages');
    await as(db, ID.staffA, `select public.mark_messages_sent(array['${m?.id}'::uuid])`);
    await su(`update campaign_messages set sent_at = now() - interval '${days} days' where id = '${m?.id}'`);
  };
  it('queues one reminder when the invite was sent 2 days ago and nothing happened, and not before', async () => {
    await setup();
    expect(await sweep()).toBe(0); // not sent yet
    await sentDaysAgo(1);
    expect(await sweep()).toBe(0);
    await sentDaysAgo(3);
    expect(await sweep()).toBe(1);
    expect(await sweep()).toBe(0); // once
    expect((await messages(`step = 'reminder'`))[0]).toMatchObject({ status: 'queued' });
    expect((await messages(`step = 'reminder'`))[0]?.body).toMatch(/a reminder/);
  });
  it('no reminder after the provider signed up or opted out', async () => {
    const { token } = await setup();
    await sentDaysAgo(3);
    await as(db, ID.vendorB, `select public.claim_invite('${token}')`);
    expect(await sweep()).toBe(0);
    const second = await campaign(ID.staffA, ID.fA, { name: 'two' });
    await people(second, [{ contact: '0899999999' }]);
    const t2 = await tokenOf('+66899999999');
    await su(`select public.opt_out_invite('${t2}')`);
    expect(await sweep()).toBe(0);
  });
  it('nudges a provider who signed up 3 days ago and is still not approved, once', async () => {
    const { token } = await setup();
    await as(db, ID.vendorB, `select public.claim_invite('${token}')`);
    expect(await sweep()).toBe(0);
    await su(`update invite_recipients set signed_up_at = now() - interval '4 days'`);
    expect(await sweep()).toBe(1);
    expect(await sweep()).toBe(0);
    expect((await messages(`step = 'nudge'`))[0]?.body).toMatch(/almost ready/);
  });
  it('no nudge once approved, and a stopped campaign queues nothing more', async () => {
    const { id, token } = await setup();
    await as(db, ID.vendorB, `select public.claim_invite('${token}')`);
    await su(`update invite_recipients set signed_up_at = now() - interval '4 days'`);
    await su(`update invite_campaigns set status = 'stopped' where id = '${id}'`);
    expect(await sweep()).toBe(0);
    await su(`update invite_campaigns set status = 'active' where id = '${id}'`);
    await su(`update vendors set approved = true where id = '${ID.vendorB}'`);
    expect((await messages(`step = 'nudge'`))).toHaveLength(0);
  });
  it('marks a provider still active 30 days after approval', async () => {
    const { id, token } = await setup();
    await as(db, ID.vendorB, `select public.claim_invite('${token}')`);
    await su(`update vendors set approved = true where id = '${ID.vendorB}'`);
    await su(`update invite_recipients set approved_at = now() - interval '31 days'`);
    await sweep();
    expect((await as<{ f: Record<string, number> }>(db, ID.staffA, `select public.campaign_funnel('${id}') as f`))[0]?.f.active_30_days).toBe(0); // no finished job lately
    await su(`update orders set status = 'accepted' where id = '${ID.orderB}'`);
    await su(`update orders set status = 'started' where id = '${ID.orderB}'`);
    await su(`update orders set proof_photo_count = 1 where id = '${ID.orderB}'`);
    await su(`update orders set status = 'done' where id = '${ID.orderB}'`);
    await sweep();
    expect((await as<{ f: Record<string, number> }>(db, ID.staffA, `select public.campaign_funnel('${id}') as f`))[0]?.f.active_30_days).toBe(1);
  });
});

describe('posters', () => {
  const poster = (who = ID.staffA, label = 'Market stall') => as<{ t: string }>(db, who, `select public.create_poster('${ID.fA}', ${q(label)}) as t`).then((r) => r[0]?.t ?? '');
  it('each poster has its own tracking code; scans are counted and many providers can sign up from one', async () => {
    const t = await poster();
    expect(t).toMatch(/^[0-9a-f]{16}$/);
    expect(await poster(ID.staffA, 'Second')).not.toBe(t);
    await as(db, 'anon', `select public.open_invite('${t}')`);
    await as(db, 'anon', `select public.open_invite('${t}')`);
    expect(await errorOf(db, ID.vendorB, `select public.claim_invite('${t}')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA2, `select public.claim_invite('${t}')`)).toBeNull();
    const [c] = await rows<{ id: string }>(`select id from invite_campaigns where name = 'Market stall'`);
    expect(await as(db, ID.staffA, `select public.campaign_funnel('${c?.id}') as f`)).toMatchObject([{ f: { scans: 2, signed_up: 2, people: 0 } }]);
    expect(await messages()).toHaveLength(0);
  });
  it('a poster has no stop link (it sends nothing) and cannot take an uploaded list', async () => {
    const t = await poster();
    expect(await errorOf(db, 'anon', `select public.opt_out_invite('${t}')`)).toBeNull();
    expect(await rows('select 1 from do_not_contact')).toHaveLength(0);
    const [c] = await rows<{ id: string }>(`select id from invite_campaigns where channel = 'poster'`);
    expect(await errorOf(db, ID.staffA, `select public.add_campaign_recipients('${c?.id}', '[]'::jsonb, 'trade list')`)).toMatch(/closed/);
  });
  it('only staff create posters, for their own franchise, with a name', async () => {
    for (const who of [ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.create_poster('${ID.fA}', 'x')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.create_poster('${ID.fB}', 'x')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.create_poster('${ID.fA}', '')`)).toMatch(/name/);
  });
});

describe('settings and direct access', () => {
  it('only the Master changes the link address, the message limit and the follow-up days; the address is cleaned and checked', async () => {
    const call = (a: string) => `select public.set_campaign_settings(${a})`;
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await errorOf(db, who, call(`'https://x.com', 3, 2, 3`))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, call(`'https://invite.example.com/', 4, 1, 5`))).toBeNull();
    expect(await as(db, ID.staffA, 'select link_base, cap_per_30_days, reminder_after_days, nudge_after_days from campaign_settings')).toEqual([{ link_base: 'https://invite.example.com', cap_per_30_days: 4, reminder_after_days: 1, nudge_after_days: 5 }]);
    expect(await errorOf(db, ID.master, call(`'not a url', 3, 2, 3`))).toMatch(/not valid/);
    expect(await errorOf(db, ID.master, call(`'https://x.com', 0, 2, 3`))).toMatch(/out of range/);
    expect(await errorOf(db, ID.master, call(`'https://x.com', 3, 31, 3`))).toMatch(/out of range/);
  });
  it('messages use the new link address', async () => {
    await su(`select public.set_campaign_settings('https://join.example.com', 3, 2, 3)`).catch(() => undefined);
    await as(db, ID.master, `select public.set_campaign_settings('https://join.example.com', 3, 2, 3)`);
    await setup();
    expect((await messages())[0]?.body).toContain('https://join.example.com/invite/');
  });
  it('nobody writes the tables directly, and people from other franchises see nothing', async () => {
    const { id } = await setup();
    for (const who of [ID.staffA, ID.master, ID.vendorA, ID.custA]) {
      for (const sql of [`insert into invite_campaigns (franchise_id, name, channel) values ('${ID.fA}', 'x', 'sms')`, `update invite_recipients set opted_out_at = null`, `delete from campaign_messages`, `insert into do_not_contact (contact, source) values ('x', 'y')`, `update campaign_settings set cap_per_30_days = 20`])
        expect(await errorOf(db, who, sql)).not.toBeNull();
    }
    for (const who of [ID.vendorA, ID.custA, ID.vendorB, 'anon']) {
      for (const t of ['invite_recipients', 'campaign_messages']) {
        const err = await errorOf(db, who, `select * from ${t}`);
        if (err === null) expect(await as(db, who, `select * from ${t}`)).toHaveLength(0);
      }
    }
    expect(id).not.toBe('');
  });
  it('the internal helpers are not callable from outside', async () => {
    const { token } = await setup();
    const [r] = await rows<{ id: string }>(`select id from invite_recipients where token = '${token}'`);
    for (const call of [`select app.queue_campaign_message('${r?.id}', 'tip', now())`, `select app.campaign_body('${r?.id}', 'tip')`, `select app.sweep_campaigns()`, `select app.normalize_contact('sms', '0812345678')`])
      for (const who of [ID.staffA, ID.vendorA, 'anon']) expect(await errorOf(db, who, call)).not.toBeNull();
  });
});
