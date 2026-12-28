import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const silver = async () => (await as<{ id: string }>(db, 'anon', `select id from member_tiers where name_en = 'Silver'`))[0]!.id;
const save = (id: string, field: string, lang: string, text: string, source = 'typed') => `select public.save_translation('tier', '${id}', '${field}', '${lang}', '${text}', '${source}') as wrote`;
const rowsOf = (id: string) => as<{ field: string; language_code: string; text_value: string }>(db, ID.master, `select field, language_code, text_value from translations where entity = 'tier' and entity_id = '${id}' order by field, language_code`);

describe('member tier translations', () => {
  it('the Thai names that exist move across, and every tier has an id', async () => {
    const all = await as<{ id: string }>(db, 'anon', `select id from member_tiers`);
    expect(all).toHaveLength(4);
    expect(new Set(all.map((t) => t.id)).size).toBe(4);
    const n = await as<{ n: number }>(db, ID.master, `select count(*)::int as n from translations where entity = 'tier' and field = 'title' and language_code = 'th'`);
    expect(n[0]!.n).toBe(4);
  });
  it('writing Thai changes the translation', async () => {
    const id = await silver();
    await as(db, ID.master, save(id, 'body', 'th', 'สิทธิ'));
    await as(db, ID.master, save(id, 'title', 'th', 'ซิลเวอร์'));
    expect(await rowsOf(id)).toEqual([{ field: 'body', language_code: 'th', text_value: 'สิทธิ' }, { field: 'title', language_code: 'th', text_value: 'ซิลเวอร์' }]);
  });
  it('only the Master writes; a name is 30 letters and the benefits 600', async () => {
    const id = await silver();
    expect(await errorOf(db, ID.staffA, save(id, 'title', 'vi', 'Bạc'))).toContain('not allowed');
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'title', 'vi', 'x'.repeat(30))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save(id, 'title', 'vi', 'x'.repeat(31)))).toContain('longer than 30');
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'body', 'vi', 'y'.repeat(600))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save(id, 'body', 'vi', 'y'.repeat(601)))).toContain('longer than 600');
  });
  it('a machine text never replaces a typed one', async () => {
    const id = await silver();
    await as(db, ID.master, save(id, 'title', 'vi', 'Bạc'));
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'title', 'vi', 'Bac may', 'machine')))[0]!.wrote).toBe(false);
  });
  it('Thai is removable like any other language', async () => {
    const id = await silver();
    await as(db, ID.master, save(id, 'body', 'th', 'สิทธิประโยชน์'));
    expect((await as<{ r: boolean }>(db, ID.master, `select public.delete_translation('tier', '${id}', 'title', 'th') as r`))[0]!.r).toBe(true);
    expect((await as<{ r: boolean }>(db, ID.master, `select public.delete_translation('tier', '${id}', 'body', 'th') as r`))[0]!.r).toBe(true);
    expect(await rowsOf(id)).toEqual([]);
  });
  it('anyone reads the tier texts of a switched-on language; English and others give nothing', async () => {
    const id = await silver();
    await as(db, ID.master, save(id, 'title', 'vi', 'Bạc'));
    const read = (lang: string) => as<{ entity_id: string; field: string; text_value: string }>(db, 'anon', `select * from public.my_tier_texts('${lang}')`);
    expect(await read('vi')).toEqual([{ entity_id: id, field: 'title', text_value: 'Bạc' }]);
    expect(await read('en')).toEqual([]);
    expect(await read('ja')).toEqual([]);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await read('vi')).toEqual([]);
  });
});
