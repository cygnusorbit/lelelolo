import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createAlertsApi } from './alerts';
import { createShopFrontApi } from './shopfront';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fromClient = (data: unknown, error: { message: string } | null = null) => ({
  from: () => ({ select: () => ({ order: () => Promise.resolve({ data, error }), then: (f: (v: unknown) => unknown) => Promise.resolve({ data, error }).then(f) }) }),
}) as unknown as SupabaseClient;
const rpcClient = (error: { message: string } | null = null) => {
  const spy = vi.fn();
  return { client: { rpc: (n: string, a?: unknown) => { spy(n, a); return Promise.resolve({ data: null, error }); } } as unknown as SupabaseClient, spy };
};

describe('place alerts api', () => {
  it('lists my alerts', async () => {
    const r = await createAlertsApi(fromClient([{ id: ID, place_id: ID, category_id: ID, radius_m: 3000 }])).placeAlerts();
    expect(r).toEqual({ ok: true, data: [{ id: ID, placeId: ID, categoryId: ID, radiusM: 3000 }] });
  });
  it('fails on an odd answer', async () => {
    expect((await createAlertsApi(fromClient([{ nope: 1 }])).placeAlerts()).ok).toBe(false);
  });
  it('switches an alert on or off with the distance in metres', async () => {
    const { client, spy } = rpcClient();
    const api = createAlertsApi(client);
    expect((await api.setPlaceAlert(ID, ID, 5000, true)).ok).toBe(true);
    expect(spy).toHaveBeenLastCalledWith('set_place_alert', { p_place: ID, p_category: ID, p_radius: 5000, p_on: true });
    await api.setPlaceAlert(ID, ID, 5000, false);
    expect(spy).toHaveBeenLastCalledWith('set_place_alert', { p_place: ID, p_category: ID, p_radius: 5000, p_on: false });
  });
  it('turns a database error into a failed result', async () => {
    expect((await createAlertsApi(rpcClient({ message: 'you can have up to 10 place alerts' }).client).setPlaceAlert(ID, ID, 3000, true)).ok).toBe(false);
  });
});

describe('favourite alerts api', () => {
  it('sends the three switches', async () => {
    const { client, spy } = rpcClient();
    await createShopFrontApi(client).setFavouriteAlerts(ID, { online: true, offer: false, coupon: true });
    expect(spy).toHaveBeenCalledWith('set_favourite_alerts', { p_vendor: ID, p_online: true, p_offer: false, p_coupon: true });
  });
});
