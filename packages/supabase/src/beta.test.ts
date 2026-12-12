import { describe, expect, it } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createBetaApi } from './beta';

const rpc = (data: unknown, error: { message: string } | null = null) => ({ rpc: () => Promise.resolve({ data, error }) }) as unknown as SupabaseClient;
const vendorRow = (data: unknown) => ({ from: () => ({ select: () => ({ eq: () => ({ maybeSingle: () => Promise.resolve({ data, error: null }) }) }) }) }) as unknown as SupabaseClient;

describe('beta api', () => {
  it('reads the beta answer', async () => {
    const r = await createBetaApi(rpc({ open: true, ends_on: null, reward: 'x' }), () => null).info();
    expect(r).toEqual({ ok: true, data: { open: true, endsOn: null, reward: 'x' } });
  });
  it('fails on an odd answer', async () => {
    expect((await createBetaApi(rpc({ nope: 1 }), () => null).info()).ok).toBe(false);
  });
  it('knows a Founding vendor, and is false for everyone else', async () => {
    expect(await createBetaApi(vendorRow({ founding_at: '2026-12-01T00:00:00Z' }), () => 'u1').amFounding()).toEqual({ ok: true, data: true });
    expect(await createBetaApi(vendorRow({ founding_at: null }), () => 'u1').amFounding()).toEqual({ ok: true, data: false });
    expect(await createBetaApi(vendorRow(null), () => 'u1').amFounding()).toEqual({ ok: true, data: false });
    expect(await createBetaApi(vendorRow(null), () => null).amFounding()).toEqual({ ok: true, data: false });
  });
});
