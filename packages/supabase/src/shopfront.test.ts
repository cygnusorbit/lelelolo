import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createShopFrontApi } from './shopfront';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } | null }) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }),
  };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc: (n: string, a: unknown) => { spy('rpc', n, a); return Promise.resolve(done); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('shop front api', () => {
  it('saves the front and reads it back with blanks for empty fields', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).updateFront('Fast', '12 Road', false);
    expect(spy).toHaveBeenCalledWith('rpc', 'update_shop_front', { p_description: 'Fast', p_address: '12 Road', p_comes_to_you: false });
    expect(await createShopFrontApi(fake({ data: { description: null, address: null, comes_to_you: true } }).client).getFront(ID)).toEqual({ ok: true, data: { description: '', address: '', comesToYou: true } });
  });
  it('turns baht into satang and keeps the percent as it is', async () => {
    const { client, spy } = fake({});
    const api = createShopFrontApi(client);
    await api.saveCoupon(null, { code: ' save10 ', kind: 'percent', value: '10', minTotalMajor: '300', maxUses: '5' }, 'THB');
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'save10', p_percent: 10, p_amount: null, p_min: 30000, p_max_uses: 5, p_expires: null, p_active: true });
    await api.saveCoupon(null, { code: 'FLAT', kind: 'amount', value: '50', minTotalMajor: '', maxUses: '' }, 'THB', false);
    expect(spy).toHaveBeenLastCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'FLAT', p_percent: null, p_amount: 5000, p_min: 0, p_max_uses: null, p_expires: null, p_active: false });
  });
  it('an amount coupon uses the decimals of the shop currency', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).saveCoupon(null, { code: 'YEN', kind: 'amount', value: '500', minTotalMajor: '3000', maxUses: '' }, 'JPY');
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', expect.objectContaining({ p_amount: 500, p_min: 3000 }));
  });
  it('does not call the server for a bad coupon or an empty section name', async () => {
    const { client, spy } = fake({});
    const api = createShopFrontApi(client);
    expect((await api.saveCoupon(null, { code: 'x', kind: 'percent', value: '10', minTotalMajor: '', maxUses: '' }, 'THB')).ok).toBe(false);
    expect((await api.saveSection(null, '   ', 0)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('lists offers with stock and the sold out flag', async () => {
    const r = await createShopFrontApi(fake({ data: [{ id: ID, title: 'Tap', price_minor: 100, duration_minutes: 30, section_id: null, stock: 0, available: true }] }).client).listOffers(ID);
    expect(r.ok && r.data[0]).toMatchObject({ stock: 0, soldOut: true, durationMinutes: 30 });
  });
  it('changes the section and the switch without sending the stock', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).setOfferSection(ID, null, false);
    expect(spy).toHaveBeenCalledWith('rpc', 'set_offer_section', { p_offer: ID, p_section: null, p_available: false });
  });
  it('favourites and the public page', async () => {
    const { client, spy } = fake({ data: null });
    const api = createShopFrontApi(client);
    await api.setFavourite(ID, true, true);
    expect(spy).toHaveBeenCalledWith('rpc', 'set_favourite', { p_vendor: ID, p_on: true, p_notify: true });
    expect(await api.publicShop(ID)).toEqual({ ok: true, data: null });
    expect((await createShopFrontApi(fake({ data: { id: 'bad' } }).client).publicShop(ID)).ok).toBe(false);
  });
});
