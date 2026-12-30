import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { OfferDraftSchema, type ShopDraft } from '@lelelolo/vendor-core';
import { createShopApi, offerPayload, shopPayload } from './shop';

const uid = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const CAT = '00000000-0000-4000-8000-000000000101';

/** Query-builder stand-in: every call returns itself; awaiting gives the next queued result (or the default). */
const fake = (results: { data?: unknown; error?: { message: string } | null }[], extra: Record<string, unknown> = {}) => {
  const spy = vi.fn();
  const queue = [...results];
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop in extra) return extra[prop];
      if (prop === 'then') { const r = queue.length > 1 ? queue.shift() : queue[0]; return (res: (v: unknown) => void) => res({ data: r?.data ?? null, error: r?.error ?? null }); }
      return (...args: unknown[]) => { spy(prop, ...args); return new Proxy(chain, handler); };
    },
  };
  return { client: new Proxy(chain, handler) as unknown as SupabaseClient, spy };
};

const offer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 35000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const shop: ShopDraft = { shopName: '  Somchai  ', categoryId: CAT, profilePhotoUri: 'file://p.jpg', location: { lat: 13.75, lng: 100.5 }, offers: [offer], schedule: [{ weekday: 1, start: '09:00', end: '17:00' }] };

describe('shop payload', () => {
  it('trims the name, sends the location but not the items, and never anything about approval or the photo file', () => {
    const p = shopPayload(shop);
    expect(p).toMatchObject({ shopName: 'Somchai', categoryId: CAT, lat: 13.75, lng: 100.5 });
    expect(p).not.toHaveProperty('offers');
    expect(JSON.stringify(p)).not.toMatch(/approv|online|file:/i);
  });
  it('sends null for a missing location', () => {
    expect(shopPayload({ ...shop, location: null }).lat).toBeNull();
  });
  it('an item keeps its id and type; a product never sends a duration', () => {
    expect(offerPayload(offer)).toMatchObject({ id: null, type: 'service', title: 'Fix tap', priceMinor: 35000, paymentMethods: ['cash'], stock: null });
    expect(offerPayload({ ...offer, id: uid(1), type: 'product', durationMinutes: 60 })).toMatchObject({ id: uid(1), type: 'product', durationMinutes: null });
  });
  it('sends the stock only for a new item or when it was changed, so sales are not undone', () => {
    const saved = { ...offer, id: uid(1), type: 'product' as const, stock: 5 };
    expect(offerPayload({ ...saved, title: 'New name' }, saved)).not.toHaveProperty('stock');
    expect(offerPayload({ ...saved, stock: 8 }, saved)).toHaveProperty('stock', 8);
    expect(offerPayload({ ...saved, stock: null }, saved)).toHaveProperty('stock', null);
    expect(offerPayload({ ...offer, type: 'product', stock: 5 })).toHaveProperty('stock', 5);
  });
});

