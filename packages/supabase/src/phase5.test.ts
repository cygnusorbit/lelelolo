import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPhotosApi, MAX_PHOTO_BYTES } from './photos';
import { createRequestsApi } from './requests';
import { createTrackingApi } from './tracking';

const ID = '123e4567-e89b-12d3-a456-426614174001';
type Res = { data?: unknown; error?: { message: string } | null };

/** Client stand-in: rpc and table calls resolve to the queued result; storage is a spy. */
const fake = (res: Res, storage: Record<string, unknown> = {}) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop === 'then') return (r: (v: unknown) => void) => r(done);
      return (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); };
    },
  };
  const base = new Proxy(chain, handler) as unknown as Record<string, unknown>;
  const rpc = (name: string, args: unknown) => { spy('rpc', name, args); return Promise.resolve(done); };
  const client = { ...base, from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc, storage: { from: () => storage }, channel: vi.fn(), removeChannel: vi.fn() } as unknown as SupabaseClient;
  return { client, spy };
};

describe('requests api', () => {
  it('rejects an invalid answer before calling the server', async () => {
    const { client, spy } = fake({ data: ID });
    const r = await createRequestsApi(client).respond(ID, -5, 10);
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('sends a valid answer to respond_to_request', async () => {
    const { client, spy } = fake({ data: ID });
    const r = await createRequestsApi(client).respond(ID, 35000, 15);
    expect(r).toEqual({ ok: true, data: ID });
    expect(spy).toHaveBeenCalledWith('rpc', 'respond_to_request', { p_request: ID, p_price_minor: 35000, p_eta_minutes: 15 });
  });
  it('turns a server error into a friendly message', async () => {
    const { client } = fake({ error: { message: 'request is no longer open' } });
    const r = await createRequestsApi(client).chooseOffer(ID);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.message.length).toBeGreaterThan(0);
  });
  it('treats an unexpected offers payload as an error, not as an empty list', async () => {
    const { client } = fake({ data: [{ nonsense: true }] });
    expect((await createRequestsApi(client).offersFor(ID)).ok).toBe(false);
  });
  it('lists nothing when there are no offers', async () => {
    const { client } = fake({ data: [] });
    expect(await createRequestsApi(client).offersFor(ID)).toEqual({ ok: true, data: [] });
  });
  it('lists only my requests, newest first, and turns rows into views', async () => {
    const row = { id: ID, category_id: ID, note: 'Leaking tap', budget_minor: 50000, payment_method: 'cash', status: 'open', order_id: null, created_at: '2026-12-11T01:00:00Z', expires_at: '2026-12-11T01:10:00Z' };
    const { client, spy } = fake({ data: [row] });
    const r = await createRequestsApi(client).listMyRequests(ID);
    expect(r.ok && r.data[0]).toMatchObject({ id: ID, note: 'Leaking tap', budgetMinor: 50000, status: 'open' });
    expect(spy).toHaveBeenCalledWith('eq', 'customer_id', ID);
    expect(spy).toHaveBeenCalledWith('order', 'created_at', { ascending: false });
  });
  it('treats an unexpected requests payload as an error, not as an empty list', async () => {
    const { client } = fake({ data: [{ nonsense: true }] });
    expect((await createRequestsApi(client).listMyRequests(ID)).ok).toBe(false);
  });
});

describe('photos api', () => {
  const bucket = (uploadError: unknown = null) => ({ upload: vi.fn().mockResolvedValue({ error: uploadError }), remove: vi.fn().mockResolvedValue({}) });
  it('refuses an empty or oversized photo without uploading', async () => {
    const b = bucket();
    const { client } = fake({}, b);
    expect((await createPhotosApi(client, async () => new ArrayBuffer(0)).uploadChatPhoto(ID, 'x')).ok).toBe(false);
    expect((await createPhotosApi(client, async () => new ArrayBuffer(MAX_PHOTO_BYTES + 1)).uploadChatPhoto(ID, 'x')).ok).toBe(false);
    expect(b.upload).not.toHaveBeenCalled();
  });
  it('uploads under the conversation folder', async () => {
    const b = bucket();
    const { client } = fake({}, b);
    const r = await createPhotosApi(client, async () => new ArrayBuffer(10)).uploadChatPhoto(ID, 'x');
    expect(r.ok && r.data.startsWith(`${ID}/`)).toBe(true);
  });
  it('removes the file again when the server refuses to record an order photo', async () => {
    const b = bucket();
    const { client } = fake({ error: { message: 'photos can be added once the provider has arrived' } }, b);
    const r = await createPhotosApi(client, async () => new ArrayBuffer(10)).uploadOrderPhoto(ID, 'proof', 'x', null);
    expect(r.ok).toBe(false);
    expect(b.remove).toHaveBeenCalledTimes(1);
  });
  it('hands over a pickup with the photo and the code, and removes the photo again when the code is wrong', async () => {
    const good = bucket(); const done = fake({ data: null, error: null }, good);
    expect((await createPhotosApi(done.client, async () => new ArrayBuffer(10)).handOver(ID, 'x', ' ')).ok).toBe(true);
    expect(done.spy).toHaveBeenCalledWith('rpc', 'store_hand_over', expect.objectContaining({ p_order: ID, p_code: null, p_photo: expect.stringMatching(`^${ID}/`) }));
    const bad = bucket();
    const r = await createPhotosApi(fake({ error: { message: 'wrong code' } }, bad).client, async () => new ArrayBuffer(10)).handOver(ID, 'x', '1234');
    expect(r.ok).toBe(false);
    expect(good.remove).not.toHaveBeenCalled();
    expect(bad.remove).toHaveBeenCalledTimes(1);
  });
  it('reports a readable message when the file cannot be read', async () => {
    const { client } = fake({}, bucket());
    const r = await createPhotosApi(client, async () => { throw new Error('nope'); }).uploadChatPhoto(ID, 'x');
    expect(r.ok).toBe(false);
  });
});

describe('tracking api', () => {
  it('refuses impossible coordinates', async () => {
    const { client, spy } = fake({});
    expect((await createTrackingApi(client).pushLocation(ID, 120, 0)).ok).toBe(false);
    expect((await createTrackingApi(client).pushLocation(ID, Number.NaN, 0)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('returns null when no location is shared, and the position when there is one', async () => {
    expect(await createTrackingApi(fake({ data: null }).client).getLocation(ID)).toEqual({ ok: true, data: null });
    const r = await createTrackingApi(fake({ data: { lat: 13.7, lng: 100.5, updated_at: '2026-12-10T08:00:00Z' } }).client).getLocation(ID);
    expect(r).toEqual({ ok: true, data: { lat: 13.7, lng: 100.5, updatedAtMs: Date.parse('2026-12-10T08:00:00Z') } });
  });
});
