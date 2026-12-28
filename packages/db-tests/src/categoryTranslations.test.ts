import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const rowsOf = () => as<{ language_code: string; text_value: string; source: string }>(db, ID.master, `select language_code, text_value, source from translations where entity = 'category' and entity_id = '${ID.cat}' order by language_code`);
const setRules = (en: string | null) =>
  as(db, ID.master, `select public.set_category_requirements('${ID.cat}', '{}', ${en === null ? 'null' : `'${en}'`}, 'standard')`);
const save = (lang: string, text: string, source = 'typed') => `select public.save_translation('category', '${ID.cat}', 'body', '${lang}', '${text}', '${source}') as wrote`;

describe('category disclaimer translations', () => {
  it('saving the rules again keeps the Thai disclaimer; it changes only through the translation tools', async () => {
    await as(db, ID.master, save('th', 'ข้อความไทย'));
    await setRules('English text');
    expect(await rowsOf()).toEqual([{ language_code: 'th', text_value: 'ข้อความไทย', source: 'typed' }]);
    await setRules(null);
    expect(await rowsOf()).toEqual([{ language_code: 'th', text_value: 'ข้อความไทย', source: 'typed' }]);
  });
  it('only the Master writes or removes a category text', async () => {
    expect(await errorOf(db, ID.staffA, save('vi', 'Xin chào'))).toContain('not allowed');
    expect(await errorOf(db, ID.custA, save('vi', 'Xin chào'))).not.toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.delete_translation('category', '${ID.cat}', 'body', 'vi')`)).toContain('not allowed');
  });
  it('a category has a name and a disclaimer, and a machine text never replaces a typed one', async () => {
    expect(await errorOf(db, ID.master, `select public.save_translation('category', '${ID.cat}', 'summary', 'vi', 'x', 'typed')`)).toContain('unknown field');
    const wrote = async (sql: string) => (await as<{ wrote: boolean }>(db, ID.master, sql))[0]!.wrote;
    expect(await wrote(save('vi', 'Tay gõ'))).toBe(true);
    expect(await wrote(save('vi', 'May dich', 'machine'))).toBe(false);
    expect(await rowsOf()).toEqual([{ language_code: 'vi', text_value: 'Tay gõ', source: 'typed' }]);
  });
  it('a text may be 500 letters, not 501', async () => {
    expect((await as<{ wrote: boolean }>(db, ID.master, save('vi', 'x'.repeat(500))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save('vi', 'x'.repeat(501)))).toContain('longer than 500');
  });
  it('Thai is saved and removed like any language', async () => {
    await as(db, ID.master, save('th', 'ไทย'));
    expect(await rowsOf()).toEqual([{ language_code: 'th', text_value: 'ไทย', source: 'typed' }]);
    expect((await as<{ r: boolean }>(db, ID.master, `select public.delete_translation('category', '${ID.cat}', 'body', 'th') as r`))[0]!.r).toBe(true);
    expect(await rowsOf()).toEqual([]);
  });
  it('anyone reads the disclaimers of a switched-on language, English and others give nothing', async () => {
    await as(db, ID.master, save('vi', 'Xin chào'));
    const read = (lang: string) => as<{ entity_id: string; field: string; text_value: string }>(db, 'anon', `select * from public.my_category_disclaimers(array['${ID.cat}']::uuid[], '${lang}')`);
    expect(await read('vi')).toEqual([{ entity_id: ID.cat, field: 'body', text_value: 'Xin chào' }]);
    expect(await read('en')).toEqual([]);
    expect(await read('ja')).toEqual([]);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await read('vi')).toEqual([]);
  });
  it('the translations go when the category goes', async () => {
    const other = '00000000-0000-0000-0000-0000000000c9';
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); insert into categories (id, group_name, name) values ('${other}', 'Other group', 'Other')`);
    await as(db, ID.master, `select public.save_translation('category', '${other}', 'body', 'vi', 'Xin chào', 'typed')`);
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); delete from categories where id = '${other}'`);
    expect((await as<{ n: number }>(db, ID.master, `select count(*)::int as n from translations where entity_id = '${other}'`))[0]!.n).toBe(0);
  });
});

describe('category name translations', () => {
  const saveName = (lang: string, text: string, source = 'typed') => `select public.save_translation('category', '${ID.cat}', 'title', '${lang}', '${text}', '${source}') as wrote`;
  const names = (lang: string) => as<{ entity_id: string; field: string; text_value: string }>(db, 'anon', `select * from public.my_category_names('${lang}')`);
  it('only the Master writes a name; the name is limited to 60 letters', async () => {
    expect(await errorOf(db, ID.staffA, saveName('vi', 'Ống nước'))).toContain('not allowed');
    expect((await as<{ wrote: boolean }>(db, ID.master, saveName('vi', 'x'.repeat(60))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, saveName('vi', 'x'.repeat(61)))).toContain('longer than 60');
  });
  it('Thai is an ordinary language for names: the disclaimer stays', async () => {
    await as(db, ID.master, save('th', 'ข้อความไทย'));
    await as(db, ID.master, saveName('th', 'ช่างประปา'));
    expect(await names('th')).toEqual([{ entity_id: ID.cat, field: 'title', text_value: 'ช่างประปา' }]);
    expect((await as<{ r: boolean }>(db, ID.master, `select public.delete_translation('category', '${ID.cat}', 'title', 'th') as r`))[0]!.r).toBe(true);
    expect(await rowsOf()).toEqual([{ language_code: 'th', text_value: 'ข้อความไทย', source: 'typed' }]);
  });
  it('anyone reads the names of a switched-on language; the disclaimer is not mixed in; English and others give nothing', async () => {
    await as(db, ID.master, saveName('vi', 'Ống nước'));
    await as(db, ID.master, save('vi', 'Lưu ý'));
    expect(await names('vi')).toEqual([{ entity_id: ID.cat, field: 'title', text_value: 'Ống nước' }]);
    expect(await names('en')).toEqual([]);
    expect(await names('ja')).toEqual([]);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await names('vi')).toEqual([]);
  });
});
