import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPushApi, type PushModule } from './push';

const TOKEN = 'ExponentPushToken[abc]';
const ctx = { app: 'customer', platform: 'ios', projectId: 'p1', isPhysicalDevice: true } as const;
const mod = (over: Partial<PushModule> = {}): PushModule => ({
  getPermissionsAsync: async () => ({ status: 'undetermined' }),
  requestPermissionsAsync: async () => ({ status: 'granted' }),
  getExpoPushTokenAsync: async () => ({ data: TOKEN }),
  ...over,
});
const client = (error: { message: string } | null = null) => {
  const rpc = vi.fn(async () => ({ data: null, error }));
  return { client: { rpc } as unknown as SupabaseClient, rpc };
};

describe('push api', () => {
  it('asks permission, gets the token and saves it through the server function', async () => {
    const { client: c, rpc } = client();
    const r = await createPushApi(c, mod()).register(ctx);
    expect(r).toEqual({ ok: true, data: TOKEN });
    expect(rpc).toHaveBeenCalledWith('register_push_token', { p_token: TOKEN, p_platform: 'ios', p_app: 'customer' });
  });
  it('does nothing on a simulator or when the person says no, and never calls the server', async () => {
    const { client: c, rpc } = client();
    expect(await createPushApi(c, mod()).register({ ...ctx, isPhysicalDevice: false })).toEqual({ ok: true, data: null });
    expect(await createPushApi(c, mod({ requestPermissionsAsync: async () => ({ status: 'denied' }) })).register(ctx)).toEqual({ ok: true, data: null });
    expect(rpc).not.toHaveBeenCalled();
  });
  it('reports a missing project id and failures in plain words', async () => {
    const { client: c } = client();
    expect((await createPushApi(c, mod()).register({ ...ctx, projectId: null })).ok).toBe(false);
    expect((await createPushApi(c, mod({ getExpoPushTokenAsync: async () => { throw new Error('x'); } })).register(ctx)).ok).toBe(false);
    const bad = client({ message: 'not an Expo push token' });
    expect((await createPushApi(bad.client, mod()).register(ctx)).ok).toBe(false);
  });
  it('unregisters by token', async () => {
    const { client: c, rpc } = client();
    expect((await createPushApi(c, mod()).unregister(TOKEN)).ok).toBe(true);
    expect(rpc).toHaveBeenCalledWith('unregister_push_token', { p_token: TOKEN });
  });
});
