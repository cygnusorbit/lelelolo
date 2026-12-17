import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createAccountApi } from './account';

const USER = '00000000-0000-4000-8000-000000000001';
const fake = (data: unknown, error: { message: string } | null = null) => {
  const rpc = vi.fn(async () => ({ data, error }));
  const chain = { select: () => chain, eq: () => chain, order: async () => ({ data, error }), maybeSingle: async () => ({ data, error }) };
  const client = { rpc, from: vi.fn(() => chain) } as unknown as SupabaseClient;
  return { client, rpc };
};

describe('account api', () => {
  it('reads the profile and sends empty fields as "clear"', async () => {
    const { client, rpc } = fake({ display_name: 'Somchai', phone: '+66812345678', email: null, preferred_payment: 'cash', avatar_path: null });
    const api = createAccountApi(client, () => USER);
    expect(await api.profile()).toEqual({ ok: true, data: { name: 'Somchai', phone: '+66812345678', email: null, preferredPayment: 'cash', avatarPath: null } });
    await api.updateProfile({ name: '  ', email: ' a@b.co ', preferredPayment: null });
    expect(rpc).toHaveBeenCalledWith('update_my_profile', { p_name: null, p_email: 'a@b.co', p_preferred_payment: null });
  });
  it('refuses a malformed place list and never sends a place without a location', async () => {
    const { client, rpc } = fake([{ id: 'x' }]);
    const api = createAccountApi(client, () => USER);
    expect((await api.places()).ok).toBe(false);
    expect((await api.savePlace({ id: null, kind: 'home', label: 'Home', address: '', note: '', location: null })).ok).toBe(false);
    expect(rpc).not.toHaveBeenCalled();
  });
  it('sends SOS with or without a location and turns refusals into plain words', async () => {
    const { client, rpc } = fake('00000000-0000-4000-8000-0000000000aa');
    const api = createAccountApi(client, () => USER);
    expect((await api.raiseSos(null, null)).ok).toBe(true);
    expect(rpc).toHaveBeenCalledWith('raise_sos', { p_order: null, p_lat: null, p_lng: null });
    const bad = await createAccountApi(fake(null, { message: 'phone number looks wrong' }).client, () => USER).saveContact(null, 'Mum', 'x');
    expect(bad.ok).toBe(false);
  });
});
