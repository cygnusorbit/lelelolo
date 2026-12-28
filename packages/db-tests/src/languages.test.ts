import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { ID, as, errorOf, makeDb } from './harness';
import type { PGlite } from '@electric-sql/pglite';

let db: PGlite;
beforeAll(async () => { db = await makeDb(); });
afterAll(async () => { await db.close(); });

const thailand = async (): Promise<string> => (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'TH'`))[0]!.id;
const offered = async (country: string): Promise<string[]> =>
  (await as<{ language_code: string }>(db, 'anon', `select language_code from country_languages where country_id = '${country}' order by position`)).map((r) => r.language_code);
const setLang = (code: string, name = 'Vietnamese', native = 'Tiếng Việt', rtl = false, active = true, position = 30) =>
  `select public.set_language('${code}', '${name}', '${native}', ${rtl}, ${active}, ${position})`;

describe('languages', () => {
  it('starts with English and Thai, readable by anyone', async () => {
    const rows = await as<{ code: string; active: boolean }>(db, 'anon', 'select code, active from languages order by position');
    expect(rows).toEqual([{ code: 'en', active: true }, { code: 'th', active: true }]);
  });
  it('Thailand starts offering Thai then English', async () => {
    expect(await offered(await thailand())).toEqual(['th', 'en']);
  });
  it('only the master adds or changes languages, and the code and names are checked', async () => {
    expect(await errorOf(db, ID.staffA, setLang('vi'))).toContain('only the master');
    expect(await errorOf(db, ID.custA, setLang('vi'))).not.toBeNull();
    expect(await errorOf(db, 'anon', setLang('vi'))).not.toBeNull();
    expect(await errorOf(db, ID.master, setLang('VI!'))).toContain('language code');
    expect(await errorOf(db, ID.master, setLang('vi', ''))).toContain('1 to 60');
    expect(await errorOf(db, ID.master, setLang('vi', 'Vietnamese', 'Tiếng Việt', false, true, 20000))).toContain('between 0 and 9999');
    expect(await errorOf(db, ID.master, setLang('vi'))).toBeNull();
    expect(await errorOf(db, ID.master, setLang('ar', 'Arabic', 'العربية', true))).toBeNull();
    expect(await as(db, 'anon', `select code from languages where code = 'ar' and right_to_left`)).toHaveLength(1);
  });
  it('the tables cannot be written directly', async () => {
    expect(await errorOf(db, ID.master, `insert into languages (code, name_en, native_name) values ('de', 'German', 'Deutsch')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into country_languages (country_id, language_code, position) select id, 'vi', 5 from countries`)).not.toBeNull();
  });
  it('a Country default language must be a language in the list', async () => {
    expect(await errorOf(db, ID.master, `update countries set default_language = 'xx' where code = 'TH'`)).toContain('violates foreign key');
  });
  it('a Country chooses its languages: master only, active only, default included, no repeats', async () => {
    const th = await thailand();
    expect(await errorOf(db, ID.staffA, `select public.set_country_languages('${th}', array['th'])`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array[]::text[])`)).toContain('at least one');
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['th','th'])`)).toContain('twice');
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['th','zz'])`)).toContain('exist and be switched on');
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['en','vi'])`)).toContain('default language');
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['vi','th','en'])`)).toBeNull();
    expect(await offered(th)).toEqual(['vi', 'th', 'en']);
    expect(await errorOf(db, ID.master, `select public.set_country_languages('00000000-0000-0000-0000-000000000000', array['th'])`)).toContain('country not found');
  });
  it('a language a Country still offers cannot be switched off', async () => {
    const th = await thailand();
    expect(await errorOf(db, ID.master, setLang('vi', 'Vietnamese', 'Tiếng Việt', false, false))).toContain('still offers');
    await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['th','en'])`);
    expect(await errorOf(db, ID.master, setLang('vi', 'Vietnamese', 'Tiếng Việt', false, false))).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_country_languages('${th}', array['th','vi'])`)).toContain('exist and be switched on');
  });
  it('a new Country offers its default language and English, and a changed default is added', async () => {
    expect(await errorOf(db, ID.master, `insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'VND', 'th', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`)).toBeNull();
    const vn = (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'VN'`))[0]!.id;
    expect(await offered(vn)).toEqual(['th', 'en']);
    expect(await errorOf(db, ID.master, setLang('vi'))).toBeNull();
    expect(await errorOf(db, ID.master, `update countries set default_language = 'vi' where code = 'VN'`)).toBeNull();
    expect(await offered(vn)).toEqual(['th', 'en', 'vi']);
  });
});
