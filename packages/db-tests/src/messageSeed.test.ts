import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return db.query<Record<string, string>>(sql); };
const slots = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]!).sort().join(',');

describe('message templates are seeded', () => {
  it('every template has an English and a Thai text with the same {values}', async () => {
    const { rows } = await su(`select m.key, m.title_en, m.body_en, t.title as title_th, t.body as body_th from message_templates m left join message_template_texts t on t.key = m.key and t.language_code = 'th' order by m.key`);
    expect(rows.length).toBe(48);
    for (const r of rows) {
      expect(r.title_th, r.key).toBeTruthy();
      expect(slots(`${r.title_th} ${r.body_th}`), r.key).toBe(slots(`${r.title_en} ${r.body_en}`));
    }
  });
});

describe('queue_message', () => {
  it('sends a template: English and Thai text, the key and its values stay in the notification data', async () => {
    await su(`select app.queue_message('${ID.custA}', 'alert.place_new_provider', '{"place":"Home","shop":"Som Plumbing"}'::jsonb, '{"kind":"alerts"}'::jsonb)`);
    const n = await as<{ kind: string; title: string; body: string; title_th: string; body_th: string; data: Record<string, unknown> }>(db, ID.custA, `select n.kind, n.title, n.body, t.title as title_th, t.body as body_th, n.data from notifications n join public.my_notification_texts('th') t on t.id = n.id`);
    expect(n).toEqual([{ kind: 'alerts', title: 'A new provider opened near Home', body: 'Som Plumbing', title_th: 'มีผู้ให้บริการใหม่ใกล้ Home', body_th: 'Som Plumbing', data: { kind: 'alerts', messageKey: 'alert.place_new_provider', messageParams: { place: 'Home', shop: 'Som Plumbing' } } }]);
  });
  it('an unknown message is refused; without a Thai text the Thai phone gets English', async () => {
    await expect(su(`select app.queue_message('${ID.custA}', 'no.such')`)).rejects.toThrow('unknown message');
    await su(`delete from message_template_texts where key = 'order.accepted' and language_code = 'th'`);
    await su(`select app.queue_message('${ID.custA}', 'order.accepted')`);
    const n = await as<{ title: string; title_th: string | null }>(db, ID.custA, `select n.title, t.title as title_th from notifications n join public.my_notification_texts('th') t on t.id = n.id`);
    expect(n).toEqual([{ title: 'Order accepted', title_th: 'Order accepted' }]);
  });
  it('a billing message has its date filled in, in English and Thai', async () => {
    await as(db, ID.master, `select public.grant_pro('${ID.vendorA}', now() + interval '30 days')`);
    const n = await as<{ body: string; body_th: string }>(db, ID.vendorA, `select n.body, t.body as body_th from notifications n join public.my_notification_texts('th') t on t.id = n.id where n.title = 'You now have Pro'`);
    expect(n).toHaveLength(1);
    expect(n[0]!.body).toMatch(/until \d{4}-\d{2}-\d{2}\.$/);
    expect(n[0]!.body_th).toMatch(/จนถึง \d{4}-\d{2}-\d{2}$/);
  });
  it('an SOS alert is an in-app notice from the template, with no push', async () => {
    await as(db, ID.custA, `select public.raise_sos(null, 13.7, 100.5)`);
    const n = await as<{ title: string; body: string; title_th: string; data: { sosId: string; messageKey: string } }>(db, ID.master, `select n.title, n.body, t.title as title_th, n.data from notifications n join public.my_notification_texts('th') t on t.id = n.id where n.title = 'SOS alert'`);
    expect(n).toHaveLength(1);
    expect(n[0]).toMatchObject({ body: 'Someone pressed SOS. Open Safety on the website.', title_th: 'แจ้งเหตุฉุกเฉิน (SOS)' });
    expect(n[0]!.data.messageKey).toBe('sos.alert');
    expect(n[0]!.data.sosId).toBeTruthy();
    expect((await db.query('select count(*)::int as n from push_outbox where title = \'SOS alert\'')).rows[0]).toEqual({ n: 0 });
  });
});
