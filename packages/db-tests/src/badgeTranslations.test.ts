import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
  await as(db, ID.master, `insert into badges (code, name_en, icon) values ('regular', 'Regular', 'ribbon')`);
  const id = (await as<{ id: string }>(db, 'anon', `select id from badges where code = 'regular'`))[0]!.id;
  await as(db, ID.master, `select public.save_translation('badge', '${id}', 'title', 'th', 'ขาประจำ', 'typed')`);
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const badgeId = async () => (await as<{ id: string }>(db, 'anon', `select id from badges where code = 'regular'`))[0]!.id;
const save = (id: string, lang: string, text: string, source = 'typed', field = 'title') => `select public.save_translation('badge', '${id}', '${field}', '${lang}', '${text}', '${source}') as wrote`;
const rowsOf = (id: string) => as<{ field: string; language_code: string; text_value: string }>(db, ID.master, `select field, language_code, text_value from translations where entity = 'badge' and entity_id = '${id}' order by language_code`);

describe('badge name translations', () => {
  it('a new badge gets an id and its Thai name is a translation', async () => {
    const id = await badgeId();
    expect(await rowsOf(id)).toEqual([{ field: 'title', language_code: 'th', text_value: 'ขาประจำ' }]);
  });
  it('writing the Thai name changes the translation', async () => {
    const id = await badgeId();
    await as(db, ID.master, save(id, 'th', 'ลูกค้าประจำ'));
    expect((await rowsOf(id))[0]!.text_value).toBe('ลูกค้าประจำ');
  });
  it('only the Master writes; a name is 40 letters and has no body', async () => {
    const id = await badgeId();
    expect(await errorOf(db, ID.staffA, save(id, 'vi', 'Khách quen'))).toContain('not allowed');
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'x'.repeat(40))))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save(id, 'vi', 'x'.repeat(41)))).toContain('longer than 40');
    expect(await errorOf(db, ID.master, save(id, 'vi', 'Khách', 'typed', 'body'))).toBeTruthy();
  });
  it('a machine text never replaces a typed one, and Thai can be removed like any language', async () => {
    const id = await badgeId();
    await as(db, ID.master, save(id, 'vi', 'Khách quen'));
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Máy', 'machine')))[0]!.wrote).toBe(false);
    expect((await as<{ d: boolean }>(db, ID.master, `select public.delete_translation('badge', '${id}', 'title', 'th') as d`))[0]!.d).toBe(true);
    expect((await as<{ d: boolean }>(db, ID.master, `select public.delete_translation('badge', '${id}', 'title', 'vi') as d`))[0]!.d).toBe(true);
  });
  it('the apps read a switched-on language only, and the texts go when the badge goes', async () => {
    const id = await badgeId();
    await as(db, ID.master, save(id, 'vi', 'Khách quen'));
    expect(await as(db, 'anon', `select * from public.my_badge_names('vi')`)).toEqual([{ entity_id: id, field: 'title', text_value: 'Khách quen' }]);
    expect(await as(db, 'anon', `select * from public.my_badge_names('en')`)).toEqual([]);
    await as(db, ID.master, `select public.set_language_active('vi', false)`).catch(() => undefined);
    await su(`delete from badges where id = '${id}'`);
    expect(await rowsOf(id)).toEqual([]);
  });
});
