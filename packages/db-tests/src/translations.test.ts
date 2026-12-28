import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { TRANSLATABLE_ENTITIES, TRANSLATABLE_FIELDS, translationLimit } from '@lelelolo/types';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

const newPromo = async (who: string, franchise: string | null, titleTh = 'สวัสดี', bodyTh = 'ข้อความ'): Promise<string> => {
  const f = franchise ? `'${franchise}'` : 'null';
  const id = (await as<{ id: string }>(db, who, `select public.save_promo(null, ${f}, 'Hello', 'Body', 'look_around', null, null, null, 0, true) as id`))[0]!.id;
  // Thai is written like any other language: as translations.
  if (titleTh !== '') await as(db, who, `select public.save_translation('promo', '${id}', 'title', 'th', '${titleTh}', 'typed')`);
  if (bodyTh !== '') await as(db, who, `select public.save_translation('promo', '${id}', 'body', 'th', '${bodyTh}', 'typed')`);
  return id;
};
const rows = async (who: string, id: string) =>
  as<{ field: string; language_code: string; text_value: string; source: string }>(db, who, `select field, language_code, text_value, source from translations where entity_id = '${id}' order by field, language_code`);
const save = (id: string, lang: string, text: string, source = 'typed', field = 'title', entity = 'promo') =>
  `select public.save_translation('${entity}', '${id}', '${field}', '${lang}', '${text}', '${source}') as wrote`;

