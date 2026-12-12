import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const own = (file: string) => `${ID.vendorA}/${file}`;
const images = async () => (await db.query<{ logo_path: string | null; banner_path: string | null }>(`select logo_path, banner_path from vendors where id = '${ID.vendorA}'`)).rows[0];

describe('shop logo and banner', () => {
  it('a provider sets and clears each image inside their own folder', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('logo', '${own('logo-1.png')}')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('banner', '${own('banner-1.jpg')}')`)).toBeNull();
    expect(await images()).toEqual({ logo_path: own('logo-1.png'), banner_path: own('banner-1.jpg') });
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('logo', null)`)).toBeNull();
    expect(await images()).toEqual({ logo_path: null, banner_path: own('banner-1.jpg') });
  });
  it('refuses another provider\'s folder, a path with slashes, and an unknown kind', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('logo', '${ID.vendorA2}/x.png')`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('logo', '${own('a/b.png')}')`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('logo', '../x.png')`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_image('cover', '${own('x.png')}')`)).toMatch(/not allowed/);
  });
  it('customers, guests and the images columns themselves are closed', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_vendor_image('logo', '${own('x.png')}')`)).toMatch(/only vendors/);
    expect(await errorOf(db, 'anon', `select public.set_vendor_image('logo', '${own('x.png')}')`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `update vendors set logo_path = '${own('x.png')}' where id = '${ID.vendorA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `update vendors set banner_path = '${own('x.png')}' where id = '${ID.vendorA}'`)).not.toBeNull();
  });
  it('the public shop page carries the images of an approved, published shop', async () => {
    await as(db, ID.vendorA, `select public.set_vendor_image('logo', '${own('logo-1.png')}')`);
    await as(db, ID.vendorA, `select public.set_vendor_image('banner', '${own('banner-1.jpg')}')`);
    await db.exec(`update vendors set published = true where id = '${ID.vendorA}'`);
    const [row] = await as<{ s: { logo_path: string | null; banner_path: string | null; shop_name: string } | null }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`);
    expect(row?.s).toMatchObject({ logo_path: own('logo-1.png'), banner_path: own('banner-1.jpg') });
  });
});
