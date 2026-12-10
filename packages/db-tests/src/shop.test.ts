import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const hours = [{ weekday: 1, start: '09:00', end: '17:00' }, { weekday: 2, start: '09:00', end: '17:00' }];
const offer = (extra: Record<string, unknown> = {}) => ({ title: 'Fix tap', priceMinor: 35000, priceIsFrom: false, durationMinutes: 60, serviceLocation: 'at_customer', paymentMethods: ['cash', 'promptpay'], active: true, ...extra });
const shop = (extra: Record<string, unknown> = {}) => ({ shopName: 'New Shop', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: hours, offers: [offer()], ...extra });
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;

const newVendor = async (): Promise<string> => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('+66811111111', '{"role":"vendor"}'::jsonb) returning id`);
  return u.rows[0]?.id ?? '';
};
const save = (who: string, s: unknown) => as<{ r: { offerIds: string[] } }>(db, who, `select public.save_vendor_shop(${q(s)}) as r`);
const row = async (id: string) => (await db.query<Record<string, unknown>>(`select * from vendors where id = '${id}'`)).rows[0] ?? {};

describe('vendor sign-up and saving the shop', () => {
  it('sign-up as a vendor also creates an empty draft shop in the launch franchise', async () => {
    const id = await newVendor();
    const v = await row(id);
    expect(v).toMatchObject({ franchise_id: ID.fA, shop_name: '', approval_status: 'draft', approved: false, online: false });
  });
  it('seeds the starting categories for everyone, including signed-out visitors', async () => {
    const names = (await as<{ name: string }>(db, 'anon', 'select name from categories order by name')).map((r) => r.name);
    expect(names).toEqual(expect.arrayContaining(['Plumbing', 'Cleaning', 'Electrician', 'Dentist']));
  });
  it('saves name, location, hours and offers, and returns the new offer ids in order', async () => {
    const id = await newVendor();
    const res = await save(id, shop({ offers: [offer(), offer({ title: 'Fix pipe', priceMinor: 50000, priceIsFrom: true })] }));
    const ids = res[0]?.r.offerIds ?? [];
    expect(ids).toHaveLength(2);
    expect(await row(id)).toMatchObject({ shop_name: 'New Shop', category_id: CAT, lat: 13.75, lng: 100.5, published: true });
    const offers = await as<{ id: string; title: string; price_is_from: boolean; franchise_id: string }>(db, id, `select id, title, price_is_from, franchise_id from offers where vendor_id = '${id}' order by title`);
    expect(offers.map((o) => o.title)).toEqual(['Fix pipe', 'Fix tap']);
    expect(offers.every((o) => o.franchise_id === ID.fA)).toBe(true);
    expect(offers.find((o) => o.title === 'Fix pipe')?.price_is_from).toBe(true);
  });
  it('saving again updates offers in place by id, adds new ones, and hides removed ones instead of deleting', async () => {
    const id = await newVendor();
    const first = (await save(id, shop({ offers: [offer(), offer({ title: 'B' })] })))[0]?.r.offerIds ?? [];
    const second = (await save(id, shop({ offers: [offer({ id: first[0], title: 'Fix tap v2', priceMinor: 40000 }), offer({ title: 'C' })] })))[0]?.r.offerIds ?? [];
    expect(second[0]).toBe(first[0]);
    const all = await as<{ id: string; title: string; active: boolean; price_minor: number }>(db, id, `select id, title, active, price_minor from offers where vendor_id = '${id}' order by title`);
    expect(all.map((o) => [o.title, o.active])).toEqual([['B', false], ['C', true], ['Fix tap v2', true]]);
    expect(all.find((o) => o.title === 'Fix tap v2')?.price_minor).toBe(40000);
  });
  it('rejects bad data without changing anything', async () => {
    const id = await newVendor();
    const bad: [string, unknown][] = [
      ['invalid weekly hours', shop({ schedule: [{ weekday: 9, start: '09:00', end: '17:00' }] })],
      ['invalid weekly hours', shop({ schedule: [{ weekday: 1, start: '17:00', end: '09:00' }] })],
      ['unknown category', shop({ categoryId: '00000000-0000-4000-8000-0000000009ff' })],
      ['choose a category first', shop({ categoryId: null })],
      ['every service needs a title', shop({ offers: [offer({ title: '  ' })] })],
      ['invalid price', shop({ offers: [offer({ priceMinor: -5 })] })],
      ['choose at least one payment method', shop({ offers: [offer({ paymentMethods: [] })] })],
      ['unknown offer', shop({ offers: [offer({ id: ID.offerA })] })],
    ];
    for (const [msg, s] of bad) expect(await errorOf(db, id, `select public.save_vendor_shop(${q(s)})`), msg).toContain(msg);
    expect((await row(id))['shop_name']).toBe('');
    expect((await db.query(`select 1 from offers where vendor_id = '${id}'`)).rows).toHaveLength(0);
  });
  it('only vendors can save a shop, signed-in only, and never touch another vendor’s offers', async () => {
    expect(await errorOf(db, ID.custA, `select public.save_vendor_shop(${q(shop())})`)).toContain('only vendors');
    expect(await errorOf(db, 'anon', `select public.save_vendor_shop(${q(shop())})`)).not.toBeNull();
    const id = await newVendor();
    expect(await errorOf(db, id, `select public.save_vendor_shop(${q(shop({ offers: [offer({ id: ID.offerA2 })] }))})`)).toContain('unknown offer');
    expect((await db.query<{ title: string }>(`select title from offers where id = '${ID.offerA2}'`)).rows[0]?.title).toBe('Fix pipe');
  });
});

describe('approval rules', () => {
  const ready = async (): Promise<string> => {
    const id = await newVendor();
    await save(id, shop());
    await as(db, id, `select public.set_vendor_photo('${id}/profile-1.jpg')`);
    return id;
  };

  it('a shop that is not complete cannot be sent for approval, and the server says what is missing', async () => {
    const id = await newVendor();
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('add your shop name');
    await save(id, shop({ offers: [], schedule: [] }));
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('profile photo');
    await as(db, id, `select public.set_vendor_photo('${id}/p.jpg')`);
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('weekly hours');
    await save(id, shop({ offers: [] }));
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('a service or product');
  });
  it('a complete shop can be sent, taken back, and sent again', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await row(id)).toMatchObject({ approval_status: 'pending', approved: false });
    await as(db, id, `update vendors set approval_status = 'draft' where id = '${id}'`);
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect((await row(id))['approval_status']).toBe('pending');
  });
  it('a vendor can never approve themselves, in any way', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await errorOf(db, id, `update vendors set approval_status = 'approved' where id = '${id}'`)).toContain('only the franchise');
    expect(await errorOf(db, id, `update vendors set approved = true where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, id, `update vendors set franchise_id = '${ID.fB}' where id = '${id}'`)).not.toBeNull();
    expect(await row(id)).toMatchObject({ approval_status: 'pending', approved: false, franchise_id: ID.fA });
  });
  it('the franchise approves, then the vendor can go online and the shop shows on the public map', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await errorOf(db, id, `update vendors set online = true where id = '${id}'`)).toContain('must be approved');
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(true);
    await as(db, id, `update vendors set online = true where id = '${id}'`);
    const visible = await as<{ id: string }>(db, 'anon', `select id from vendors where id = '${id}'`);
    expect(visible).toHaveLength(1);
    expect(await as(db, 'anon', `select 1 from offers where vendor_id = '${id}'`)).toHaveLength(1);
  });
  it('another franchise cannot approve; a rejected shop can be fixed and sent again', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    await as(db, ID.vendorB, `update vendors set approval_status = 'approved' where id = '${id}'`).catch(() => undefined);
    expect((await row(id))['approval_status']).toBe('pending');
    await as(db, ID.master, `update vendors set approval_status = 'rejected' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(false);
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect((await row(id))['approval_status']).toBe('pending');
  });
  it('an approved shop that is changed to unapproved goes offline-safe: approved always follows the status', async () => {
    const id = await ready();
    await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); // dashboard / service role: no signed-in user
    await db.exec(`update vendors set approval_status = 'approved', online = true where id = '${id}'`);
    expect((await row(id))['approved']).toBe(true);
    await db.exec(`update vendors set approval_status = 'rejected' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(false);
    expect(await as(db, 'anon', `select 1 from vendors where id = '${id}'`)).toHaveLength(0);
  });
});

