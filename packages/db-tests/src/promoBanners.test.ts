import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const make = async (who: string, franchise = 'null') =>
  (await as<{ id: string }>(db, who, `select public.save_promo(null, ${franchise}, 'Hello', 'สวัสดี', '', '', 'rewards', null, null, null, 0, true) as id`))[0]!.id;
beforeEach(async () => { db = await makeDb(); });

describe('promo banners', () => {
  it('the master sets a picture and a Hero placement; customers see them', async () => {
    const id = await make(ID.master);
    expect(await errorOf(db, ID.master, `select public.set_promo_picture('${id}', 'en', '${id}/en-1797000000000.png')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_promo_picture('${id}', 'th', '${id}/th-1797000000001.webp')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_promo_placement('${id}', 'hero')`)).toBeNull();
    const row = (await as<{ placement: string; picture_en_path: string; picture_th_path: string }>(db, ID.custA, `select placement, picture_en_path, picture_th_path from public.my_home_promos()`))[0]!;
    expect(row).toEqual({ placement: 'hero', picture_en_path: `${id}/en-1797000000000.png`, picture_th_path: `${id}/th-1797000000001.webp` });
    expect(await errorOf(db, ID.master, `select public.set_promo_picture('${id}', 'en', null)`)).toBeNull();
  });
  it('refuses a bad path, a bad language, an SVG, another promo\'s folder and a direct column write', async () => {
    const id = await make(ID.master);
    const other = await make(ID.master);
    for (const [lang, path] of [['en', `${id}/en-1797000000000.svg`], ['th', `${id}/en-1797000000000.png`], ['en', `${other}/en-1797000000000.png`], ['en', `${id}/../x.png`]]) {
      expect(await errorOf(db, ID.master, `select public.set_promo_picture('${id}', '${lang}', '${path}')`)).toContain('invalid picture path');
    }
    expect(await errorOf(db, ID.master, `select public.set_promo_picture('${id}', 'fr', null)`)).toContain('unknown language');
    expect(await errorOf(db, ID.master, `select public.set_promo_placement('${id}', 'banner')`)).toContain('unknown placement');
    expect(await errorOf(db, ID.master, `update home_promos set picture_en_path = 'x' where id = '${id}'`)).not.toBeNull();
  });
  it('franchise staff edit only their own franchise promos; customers edit none', async () => {
    const mine = await make(ID.staffA, `'${ID.fA}'`);
    expect(await errorOf(db, ID.staffA, `select public.set_promo_placement('${mine}', 'hero')`)).toBeNull();
    const everyone = await make(ID.master);
    expect(await errorOf(db, ID.staffA, `select public.set_promo_placement('${everyone}', 'hero')`)).toContain('not allowed');
    expect(await errorOf(db, ID.custA, `select public.set_promo_picture('${mine}', 'en', null)`)).toContain('not allowed');
  });
});
