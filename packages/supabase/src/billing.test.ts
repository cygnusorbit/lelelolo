import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createBillingApi } from './billing';

const row = { can_buy: true, pro: false, everyone_pro: false, pro_until: null, price_minor: 29900, currency: 'THB', status: null, cancel_at_period_end: false, has_subscription: false };
const client = (over: { rpc?: unknown; invoke?: { data?: unknown; error?: unknown } }) => {
  const invoke = vi.fn(async () => over.invoke ?? { data: null, error: null });
  return { c: { rpc: async () => ({ data: over.rpc ?? null, error: null }), functions: { invoke } } as unknown as SupabaseClient, invoke };
};

describe('billing api', () => {
  it('reads my plan, and fails on an odd answer', async () => {
    expect(await createBillingApi(client({ rpc: row }).c).mine()).toMatchObject({ ok: true, data: { canBuy: true, priceMinor: 29900 } });
    expect((await createBillingApi(client({ rpc: { nope: 1 } }).c).mine()).ok).toBe(false);
  });
  it('asks the function for a Stripe page and returns the address', async () => {
    const { c, invoke } = client({ invoke: { data: { url: 'https://checkout.stripe.com/c/pay/abc' } } });
    expect(await createBillingApi(c).startPro()).toEqual({ ok: true, data: 'https://checkout.stripe.com/c/pay/abc' });
    expect(invoke).toHaveBeenLastCalledWith('billing-checkout', { body: { mode: 'checkout' } });
    await createBillingApi(c).managePlan();
    expect(invoke).toHaveBeenLastCalledWith('billing-checkout', { body: { mode: 'portal' } });
  });
  it('refuses an address that is not https', async () => {
    expect((await createBillingApi(client({ invoke: { data: { url: 'http://evil.example' } } }).c).startPro()).ok).toBe(false);
    expect((await createBillingApi(client({ invoke: { data: { url: 'javascript:alert(1)' } } }).c).startPro()).ok).toBe(false);
  });
  it('turns a function refusal into plain words', async () => {
    const error = { context: { json: async () => ({ error: 'Pro is not for sale right now' }) } };
    const r = await createBillingApi(client({ invoke: { error } }).c).startPro();
    expect(r.ok).toBe(false);
    expect(r.ok === false && r.message).not.toContain('not for sale');
  });
});
