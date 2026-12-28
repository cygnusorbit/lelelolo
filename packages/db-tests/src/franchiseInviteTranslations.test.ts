import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const whiteLabel = () => su(`update franchises set plan = 'white_label' where id = '${ID.fA}'`);
const save = (lang: string, text: string, source = 'typed', field = 'body') => `select public.save_translation('franchise', '${ID.fA}', '${field}', '${lang}', '${text}', '${source}') as wrote`;
const rowsOf = () => as<{ language_code: string; text_value: string }>(db, ID.master, `select language_code, text_value from translations where entity = 'franchise' and entity_id = '${ID.fA}' order by language_code`);
const campaign = (who: string, lang: string) => as<{ id: string }>(db, who, `select public.create_campaign('${ID.fA}', 'c ${lang}', 'sms', '${lang}', null, null) as id`);
const bodyFor = async (lang: string, contact: string) => {
  const c = (await campaign(ID.staffA, lang))[0]!.id;
  await as(db, ID.staffA, `select public.add_campaign_recipients('${c}', '[{"contact":"${contact}"}]'::jsonb, 'they asked us to')`);
  return (await as<{ body: string }>(db, ID.master, `select body from campaign_messages where contact = '+66${contact.slice(1)}' and step = 'invite'`))[0]?.body ?? '';
};

describe('franchise invite message translations', () => {
  it('the Thai message is saved as a translation', async () => {
    expect(await rowsOf()).toEqual([]);
    await whiteLabel();
    await as(db, ID.staffA, save('th', 'ชวนใหม่ {link}'));
    expect(await rowsOf()).toEqual([{ language_code: 'th', text_value: 'ชวนใหม่ {link}' }]);
  });
  it('the Master and White-label staff write it; Standard staff and other franchises cannot; 400 letters', async () => {
    expect(await errorOf(db, ID.staffA, save('vi', 'Mời bạn {link}'))).toContain('not allowed');
    await whiteLabel();
    expect((await as<{ wrote: boolean }>(db, ID.staffA, save('vi', 'Mời bạn {link}')))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.vendorB, save('vi', 'x'))).toContain('not allowed');
    expect((await as<{ wrote: boolean }>(db, ID.master, save('vi', 'y'.repeat(400))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save('vi', 'y'.repeat(401)))).toContain('longer than 400');
    expect(await errorOf(db, ID.master, save('vi', 'z', 'typed', 'title'))).toBeTruthy();
  });
  it('a person of another franchise cannot read it', async () => {
    await whiteLabel();
    await as(db, ID.staffA, save('vi', 'Mời bạn {link}'));
    expect(await as(db, ID.staffA, `select 1 from translations where entity = 'franchise'`)).toHaveLength(1);
    expect(await as(db, ID.vendorB, `select 1 from translations where entity = 'franchise'`)).toHaveLength(0);
    expect(await as(db, 'anon', `select 1 from translations where entity = 'franchise'`)).toHaveLength(0);
  });
  it('removing the Thai translation removes the Thai message (it is optional); a machine text never replaces a typed one', async () => {
    await whiteLabel();
    await as(db, ID.staffA, save('th', 'ชวน {link}'));
    expect((await as<{ d: boolean }>(db, ID.staffA, `select public.delete_translation('franchise', '${ID.fA}', 'body', 'th') as d`))[0]!.d).toBe(true);
    expect(await rowsOf()).toEqual([]);
    await as(db, ID.staffA, save('vi', 'Mời'));
    expect((await as<{ wrote: boolean }>(db, ID.staffA, save('vi', 'Máy', 'machine')))[0]!.wrote).toBe(false);
  });
});

describe('campaigns in any switched-on language', () => {
  it('a campaign can be in a switched-on language, and not in an unknown or switched-off one', async () => {
    expect((await campaign(ID.staffA, 'vi'))[0]!.id).toBeTruthy();
    expect(await errorOf(db, ID.staffA, `select public.create_campaign('${ID.fA}', 'x', 'sms', 'fr', null, null)`)).toMatch(/language/);
  });
  it('the invite uses the franchise message in the campaign language, else the English message, else the platform English wording', async () => {
    await whiteLabel();
    await as(db, ID.staffA, save('vi', 'Mời {name}: {link}'));
    expect(await bodyFor('vi', '0811111111')).toMatch(/^Mời there: https:\/\/lelelolo\.com\/invite\/[0-9a-f]{16}\n/);
    await su(`update franchises set invite_template_en = 'English invite {link}' where id = '${ID.fA}'`);
    await su(`delete from translations where entity = 'franchise'`);
    expect(await bodyFor('vi', '0822222222')).toMatch(/^English invite https:/);
    await su(`update franchises set invite_template_en = null where id = '${ID.fA}'`);
    expect(await bodyFor('vi', '0833333333')).toMatch(/^Hi there, you are invited to put your services on lelelolo/);
  });
  it('the other messages (reminder, nudge) go out in English in a language that has no wording yet', async () => {
    const c = (await campaign(ID.staffA, 'vi'))[0]!.id;
    await as(db, ID.staffA, `select public.add_campaign_recipients('${c}', '[{"contact":"0844444444"}]'::jsonb, 'they asked us to')`);
    await su(`select app.queue_campaign_message(id, 'reminder', now()) from invite_recipients where campaign_id = '${c}'`);
    expect((await as<{ body: string }>(db, ID.master, `select body from campaign_messages where step = 'reminder' and campaign_id = '${c}'`))[0]!.body).toMatch(/^Hi there, a reminder/);
  });
});
