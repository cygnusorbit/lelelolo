import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createChatApi } from './chat';
import { createOrdersApi } from './orders';
import { createPhoneAuth, type AuthClient } from './auth';
import { setCountrySettings } from '@lelelolo/types';

const uuid = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;

/** A stand-in for supabase-js: every query-builder call returns itself and awaiting it gives `result`. */
const fakeClient = (result: { data?: unknown; error?: { message: string } | null }, spy = vi.fn()) => {
  const chain: Record<string, unknown> = {};
  const handler = {
    get: (_t: unknown, prop: string) => {
      if (prop === 'then') return (res: (v: unknown) => void) => res({ data: result.data ?? null, error: result.error ?? null });
      return (...args: unknown[]) => { spy(prop, ...args); return new Proxy(chain, handler); };
    },
  };
  return { client: new Proxy(chain, handler) as unknown as SupabaseClient, spy };
};

const orderRow = { id: uuid(1), vendor_id: uuid(2), customer_id: uuid(3), status: 'requested', locked_price_minor: 30000, approved_extras_minor: 0, payment_method: 'cash', booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-12-10T10:00:00Z' };

describe('orders api', () => {
  it('places an order through the server function and never sends a price', async () => {
    const { client, spy } = fakeClient({ data: uuid(1) });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [{ offerId: uuid(4), quantity: 1 }], startMs: null, paymentMethod: 'cash', location: null });
    expect(r).toEqual({ ok: true, data: uuid(1) });
    expect(spy).toHaveBeenCalledWith('rpc', 'place_order', expect.objectContaining({ p_vendor: uuid(2), p_payment: 'cash' }));
    expect(JSON.stringify(spy.mock.calls)).not.toMatch(/price/i);
  });
  it('shows plain words when the slot was taken, never the raw database text', async () => {
    const { client } = fakeClient({ error: { message: 'that time slot is already booked' } });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [{ offerId: uuid(4), quantity: 1 }], startMs: Date.now() + 1e6, paymentMethod: 'cash', location: null });
    expect(r).toEqual({ ok: false, message: 'That time was just taken. Please pick another time' });
    const odd = fakeClient({ error: { message: 'FATAL: password authentication failed for user postgres' } });
    expect(await createOrdersApi(odd.client).listOrders()).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
  it('rejects an empty cart before calling the server', async () => {
    const { client, spy } = fakeClient({ data: uuid(1) });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [], startMs: null, paymentMethod: 'cash', location: null });
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('lists orders with the locked price plus approved extras', async () => {
    const { client } = fakeClient({ data: [{ ...orderRow, approved_extras_minor: 5000 }] });
    const r = await createOrdersApi(client).listOrders();
    expect(r.ok && r.data[0]?.totalMinor).toBe(35000);
  });
  it('treats an unexpected row shape as an error instead of showing garbage', async () => {
    const { client } = fakeClient({ data: [{ id: 'nope' }] });
    expect((await createOrdersApi(client).listOrders()).ok).toBe(false);
  });
  it('reports a status change that touched no rows (not allowed) instead of pretending it worked', async () => {
    const { client } = fakeClient({ data: [] });
    expect(await createOrdersApi(client).setStatus(uuid(1), 'accepted')).toEqual({ ok: false, message: 'You cannot change this order' });
  });
  it('validates extra charges before sending', async () => {
    const { client, spy } = fakeClient({});
    const api = createOrdersApi(client);
    expect((await api.proposeExtra(uuid(1), '   ', 100)).ok).toBe(false);
    expect((await api.proposeExtra(uuid(1), 'Pipe', 0)).ok).toBe(false);
    expect((await api.proposeExtra(uuid(1), 'Pipe', 12.5)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    expect((await api.proposeExtra(uuid(1), ' Pipe ', 2000)).ok).toBe(true);
    expect(spy).toHaveBeenCalledWith('insert', { order_id: uuid(1), description: 'Pipe', amount_minor: 2000 });
  });
  it('reads the vendor hours and falls back to the time zone of the Country', async () => {
    setCountrySettings({ code: 'VN', currency: 'VND', language: 'en', timeZone: 'Asia/Ho_Chi_Minh', phoneCode: '+84', dateFormat: 'dmy', distanceUnit: 'km' });
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [{ weekday: 1, start: '08:00', end: '17:00' }], franchises: null } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    setCountrySettings(null);
    expect(r.ok && r.data.timeZone).toBe('Asia/Ho_Chi_Minh');
  });
  it('uses the time zone of the franchise when the database gives one', async () => {
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [], franchises: { timezone: 'Asia/Bangkok' } } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    expect(r.ok && r.data.timeZone).toBe('Asia/Bangkok');
  });
  it('turns busy rows into time ranges', async () => {
    const { client } = fakeClient({ data: [{ start_at: '2026-12-11T03:00:00+00:00', end_at: '2026-12-11T04:00:00+00:00' }] });
    const r = await createOrdersApi(client).busySlots(uuid(2), 0, 1);
    expect(r.ok && r.data).toEqual([{ startMs: Date.UTC(2026, 11, 11, 3), endMs: Date.UTC(2026, 11, 11, 4) }]);
  });
});

describe('chat api', () => {
  it('trims, limits and sends a message as the signed-in user', async () => {
    const row = { id: uuid(5), conversation_id: uuid(6), sender_id: uuid(3), body: 'hello', created_at: '2026-12-10T10:00:00Z' };
    const { client, spy } = fakeClient({ data: row });
    const api = createChatApi(client);
    expect((await api.send(uuid(6), uuid(3), '   ')).ok).toBe(false);
    expect((await api.send(uuid(6), uuid(3), 'x'.repeat(2001))).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    const r = await api.send(uuid(6), uuid(3), '  hello  ');
    expect(r.ok && r.data.body).toBe('hello');
    expect(spy).toHaveBeenCalledWith('insert', { conversation_id: uuid(6), sender_id: uuid(3), body: 'hello' });
  });
  it('opens a conversation through the server function', async () => {
    const { client, spy } = fakeClient({ data: uuid(6) });
    expect(await createChatApi(client).openConversation(uuid(2))).toEqual({ ok: true, data: uuid(6) });
    expect(spy).toHaveBeenCalledWith('rpc', 'open_conversation', { p_vendor: uuid(2) });
  });
});

describe('sign-up role', () => {
  it('sends the role only when asked, so existing calls are unchanged', async () => {
    const c: AuthClient = { signInWithOtp: vi.fn(async () => ({ error: null })), verifyOtp: vi.fn(async () => ({ error: null })), signOut: vi.fn(async () => ({ error: null })) };
    await createPhoneAuth(c).sendCode('+66812345678');
    expect(c.signInWithOtp).toHaveBeenLastCalledWith({ phone: '+66812345678' });
    await createPhoneAuth(c).sendCode('+66812345678', 'vendor');
    expect(c.signInWithOtp).toHaveBeenLastCalledWith({ phone: '+66812345678', options: { data: { role: 'vendor' } } });
  });
});
