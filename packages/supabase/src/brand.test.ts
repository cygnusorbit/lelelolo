import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createAccountApi } from './account';

const make = (res: { data?: unknown; error?: { message: string } | null }) => {
  const rpc = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  const getPublicUrl = vi.fn((path: string) => ({ data: { publicUrl: `https://x.test/storage/v1/object/public/franchise-logos/${path}` } }));
  const from = vi.fn(() => ({ getPublicUrl }));
  return { api: createAccountApi({ rpc, storage: { from } } as unknown as SupabaseClient, () => 'u1'), rpc, from };
};

describe('brand', () => {
  it('returns the brand with a public logo link', async () => {
    const { api, from } = make({ data: [{ franchise_id: 'f1', display_name: 'Home Pros', logo_path: 'f1/logo.png', line_handle: 'homepros' }] });
    expect(await api.brand()).toEqual({ ok: true, data: { franchiseId: 'f1', displayName: 'Home Pros', logoPath: 'f1/logo.png', lineHandle: 'homepros', logoUrl: 'https://x.test/storage/v1/object/public/franchise-logos/f1/logo.png' } });
    expect(from).toHaveBeenCalledWith('franchise-logos');
  });
  it('returns null for a Standard franchise and no logo link without a logo', async () => {
    expect(await make({ data: [] }).api.brand()).toEqual({ ok: true, data: null });
    expect(await make({ data: [{ franchise_id: 'f1', display_name: null, logo_path: null, line_handle: null }] }).api.brand()).toMatchObject({ ok: true, data: { logoUrl: null } });
  });
  it('fails plainly on an error or a wrong shape', async () => {
    expect((await make({ error: { message: 'JWT expired' } }).api.brand()).ok).toBe(false);
    expect((await make({ data: [{ franchise_id: 5 }] }).api.brand()).ok).toBe(false);
  });
});

describe('routeMe', () => {
  it('sends the position rounded to two decimals', async () => {
    const { api, rpc } = make({ data: { changed: true, blocked: false, outside: false, franchise_id: 'f2' } });
    expect(await api.routeMe({ lat: 13.756331, lng: 100.501762 })).toEqual({ ok: true, data: { changed: true, blocked: false, outside: false, franchise_id: 'f2' } });
    expect(rpc).toHaveBeenCalledWith('route_me', { p_lat: 13.76, p_lng: 100.5 });
  });
  it('fails plainly on an error or a wrong reply', async () => {
    expect((await make({ error: { message: 'sign in first' } }).api.routeMe({ lat: 1, lng: 2 })).ok).toBe(false);
    expect((await make({ data: { changed: 'yes' } }).api.routeMe({ lat: 1, lng: 2 })).ok).toBe(false);
  });
});