describe('translations', () => {
  it('Thai is written as translation rows', async () => {
    const id = await newPromo(ID.master, null);
    expect(await rows('anon', id)).toEqual([
      { field: 'body', language_code: 'th', text_value: 'ข้อความ', source: 'typed' },
      { field: 'title', language_code: 'th', text_value: 'สวัสดี', source: 'typed' },
    ]);
  });
  it('saving the promo again keeps its Thai texts; Thai changes only through the translation tools', async () => {
    const id = await newPromo(ID.master, null);
    await as(db, ID.master, `select public.save_promo('${id}', null, 'Hello again', 'Body', 'look_around', null, null, null, 0, true)`);
    expect((await rows('anon', id)).map((r) => r.text_value).sort()).toEqual(['ข้อความ', 'สวัสดี'].sort());
    await as(db, ID.master, save(id, 'th', 'ใหม่'));
    expect((await rows('anon', id)).find((r) => r.field === 'title')!.text_value).toBe('ใหม่');
    await as(db, ID.master, `select public.delete_translation('promo', '${id}', 'body', 'th')`);
    expect(await rows('anon', id)).toEqual([{ field: 'title', language_code: 'th', text_value: 'ใหม่', source: 'typed' }]);
  });
  it('a new language is saved by the master; English is refused; the language must be on', async () => {
    const id = await newPromo(ID.master, null);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Xin chào')))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.master, save(id, 'en', 'Hello'))).toContain('English is the base');
    expect(await errorOf(db, ID.master, save(id, 'xx', 'Hello'))).toContain('unknown or switched-off');
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await errorOf(db, ID.master, save(id, 'vi', 'Xin chào'))).toContain('unknown or switched-off');
  });
  it('writing Thai to an item with no Thai yet', async () => {
    const id = await newPromo(ID.master, null, '', '');
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'th', 'แก้แล้ว')))[0]!.wrote).toBe(true);
    expect((await rows('anon', id)).find((r) => r.field === 'title')!.text_value).toBe('แก้แล้ว');
  });
  it('a machine translation never replaces typed text, but can fill an empty place', async () => {
    const id = await newPromo(ID.master, null);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Máy dịch', 'machine')))[0]!.wrote).toBe(true);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Gõ tay', 'typed')))[0]!.wrote).toBe(true);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'vi', 'Máy dịch lại', 'machine')))[0]!.wrote).toBe(false);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(id, 'th', 'เครื่องแปล', 'machine')))[0]!.wrote).toBe(false);
    const vi = (await rows('anon', id)).find((r) => r.language_code === 'vi')!;
    expect(vi).toMatchObject({ text_value: 'Gõ tay', source: 'typed' });
  });
  it('only who may edit the promo may translate it, and visitors only read live ones', async () => {
    const mine = await newPromo(ID.staffA, ID.fA);
    const everyone = await newPromo(ID.master, null);
    expect((await as<{ wrote: boolean }>(db, ID.staffA, save(mine, 'th', 'ของเรา')))[0]!.wrote).toBe(true);
    expect(await errorOf(db, ID.staffA, save(everyone, 'th', 'ของใคร'))).toContain('not allowed');
    expect(await errorOf(db, ID.custA, save(mine, 'th', 'ลูกค้า'))).not.toBeNull();
    expect(await errorOf(db, 'anon', save(mine, 'th', 'ผู้เยี่ยม'))).not.toBeNull();
    // a switched-off promo is invisible to visitors, and so are its translations
    await as(db, ID.staffA, `select public.save_promo('${mine}', '${ID.fA}', 'Hello', 'Body', 'look_around', null, null, null, 0, false)`);
    expect(await rows('anon', mine)).toEqual([]);
    expect((await rows(ID.staffA, mine)).length).toBeGreaterThan(0);
    await as(db, ID.master, `select public.delete_promo('${mine}')`);
    expect(await rows(ID.master, mine)).toEqual([]);
  });
  it('limits: empty and too long texts are refused', async () => {
    const id = await newPromo(ID.master, null);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    expect(await errorOf(db, ID.master, save(id, 'vi', '   '))).toContain('empty');
    expect(await errorOf(db, ID.master, save(id, 'vi', 'x'.repeat(61)))).toContain('longer than 60');
    expect(await errorOf(db, ID.master, save(id, 'vi', 'x'.repeat(161), 'typed', 'body'))).toContain('longer than 160');
    expect(await errorOf(db, ID.master, save(id, 'vi', 'x'.repeat(60)))).toBeNull();
  });
  it('a notice is translated by the Master and not shown to customers', async () => {
    await as(db, ID.master, `select public.send_notice(null, 'Hi', 'Body', 'สวัสดี', 'ข้อความ')`);
    const nid = (await db.query<{ id: string }>(`select id from notices limit 1`)).rows[0]!.id;
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    expect((await as<{ wrote: boolean }>(db, ID.master, save(nid, 'vi', 'Chào', 'typed', 'title', 'notice')))[0]!.wrote).toBe(true);
    await as(db, ID.master, save(nid, 'th', 'สวัสดี', 'typed', 'title', 'notice'));
    expect((await rows(ID.master, nid)).map((r) => r.language_code).sort()).toEqual(['th', 'vi']);
    expect(await rows(ID.custA, nid)).toEqual([]);
    expect(await rows('anon', nid)).toEqual([]);
  });
  it('the table cannot be written directly', async () => {
    const id = await newPromo(ID.master, null);
    expect(await errorOf(db, ID.master, `insert into translations (entity, entity_id, field, language_code, text_value) values ('promo', '${id}', 'title', 'th', 'x')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `delete from translations where entity_id = '${id}'`)).not.toBeNull();
  });
});

describe('translation tools (step 3a)', () => {
  it('lists the languages an item may be written in: the Country list for a franchise, every active language for everyone', async () => {
    await su(`update franchises set country_id = (select id from countries where code = 'TH') where not is_master`);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    const codes = async (who: string, f: string | null) => (await as<{ code: string }>(db, who, `select code from public.languages_for_franchise(${f ? `'${f}'` : 'null'})`)).map((r) => r.code);
    expect(await codes(ID.staffA, ID.fA)).toEqual(['en', 'th']);
    expect(await codes(ID.master, null)).toEqual(['en', 'th', 'vi']);
    await as(db, ID.master, `select public.set_country_languages((select id from countries where code = 'TH'), array['th','vi'])`);
    expect(await codes(ID.staffA, ID.fA)).toEqual(['th', 'vi']);
    await su(`update franchises set country_id = null where id = '${ID.fA}'`);
    expect(await codes(ID.staffA, ID.fA)).toEqual(['en', 'th', 'vi']);
    expect(await errorOf(db, 'anon', `select * from public.languages_for_franchise(null)`)).not.toBeNull();
  });
  it('removes one translation: not English, Thai like any other language, only by who may edit the item', async () => {
    const id = await newPromo(ID.master, null);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    await as(db, ID.master, save(id, 'vi', 'Xin chào'));
    const del = (lang: string, who = ID.master) => `select public.delete_translation('promo', '${id}', 'title', '${lang}') as removed`;
    expect(await errorOf(db, ID.staffA, del('vi'))).toContain('not allowed');
    expect(await errorOf(db, ID.master, del('en'))).toContain('English');
    expect((await as<{ removed: boolean }>(db, ID.master, del('th')))[0]!.removed).toBe(true);
    expect((await as<{ removed: boolean }>(db, ID.master, del('vi')))[0]!.removed).toBe(true);
    expect((await as<{ removed: boolean }>(db, ID.master, del('vi')))[0]!.removed).toBe(false);
    expect((await rows('anon', id)).some((r) => r.language_code === 'vi')).toBe(false);
  });
  it('the translation cache accepts any language code', async () => {
    await su(`insert into text_translations (source_hash, target_lang, translated) values ('abc', 'vi', 'x')`);
    await expect(db.exec(`insert into text_translations (source_hash, target_lang, translated) values ('abd', 'VI!', 'x')`)).rejects.toThrow();
  });
});

describe('limits agree with packages/types', () => {
  it('the database and the shared code give every field the same longest text', async () => {
    for (const e of TRANSLATABLE_ENTITIES) for (const f of TRANSLATABLE_FIELDS) {
      const r = await as<{ n: number }>(db, 'anon', `select app.translation_limit('${e}', '${f}') as n`);
      expect(r[0]!.n).toBe(translationLimit(e, f));
    }
  });
});
