import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createEarningsApi } from './earnings';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const rpcClient = (data: unknown, error: { message: string } | null = null) => {
  const spy = vi.fn();
  const client = { rpc: (n: string, a?: unknown) => { spy(n, a); return Promise.resolve({ data, error }); } } as unknown as SupabaseClient;
  return { client, spy };
};
const t = { jobs: 1, amounts: [{ currency: 'THB', amount_minor: 100 }] };

describe('earnings api', () => {
  it('asks for the days and reads the numbers', async () => {
    const { client, spy } = rpcClient({ today: t, week: t, month: t, total: t, cancelled_month: 0, currency: 'THB', pro: true, visits_month: 3, days: [], best_sellers: [] });
    const r = await createEarningsApi(client).earnings(7);
    expect(spy).toHaveBeenCalledWith('my_earnings', { p_days: 7 });
    expect(r.ok && r.data.visits_month).toBe(3);
  });
  it('turns an odd answer or an error into a failed result', async () => {
    expect((await createEarningsApi(rpcClient({ nope: 1 }).client).earnings()).ok).toBe(false);
    expect((await createEarningsApi(rpcClient(null, { message: 'this is a Pro feature' }).client).customers()).ok).toBe(false);
  });
  it('reads customers and sends reminders', async () => {
    const row = { customer_id: ID, name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 900 }], last_order_at: '2026-01-01T00:00:00Z', last_reminder_at: null, can_remind: true };
    const { client, spy } = rpcClient([row]);
    const api = createEarningsApi(client);
    expect(await api.customers()).toMatchObject({ ok: true, data: [{ id: ID, name: 'Ann', canRemind: true }] });
    await api.remind(ID);
    expect(spy).toHaveBeenLastCalledWith('send_rebook_reminder', { p_customer: ID });
  });
  it('never throws or fails a page because of a visit', async () => {
    const { client, spy } = rpcClient(null, { message: 'x' });
    await expect(createEarningsApi(client).recordVisit(ID)).resolves.toBeUndefined();
    expect(spy).toHaveBeenCalledWith('record_shop_visit', { p_vendor: ID });
  });
  it('reads the plan, the colour and the boost list', async () => {
    const api = (d: unknown, e: { message: string } | null = null) => createEarningsApi(rpcClient(d, e).client);
    expect(await api({ pro: true, everyone_pro: false, pro_until: null, theme_color: '#e11d48', palette: ['#e11d48'] }).myPro()).toMatchObject({ ok: true, data: { pro: true, themeColor: '#e11d48' } });
    expect(await api('#e11d48').shopTheme(ID)).toBe('#e11d48');
    expect(await api(null).shopTheme(ID)).toBeNull();
    expect(await api(null, { message: 'x' }).shopTheme(ID)).toBeNull();
    expect(await api({ percent: 20, vendor_ids: [ID] }).searchBoost()).toEqual({ percent: 20, ids: [ID] });
    expect(await api({ bad: 1 }).searchBoost()).toEqual({ percent: 0, ids: [] });
    const { client, spy } = rpcClient(null);
    await createEarningsApi(client).setTheme(null);
    expect(spy).toHaveBeenCalledWith('set_shop_theme', { p_color: null });
  });
});