describe('shop api', () => {
  it('saves the shop details through the server function', async () => {
    const { client, spy } = fake([{ data: { offerIds: [] } }]);
    expect(await createShopApi(client).saveShop(shop)).toEqual({ ok: true, data: null });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_vendor_shop', { p_shop: expect.objectContaining({ shopName: 'Somchai' }) });
  });
  it('saves and removes one item; a strange answer is an error', async () => {
    const { client, spy } = fake([{ data: uid(1) }]);
    expect(await createShopApi(client).saveOffer(offer)).toEqual({ ok: true, data: uid(1) });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_offer', { p_offer: expect.objectContaining({ type: 'service', title: 'Fix tap' }) });
    expect((await createShopApi(fake([{ data: null }]).client).saveOffer(offer)).ok).toBe(false);
    expect(await createShopApi(client).removeOffer(uid(1))).toEqual({ ok: true, data: null });
    expect(spy).toHaveBeenCalledWith('rpc', 'remove_offer', { p_offer: uid(1) });
  });
  it('loads items with type and stock, leaving out removed ones', async () => {
    const { client, spy } = fake([{ data: [{ id: uid(2), type: 'product', title: 'Soap', price_minor: 900, currency: 'THB', price_is_from: false, duration_minutes: null, service_location: 'vendor_delivers', payment_methods: ['cash'], active: true, stock: 7 }] }]);
    const r = await createShopApi(client).loadOffers(uid(1));
    expect(r.ok && r.data[0]).toMatchObject({ id: uid(2), type: 'product', stock: 7 });
    expect(spy).toHaveBeenCalledWith('is', 'removed_at', null);
  });
  it('refuses a sample (non-uuid) category before calling the server', async () => {
    const { client, spy } = fake([{ data: null }]);
    const r = await createShopApi(client).saveShop({ ...shop, categoryId: 'cat-plumbing' });
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('turns server messages into plain words and hides unknown ones', async () => {
    const a = fake([{ error: { message: 'shop is not ready: add your profile photo' } }]);
    expect(await createShopApi(a.client).submitForApproval(uid(1))).toEqual({ ok: false, message: 'Add your profile photo before sending for approval' });
    const b = fake([{ error: { message: 'shop must be approved before going online' } }]);
    expect(await createShopApi(b.client).setOnline(uid(1), true)).toEqual({ ok: false, message: 'Your shop must be approved before you can go online' });
    const c = fake([{ error: { message: 'duplicate key value violates unique constraint "pg_internal"' } }]);
    expect(await createShopApi(c.client).saveShop(shop)).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
  it('loads the saved shop with its offers', async () => {
    const vendor = { shop_name: 'Saved', category_id: CAT, lat: 13.7, lng: 100.5, schedule: [{ weekday: 2, start: '08:00', end: '12:00' }], approval_status: 'pending', online: false, profile_photo_path: `${uid(1)}/p.jpg` };
    const offers = [{ id: uid(2), title: 'Fix', price_minor: 1000, currency: 'THB', price_is_from: true, duration_minutes: null, service_location: 'either', payment_methods: ['cash', 'promptpay'], active: false }];
    const { client } = fake([{ data: vendor }, { data: offers }]);
    const r = await createShopApi(client).loadShop(uid(1));
    expect(r.ok && r.data).toMatchObject({ shopName: 'Saved', approval: 'pending', location: { lat: 13.7, lng: 100.5 }, profilePhotoPath: `${uid(1)}/p.jpg` });
    expect(r.ok && r.data?.offers[0]).toMatchObject({ id: uid(2), priceIsFrom: true, active: false, paymentMethods: ['cash', 'promptpay'] });
  });
  it('a vendor with no shop row yet loads as null; a malformed row is an error, not garbage', async () => {
    expect(await createShopApi(fake([{ data: null }]).client).loadShop(uid(1))).toEqual({ ok: true, data: null });
    const bad = fake([{ data: { shop_name: 5 } }, { data: [] }]);
    expect((await createShopApi(bad.client).loadShop(uid(1))).ok).toBe(false);
  });
  it('lists categories', async () => {
    const { client } = fake([{ data: [{ id: CAT, name: 'Plumbing', instant_request: true }, { id: uid(2), name: 'Cleaning', instant_request: false }] }]);
    // The "Request now" flag must survive, otherwise the customer app finds no service to request.
    expect(await createShopApi(client).listCategories()).toEqual({ ok: true, data: [{ id: CAT, name: 'Plumbing', instant: true }, { id: uid(2), name: 'Cleaning', instant: false }] });
  });
});

describe('profile photo upload', () => {
  const storage = (uploadError: { message: string } | null) => {
    const upload = vi.fn(async () => ({ data: {}, error: uploadError }));
    return { upload, extra: { storage: { from: () => ({ upload, getPublicUrl: (p: string) => ({ data: { publicUrl: `https://x/${p}` } }) }) } } };
  };
  it('uploads into the vendor’s own folder, then records the path with the server function', async () => {
    const s = storage(null);
    const { client, spy } = fake([{ data: null }], s.extra);
    const r = await createShopApi(client, async () => new ArrayBuffer(10)).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect(r.ok && r.data).toMatch(new RegExp(`^${uid(1)}/profile-\\d+\\.jpg$`));
    expect(s.upload).toHaveBeenCalledWith(expect.stringMatching(new RegExp(`^${uid(1)}/`)), expect.anything(), expect.objectContaining({ contentType: 'image/jpeg' }));
    expect(spy).toHaveBeenCalledWith('rpc', 'set_vendor_photo', { p_path: expect.stringContaining(uid(1)) });
  });
  it('does not record anything when the upload fails, and never shows the raw error', async () => {
    const s = storage({ message: 'StorageApiError: bucket policy xyz' });
    const { client, spy } = fake([{ data: null }], s.extra);
    const r = await createShopApi(client, async () => new ArrayBuffer(10)).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect(r).toEqual({ ok: false, message: 'The photo could not be uploaded. Check your connection and try again' });
    expect(spy).not.toHaveBeenCalledWith('rpc', 'set_vendor_photo', expect.anything());
  });
  it('rejects an unreadable, empty or oversized photo before uploading', async () => {
    const s = storage(null);
    const { client } = fake([{ data: null }], s.extra);
    const api = (read: () => Promise<ArrayBuffer>) => createShopApi(client, read).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect((await api(async () => { throw new Error('x'); })).ok).toBe(false);
    expect((await api(async () => new ArrayBuffer(0))).ok).toBe(false);
    expect((await api(async () => new ArrayBuffer(6 * 1024 * 1024))).ok).toBe(false);
    expect(s.upload).not.toHaveBeenCalled();
  });
});
