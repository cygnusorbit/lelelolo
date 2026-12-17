import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

describe('service photos', () => {
  it('a vendor sets and clears the photo of their own service, only inside their own folder', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_offer_photo('${ID.offerA}', '${ID.vendorA}/tap-1.jpg')`)).toBeNull();
    expect(await as(db, ID.custA, `select photo_path from offers where id = '${ID.offerA}'`)).toEqual([{ photo_path: `${ID.vendorA}/tap-1.jpg` }]);
    expect(await errorOf(db, ID.vendorA, `select public.set_offer_photo('${ID.offerA}', '${ID.vendorA2}/x.jpg')`)).toContain('invalid photo path');
    expect(await errorOf(db, ID.vendorA, `select public.set_offer_photo('${ID.offerA}', '${ID.vendorA}/../x.jpg')`)).toContain('invalid photo path');
    expect(await errorOf(db, ID.vendorA, `select public.set_offer_photo('${ID.offerA}', null)`)).toBeNull();
  });
  it('nobody else can change it', async () => {
    expect(await errorOf(db, ID.vendorA2, `select public.set_offer_photo('${ID.offerA}', '${ID.vendorA2}/x.jpg')`)).toContain('service not found');
    expect(await errorOf(db, ID.custA, `select public.set_offer_photo('${ID.offerA}', '${ID.custA}/x.jpg')`)).toContain('only vendors');
    expect(await errorOf(db, ID.vendorA, `update offers set photo_path = 'x' where id = '${ID.offerA}'`)).not.toBeNull();
  });
});
