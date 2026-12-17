import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

describe('profile photo', () => {
  it('anyone signed in sets and clears their own photo, only inside their own folder', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_my_avatar('${ID.custA}/me-1.jpg')`)).toBeNull();
    expect(await as(db, ID.custA, 'select avatar_path from profiles where id = auth.uid()')).toEqual([{ avatar_path: `${ID.custA}/me-1.jpg` }]);
    expect(await errorOf(db, ID.custA, `select public.set_my_avatar('${ID.custB}/x.jpg')`)).toContain('invalid photo path');
    expect(await errorOf(db, ID.custA, `select public.set_my_avatar('${ID.custA}/../x.jpg')`)).toContain('invalid photo path');
    expect(await errorOf(db, ID.custA, `select public.set_my_avatar(null)`)).toBeNull();
    expect(await errorOf(db, 'anon', `select public.set_my_avatar('x/y.jpg')`)).not.toBeNull();
  });
  it('the column cannot be written directly, and nobody else can change it', async () => {
    expect(await errorOf(db, ID.custA, `update profiles set avatar_path = '${ID.custB}/x.jpg' where id = auth.uid()`)).not.toBeNull(); // refused by the table grant, or by the guard trigger
    await as(db, ID.custB, `select public.set_my_avatar('${ID.custB}/b.jpg')`);
    expect(await as(db, ID.custA, `select avatar_path from profiles where id = '${ID.custB}'`)).toHaveLength(0);
  });
});