describe('profile photo', () => {
  it('can only point inside the vendor’s own folder', async () => {
    const id = await newVendor();
    for (const bad of [`${ID.vendorA}/x.jpg`, '../x.jpg', `${id}/a/b.jpg`, '', `${id}/`]) {
      expect(await errorOf(db, id, `select public.set_vendor_photo('${bad}')`), bad).toContain('invalid photo path');
    }
    expect(await errorOf(db, id, `update vendors set profile_photo_path = 'x' where id = '${id}'`)).not.toBeNull();
    await as(db, id, `select public.set_vendor_photo('${id}/me.jpg')`);
    expect((await row(id))['profile_photo_path']).toBe(`${id}/me.jpg`);
  });
  it('customers cannot set a shop photo', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_vendor_photo('${ID.custA}/x.jpg')`)).toContain('only vendors');
  });
  it('storage: anyone can read vendor photos, but only the owner writes into their own folder', async () => {
    const id = await newVendor();
    await as(db, id, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${id}/me.jpg')`);
    expect(await errorOf(db, id, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${ID.vendorA}/evil.jpg')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${ID.custA}/x.jpg')`)).toBeNull();
    expect(await as(db, 'anon', `select 1 from storage.objects where bucket_id = 'vendor-photos' and name = '${id}/me.jpg'`)).toHaveLength(1);
    expect(await as(db, ID.vendorA, `delete from storage.objects where name = '${id}/me.jpg' returning 1`)).toHaveLength(0);
  });
});
