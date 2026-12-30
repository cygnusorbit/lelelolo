import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const CAT2 = '00000000-0000-4000-8000-000000000102';
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const service = (x: Record<string, unknown> = {}) => ({ type: 'service', title: 'Haircut', priceMinor: 30000, durationMinutes: 45, serviceLocation: 'at_vendor', paymentMethods: ['cash'], active: true, ...x });
const product = (x: Record<string, unknown> = {}) => ({ type: 'product', title: 'Shampoo', priceMinor: 12000, serviceLocation: 'vendor_delivers', paymentMethods: ['cash'], active: true, stock: 5, ...x });
const save = async (o: unknown, who: string = ID.vendorA) => (await as<{ id: string }>(db, who, `select public.save_offer(${q(o)}) as id`))[0]!.id;
const saveError = (o: unknown, who: string = ID.vendorA) => errorOf(db, who, `select public.save_offer(${q(o)})`);
const row = async (id: string) => (await db.query<Record<string, unknown>>(`select * from offers where id = '${id}'`)).rows[0]!;
const order = async (items: [string, number][], start: string | null = null) =>
  (await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', ${q(items.map(([offer_id, quantity]) => ({ offer_id, quantity })))}, ${start ?? 'null'}, 'cash') as id`))[0]!.id;
const TOMORROW_10 = `(((now() at time zone 'Asia/Bangkok')::date + 1 + time '10:00') at time zone 'Asia/Bangkok')`;

describe('saving a service or a product', () => {
  it('keeps the type; a product has stock and never a duration', async () => {
    expect(await row(await save(service()))).toMatchObject({ type: 'service', duration_minutes: 45, stock: null, category_id: ID.cat, franchise_id: ID.fA });
    expect(await row(await save(product({ durationMinutes: 60 })))).toMatchObject({ type: 'product', duration_minutes: null, stock: 5 });
  });
  it('editing does not undo stock sold meanwhile, unless the vendor typed a new number', async () => {
    const id = await save(product());
    await order([[id, 2]]);
    const { stock: _unsent, ...edit } = product({ id, title: 'Shampoo 200 ml' });
    await save(edit);
    expect(await row(id)).toMatchObject({ title: 'Shampoo 200 ml', stock: 3 });
    await save({ ...edit, stock: 20 });
    expect((await row(id))['stock']).toBe(20);
    await save({ ...edit, stock: null });
    expect((await row(id))['stock']).toBeNull();
  });
  it('moves a service to products, and keeps the type when it is not sent', async () => {
    const id = await save(service());
    await save(service({ id, type: 'product' }));
    expect(await row(id)).toMatchObject({ type: 'product', duration_minutes: null });
    const { type: _unsent, ...untyped } = service({ id });
    await save(untyped);
    expect((await row(id))['type']).toBe('product');
  });
  it('refuses bad data, other vendors, customers and visitors', async () => {
    expect(await saveError(product({ type: 'event' }))).toContain('unknown item type');
    expect(await saveError(product({ stock: -1 }))).toContain('stock cannot be negative');
    expect(await saveError(product({ priceMinor: undefined }))).toContain('invalid price');
    expect(await saveError(product({ id: ID.offerA2 }))).toContain('unknown offer');
    expect(await saveError(product(), ID.custA)).toContain('only vendors');
    expect(await saveError(product(), 'anon')).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select app.write_offer((select v from vendors v where id = '${ID.vendorA2}'), ${q(product())})`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.remove_offer('${ID.offerA2}')`)).toContain('unknown offer');
  });
});

describe('each item is saved on its own', () => {
  const basics = (x: Record<string, unknown> = {}) => ({ shopName: 'Shop A', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: [{ weekday: 1, start: '09:00', end: '17:00' }], ...x });
  it('saving the shop details leaves items alone, and items follow a new category', async () => {
    const id = await save(product());
    await as(db, ID.vendorA, `select public.save_vendor_shop(${q(basics({ categoryId: CAT2 }))})`);
    expect(await row(id)).toMatchObject({ active: true, removed_at: null, category_id: CAT2 });
    expect(await row(ID.offerA)).toMatchObject({ active: true, category_id: CAT2 });
  });
  it('removed is not the same as hidden', async () => {
    const hidden = await save(product({ active: false }));
    const gone = await save(product({ title: 'Old' }));
    await as(db, ID.vendorA, `select public.remove_offer('${gone}')`);
    expect((await row(hidden))['removed_at']).toBeNull();
    expect((await row(gone))['removed_at']).not.toBeNull();
    expect((await row(gone))['active']).toBe(false);
    expect(await saveError(product({ id: gone }))).toContain('unknown offer');
  });
  it('the shop front changes the section and the switch without touching the stock', async () => {
    const id = await save(product());
    await as(db, ID.vendorA, `select public.set_offer_section('${id}', null, false)`);
    expect(await row(id)).toMatchObject({ available: false, stock: 5 });
    expect(await errorOf(db, ID.vendorA2, `select public.set_offer_section('${id}', null, true)`)).toContain('offer not found');
  });
});

describe('ordering', () => {
  it('products add no time: a service and three products book only the service', async () => {
    const s = await save(service({ durationMinutes: 45 }));
    const p = await save(product());
    const id = await order([[s, 1], [p, 3]], TOMORROW_10);
    const o = (await db.query<{ m: number; locked_price_minor: number }>(`select extract(epoch from booked_end - booked_start)::integer / 60 as m, locked_price_minor from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ m: 45, locked_price_minor: 66000 });
    expect((await row(p))['stock']).toBe(2);
  });
  it('an order with only products is placed without a time, and a time is refused', async () => {
    const p = await save(product());
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${q([{ offer_id: p, quantity: 1 }])}, ${TOMORROW_10}, 'cash')`)).toContain('only products');
    const id = await order([[p, 1]]);
    expect((await db.query<{ booked_start: string | null }>(`select booked_start from orders where id = '${id}'`)).rows[0]!.booked_start).toBeNull();
  });
  it('the public shop page says which items are products', async () => {
    await save(product());
    const shop = (await as<{ r: { offers: { title: string; type: string }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r;
    expect(shop.offers.map((o) => [o.title, o.type])).toEqual([['Fix tap', 'service'], ['Shampoo', 'product']]);
  });
});
