import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTrustApi } from './trust';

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

describe('trust api', () => {
  it('sends the new time as an ISO string', async () => {
    const { client, spy } = fake({});
    await createTrustApi(client).reschedule(ID, Date.UTC(2026, 11, 15, 3, 0));
    expect(spy).toHaveBeenCalledWith('rpc', 'reschedule_order', { p_order: ID, p_start: '2026-12-15T03:00:00.000Z' });
  });
  it('checks the code shape before asking the server', async () => {
    const { client, spy } = fake({});
    const api = createTrustApi(client);
    expect((await api.confirmCompletion(ID, '12')).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    await api.confirmCompletion(ID, ' 0427 ');
    expect(spy).toHaveBeenCalledWith('rpc', 'confirm_completion', { p_order: ID, p_code: '0427' });
    await api.confirmCompletion(ID);
    expect(spy).toHaveBeenCalledWith('rpc', 'confirm_completion', { p_order: ID, p_code: null });
  });
  it('maps server refusals to plain sentences', async () => {
    const r = await createTrustApi(fake({ error: { message: 'too late to reschedule' } }).client).reschedule(ID, 1);
    expect(r.ok).toBe(false);
    expect(!r.ok && r.message).not.toMatch(/too late to reschedule/);
  });
  it('reads the code and reliability', async () => {
    expect(await createTrustApi(fake({ data: { code: '0427' } }).client).completionCode(ID)).toEqual({ ok: true, data: '0427' });
    expect(await createTrustApi(fake({ data: null }).client).completionCode(ID)).toEqual({ ok: true, data: null });
    expect((await createTrustApi(fake({ data: { code: 'abcd' } }).client).completionCode(ID)).ok).toBe(false);
    const r = await createTrustApi(fake({ data: [{ vendor_id: ID, done_count: 4, strike_count: 1, score: 80 }] }).client).reliability([ID]);
    expect(r).toEqual({ ok: true, data: [{ vendorId: ID, doneCount: 4, strikeCount: 1, score: 80 }] });
    expect(await createTrustApi(fake({}).client).reliability([])).toEqual({ ok: true, data: [] });
  });
  it('falls back to the standard rules when none are readable', async () => {
    expect(await createTrustApi(fake({ data: null }).client).orderRules()).toEqual({ ok: true, data: { rescheduleWindowMinutes: 120, noShowGraceMinutes: 30, lateCancelMinutes: 120 } });
    const r = await createTrustApi(fake({ data: { reschedule_window_minutes: 60, no_show_grace_minutes: 15, late_cancel_minutes: 90 } }).client).orderRules();
    expect(r).toEqual({ ok: true, data: { rescheduleWindowMinutes: 60, noShowGraceMinutes: 15, lateCancelMinutes: 90 } });
  });
});
