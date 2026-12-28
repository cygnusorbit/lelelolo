import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const save = (key: string, lang: string, text: string, source = 'typed') => `select public.save_app_text('${key}', '${lang}', '${text}', '${source}') as wrote`;
const wrote = async (sql: string) => (await as<{ wrote: boolean }>(db, ID.master, sql))[0]!.wrote;

describe('app wording', () => {
  it('only the master writes wording, and the language and the key are checked', async () => {
    expect(await errorOf(db, ID.staffA, save('a.b', 'vi', 'x'))).toContain('only the master');
    expect(await errorOf(db, ID.custA, save('a.b', 'vi', 'x'))).not.toBeNull();
    expect(await errorOf(db, 'anon', save('a.b', 'vi', 'x'))).not.toBeNull();
    expect(await errorOf(db, ID.master, save('a.b', 'en', 'x'))).toContain('English is the base');
    expect(await errorOf(db, ID.master, save('a.b', 'xx', 'x'))).toContain('unknown or switched-off');
    expect(await errorOf(db, ID.master, save('bad key!', 'vi', 'x'))).toContain('not a text key');
    expect(await errorOf(db, ID.master, save('a.b', 'vi', '   '))).toContain('1 to 500');
    expect(await errorOf(db, ID.master, save('a.b', 'vi', 'x'.repeat(501)))).toContain('1 to 500');
    expect(await errorOf(db, ID.master, save('a.b', 'vi', 'x', 'robot'))).toContain('typed or machine');
  });
  it('the tables cannot be written directly', async () => {
    expect(await errorOf(db, ID.master, `insert into app_texts (key, language_code, text_value) values ('a.b', 'vi', 'x')`)).not.toBeNull();
  });
  it('a machine text never replaces a typed one, a typed text replaces a machine one', async () => {
    expect(await wrote(save('a.b', 'vi', 'machine one', 'machine'))).toBe(true);
    expect(await wrote(save('a.b', 'vi', 'typed one'))).toBe(true);
    expect(await wrote(save('a.b', 'vi', 'machine two', 'machine'))).toBe(false);
    const rows = await as<{ text_value: string; source: string }>(db, ID.master, `select text_value, source from app_texts where key = 'a.b'`);
    expect(rows).toEqual([{ text_value: 'typed one', source: 'typed' }]);
  });
  it('anyone reads the texts of a switched-on language; English and unknown languages give nothing', async () => {
    await as(db, ID.master, save('a.b', 'vi', 'Xin chào'));
    await as(db, ID.master, save('c.d', 'vi', 'Tạm biệt'));
    const rows = await as<{ key: string; text_value: string }>(db, 'anon', `select * from public.app_texts_for('vi') order by key`);
    expect(rows).toEqual([{ key: 'a.b', text_value: 'Xin chào' }, { key: 'c.d', text_value: 'Tạm biệt' }]);
    expect(await as(db, 'anon', `select * from public.app_texts_for('en')`)).toEqual([]);
    expect(await as(db, 'anon', `select * from public.app_texts_for('ja')`)).toEqual([]);
  });
  it('only the master reads the table itself', async () => {
    await as(db, ID.master, save('a.b', 'vi', 'Xin chào'));
    expect(await as(db, ID.custA, `select * from app_texts`)).toEqual([]);
    expect(await as(db, ID.master, `select * from app_texts`)).toHaveLength(1);
  });
  it('the version changes with every change, and a switched-off language gives nothing', async () => {
    const version = async () => (await as<{ v: string }>(db, 'anon', `select public.app_texts_version('vi') as v`))[0]!.v;
    const empty = await version();
    expect(empty.startsWith('0-')).toBe(true);
    await as(db, ID.master, save('a.b', 'vi', 'one'));
    const one = await version();
    expect(one).not.toBe(empty);
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); select pg_sleep(0.01)`);
    await as(db, ID.master, save('a.b', 'vi', 'two'));
    expect(await version()).not.toBe(one);
    await as(db, ID.master, `select public.delete_app_text('a.b', 'vi')`);
    expect((await version()).startsWith('0-')).toBe(true);
    await as(db, ID.master, save('a.b', 'vi', 'three'));
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await as(db, 'anon', `select * from public.app_texts_for('vi')`)).toEqual([]);
  });
  it('only the master removes a text', async () => {
    await as(db, ID.master, save('a.b', 'vi', 'one'));
    expect(await errorOf(db, ID.staffA, `select public.delete_app_text('a.b', 'vi')`)).toContain('only the master');
    expect((await as<{ d: boolean }>(db, ID.master, `select public.delete_app_text('a.b', 'vi') as d`))[0]!.d).toBe(true);
  });
});
