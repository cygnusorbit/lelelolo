import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import { createRewardsApi } from './rewards';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (data: unknown, error: { message: string } | null = null) => {
  const spy = vi.fn();
  const done = { data, error };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = { get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }) };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc: (n: string, a?: unknown) => { spy('rpc', n, a); return Promise.resolve(done); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('rewards api', () => {
  it('reads progress and history', async () => {
    expect(await createRewardsApi(fake({ coins: 5, pending_coins: 1, xp: 2, level: 1, xp_for_next_level: 100 }).client).progress()).toEqual({ ok: true, data: { coins: 5, pendingCoins: 1, xp: 2, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] } });
    const withValue = await createRewardsApi(fake({ coins: 500, pending_coins: 0, xp: 0, level: 1, xp_for_next_level: 100, coins_value_minor: 500, currency: 'THB', badges: [{ code: 'regular', name_en: 'Regular', icon: 'star', awarded_at: '2026-12-11T00:00:00Z' }] }).client).progress();
    expect(withValue.ok && withValue.data).toMatchObject({ coinsValueMinor: 500, badges: [{ code: 'regular', nameEn: 'Regular' }] });
    const h = await createRewardsApi(fake([{ id: ID, amount: 5, xp: 0, reason: 'reward:order_done', status: 'granted', release_at: null, created_at: '2026-12-11T00:00:00Z', seen: false }]).client).history();
    expect(h.ok && h.data[0]).toMatchObject({ action: 'order_done', seen: false });
    expect((await createRewardsApi(fake([{ id: 'bad' }]).client).history()).ok).toBe(false);
  });
  it('reads the unseen rewards for the pop-up and marks them seen only when there are some', async () => {
    const { client, spy } = fake([{ id: ID, amount: 5, xp: 1, reason: 'reward:order_done' }]);
    const api = createRewardsApi(client);
    const u = await api.unseen();
    expect(u.ok && u.data[0]).toMatchObject({ amount: 5, seen: false, status: 'granted' });
    await api.markSeen([]);
    expect(spy).not.toHaveBeenCalledWith('rpc', 'mark_rewards_seen', expect.anything());
    await api.markSeen([ID]);
    expect(spy).toHaveBeenCalledWith('rpc', 'mark_rewards_seen', { p_ids: [ID] });
  });
  it('sends a vendor code and a handyman code to the right function', async () => {
    const a = fake(null);
    expect(await createRewardsApi(a.client).redeemInvite(' v1234abcd ')).toMatchObject({ ok: false });
    expect(await createRewardsApi(a.client).redeemInvite(' v1a2b3c4 ')).toEqual({ ok: true, data: { kind: 'vendor', draft: null } });
    expect(a.spy).toHaveBeenCalledWith('rpc', 'use_invite_code', { p_code: 'V1A2B3C4' });
    const b = fake({ name: 'Somchai', service: 'Plumber' });
    expect(await createRewardsApi(b.client).redeemInvite('H1A2B3C4')).toEqual({ ok: true, data: { kind: 'handyman', draft: { name: 'Somchai', service: 'Plumber' } } });
    expect(b.spy).toHaveBeenCalledWith('rpc', 'claim_handyman_invite', { p_code: 'H1A2B3C4' });
    expect((await createRewardsApi(fake(null).client).redeemInvite('nonsense')).ok).toBe(false);
  });
  it('checks the handyman form before calling the server', async () => {
    const { client, spy } = fake('H1A2B3C4');
    const api = createRewardsApi(client);
    expect((await api.inviteHandyman({ name: '', phone: '081', service: 'x' })).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    expect(await api.inviteHandyman({ name: ' Somchai ', phone: '081 234 5678', service: 'Plumber' })).toEqual({ ok: true, data: 'H1A2B3C4' });
    expect(spy).toHaveBeenCalledWith('rpc', 'invite_handyman', { p_name: 'Somchai', p_phone: '081 234 5678', p_service: 'Plumber' });
  });
  it('never sends a place with unmet demand, and passes disputes through', async () => {
    const { client, spy } = fake(null);
    const api = createRewardsApi(client);
    await api.logUnmetDemand(ID, null);
    expect(spy).toHaveBeenCalledWith('rpc', 'log_unmet_demand', { p_category: ID, p_term: null, p_lat: null, p_lng: null });
    await api.openDispute(ID, 'Not paid');
    expect(spy).toHaveBeenCalledWith('rpc', 'open_dispute', { p_order: ID, p_reason: 'Not paid' });
  });
  it('shows friendly text for database errors', async () => {
    const r = await createRewardsApi(fake(null, { message: 'this order already has an open dispute' }).client).openDispute(ID, 'x');
    expect(r.ok).toBe(false);
  });
});

describe('rewards api: tier texts in another language', () => {
  const TIER = '123e4567-e89b-12d3-a456-426614174077';
  const tierRow = { id: TIER, from_level: 5, name_en: 'Silver', benefits_en: '' };
  const clientFor = (rpcAnswers: Record<string, unknown>) => {
    const chain: Record<string, unknown> = { select: () => chain, order: () => Promise.resolve({ data: [tierRow], error: null }) };
    return { from: () => chain, rpc: (n: string) => Promise.resolve({ data: rpcAnswers[n] ?? null, error: null }) } as unknown as SupabaseClient;
  };
  it('adds the translated name to the tiers, and keeps the English tier when the language has none', async () => {
    setActiveTranslator('en', createTranslator('en'), 'vi');
    const got = await createRewardsApi(clientFor({ my_tier_texts: [{ entity_id: TIER, field: 'title', text_value: 'Bạc' }] })).tiers();
    expect(got.ok && got.data[0]!.other).toEqual({ name: 'Bạc', benefits: undefined });
    const none = await createRewardsApi(clientFor({ my_tier_texts: [] })).tiers();
    expect(none.ok && none.data[0]!.other).toBeUndefined();
    setActiveTranslator('en', createTranslator('en'));
  });
  it('asks nothing for English', async () => {
    const rpc = vi.fn(() => Promise.resolve({ data: null, error: null }));
    const chain: Record<string, unknown> = { select: () => chain, order: () => Promise.resolve({ data: [tierRow], error: null }) };
    const r = await createRewardsApi({ from: () => chain, rpc } as unknown as SupabaseClient).tiers();
    expect(r.ok).toBe(true);
    expect(rpc).not.toHaveBeenCalled();
  });
});

describe('rewards api: badge names in another language', () => {
  const BADGE = '123e4567-e89b-12d3-a456-426614174088';
  const progressRow = { coins: 0, pending_coins: 0, xp: 0, level: 1, xp_for_next_level: 100, badges: [{ code: 'regular', name_en: 'Regular', icon: 'ribbon', awarded_at: '2026-12-01T00:00:00Z' }] };
  const clientFor = (names: unknown, idsError: { message: string } | null = null) => {
    const chain: Record<string, unknown> = { select: () => Promise.resolve({ data: idsError ? null : [{ id: BADGE, code: 'regular' }], error: idsError }) };
    return { from: () => chain, rpc: (n: string) => Promise.resolve({ data: n === 'my_progress' ? progressRow : names, error: null }) } as unknown as SupabaseClient;
  };
  it('adds the translated name, and keeps the English badge when the language has none or the lookup fails', async () => {
    setActiveTranslator('en', createTranslator('en'), 'vi');
    const got = await createRewardsApi(clientFor([{ entity_id: BADGE, field: 'title', text_value: 'Khách quen' }])).progress();
    expect(got.ok && got.data.badges[0]!.other).toBe('Khách quen');
    const none = await createRewardsApi(clientFor([])).progress();
    expect(none.ok && none.data.badges[0]!.other).toBeUndefined();
    const failed = await createRewardsApi(clientFor([{ entity_id: BADGE, field: 'title', text_value: 'x' }], { message: 'down' })).progress();
    expect(failed.ok && failed.data.badges[0]!.other).toBeUndefined();
    setActiveTranslator('en', createTranslator('en'));
  });
  it('asks nothing for English', async () => {
    const rpc = vi.fn((n: string) => Promise.resolve({ data: n === 'my_progress' ? progressRow : [], error: null }));
    const r = await createRewardsApi({ from: () => { throw new Error('no lookup'); }, rpc } as unknown as SupabaseClient).progress();
    expect(r.ok).toBe(true);
    expect(rpc).toHaveBeenCalledTimes(1);
  });
  it('reads Thai like any other language', async () => {
    setActiveTranslator('th', createTranslator('th'), 'th');
    const got = await createRewardsApi(clientFor([{ entity_id: BADGE, field: 'title', text_value: 'ขาประจำ' }])).progress();
    expect(got.ok && got.data.badges[0]!.other).toBe('ขาประจำ');
    setActiveTranslator('en', createTranslator('en'));
  });
});
