import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

describe('category pictures', () => {
  it('the master sets and clears a picture, in the category folder and a known image type only', async () => {
    expect(await errorOf(db, ID.master, `select public.set_category_icon_image('${ID.cat}', '${ID.cat}/icon-1797000000000.png')`)).toBeNull();
    expect(await as(db, 'anon', `select icon_path from categories where id = '${ID.cat}'`)).toEqual([{ icon_path: `${ID.cat}/icon-1797000000000.png` }]);
    expect(await errorOf(db, ID.master, `select public.set_category_icon_image('${ID.cat}', '${ID.cat}/icon-1797000000000.svg')`)).toContain('invalid picture path');
    expect(await errorOf(db, ID.master, `select public.set_category_icon_image('${ID.cat}', '${ID.cat}/../x.png')`)).toContain('invalid picture path');
    expect(await errorOf(db, ID.master, `select public.set_category_icon_image('${ID.cat}', null)`)).toBeNull();
  });
  it('nobody else can set it, and the column cannot be written directly', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_category_icon_image('${ID.cat}', '${ID.cat}/icon-1797000000000.png')`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.set_category_icon_image('${ID.cat}', null)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `update categories set icon_path = 'x' where id = '${ID.cat}'`)).not.toBeNull();
  });
});
