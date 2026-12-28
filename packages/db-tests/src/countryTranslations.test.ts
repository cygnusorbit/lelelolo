import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const thaiId = async () => (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'TH'`))[0]!.id;
const save = (id: string, lang: string, text: string, source = 'typed', field = 'title') => `select public.save_translation('country', '${id}', '${field}', '${lang}', '${text}', '${source}') as wrote`;
const rowsOf = (id: string) => as<{ field: string; language_code: string; text_value: string }>(db, ID.master, `select field, language_code, text_value from translations where entity = 'country' and entity_id = '${id}' order by language_code`);

describe('country name translations', () => {
  it('the existing Thai name moves across', async () => {
    expect(await rowsOf(await thaiId())).toEqual([{ field: 'title', language_code: 'th', text_value: 'ประเทศไทย' }]);
  });
  it('a new country needs no Thai name; its Thai name is a translation', async () => {
    await as(db, ID.master, `insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`);
    const id = (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'VN'`))[0]!.id;
    expect(await rowsOf(id)).toEqual([]);
    await as(db, ID.master, save(id, 'th', 'เวียดนาม'));
    expect((await rowsOf(id))[0]!.text_value).toBe('เวียดนาม');
  });
  it('only the Master writes; a name is 60 letters and has no body', async () => {
    const id = await thaiId();
    expect(await errorOf(db, ID.staffA, save(id, 'vi', 'Thái Lan'))).toContain('not allowed');
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'x'.repeat(60))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save(id, 'vi', 'x'.repeat(61)))).toContain('longer than 60');
    expect(await errorOf(db, ID.master, save(id, 'vi', 'Thái', 'typed', 'body'))).toBeTruthy();
  });
  it('a machine text never replaces a typed one, and Thai can be removed like any language', async () => {
    const id = await thaiId();
    await as(db, ID.master, save(id, 'vi', 'Thái Lan'));
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Máy', 'machine')))[0]!.wrote).toBe(false);
    expect((await as<{ d: boolean }>(db, ID.master, `select public.delete_translation('country', '${id}', 'title', 'th') as d`))[0]!.d).toBe(true);
    expect((await as<{ d: boolean }>(db, ID.master, `select public.delete_translation('country', '${id}', 'title', 'vi') as d`))[0]!.d).toBe(true);
  });
  it('the apps read a switched-on language only, and the texts go when the country goes', async () => {
    await as(db, ID.master, `insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`);
    const id = (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'VN'`))[0]!.id;
    await as(db, ID.master, save(id, 'vi', 'Việt Nam'));
    expect(await as(db, 'anon', `select * from public.my_country_names('vi')`)).toEqual([{ entity_id: id, field: 'title', text_value: 'Việt Nam' }]);
    expect(await as(db, 'anon', `select * from public.my_country_names('en')`)).toEqual([]);
    await su(`delete from countries where id = '${id}'`);
    expect(await rowsOf(id)).toEqual([]);
  });
});
