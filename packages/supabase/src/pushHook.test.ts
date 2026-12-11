import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { registerForPush, signOutEverywhere, signOutWithPush, unregisterForPush, type NativePush } from './pushHook';

const TOKEN = 'ExponentPushToken[abc]';
const native = (over: Partial<NativePush> = {}): NativePush => ({
  push: { getPermissionsAsync: async () => ({ status: 'granted' }), requestPermissionsAsync: async () => ({ status: 'granted' }), getExpoPushTokenAsync: async () => ({ data: TOKEN }) },
  platform: 'android', projectId: 'p1', isPhysicalDevice: true, locale: 'en', ...over,
});
const client = (error: { message: string } | null = null) => {
  const rpc = vi.fn(async () => ({ data: null, error }));
  return { c: { rpc } as unknown as SupabaseClient, rpc };
};

describe('registerForPush', () => {
  it('saves the token for the right app and platform', async () => {
    const { c, rpc } = client();
    expect(await registerForPush(c, 'vendor', async () => native())).toBe(TOKEN);
    expect(rpc).toHaveBeenCalledWith('register_push_token', { p_token: TOKEN, p_platform: 'android', p_app: 'vendor', p_locale: 'en' });
  });
  it('sends Thai when the phone is Thai', async () => {
    const { c, rpc } = client();
    await registerForPush(c, 'customer', async () => native({ locale: 'th' }));
    expect(rpc).toHaveBeenCalledWith('register_push_token', { p_token: TOKEN, p_platform: 'android', p_app: 'customer', p_locale: 'th' });
  });
  it('does nothing, and does not warn, when this build has no notification modules', async () => {
    const { c, rpc } = client();
    const warn = vi.fn();
    expect(await registerForPush(c, 'customer', async () => null, warn)).toBeNull();
    expect(rpc).not.toHaveBeenCalled();
    expect(warn).not.toHaveBeenCalled();
  });
  it('logs a plain-words warning when it cannot get a token, and returns null', async () => {
    const { c } = client();
    const warn = vi.fn();
    const bad = native({ projectId: null });
    expect(await registerForPush(c, 'customer', async () => bad, warn)).toBeNull();
    expect(warn).toHaveBeenCalledWith('[push]', 'Notifications are not set up for this build yet');
  });
});

const authClient = (calls: string[], signOutError: { message: string } | null = null, rpcError: { message: string } | null = null) => ({
  rpc: vi.fn(async (name: string) => { calls.push(name); return { data: null, error: rpcError }; }),
  auth: { signInWithOtp: vi.fn(), verifyOtp: vi.fn(), signOut: vi.fn(async () => { calls.push('signOut'); return { error: signOutError }; }) },
}) as unknown as SupabaseClient;

describe('unregisterForPush', () => {
  it('removes this phone\'s token', async () => {
    const calls: string[] = [];
    const c = authClient(calls);
    await unregisterForPush(c, async () => native());
    expect(c.rpc).toHaveBeenCalledWith('unregister_push_token', { p_token: TOKEN });
  });
  it('does nothing without the modules, on a simulator, or when notifications were never allowed', async () => {
    const calls: string[] = [];
    const c = authClient(calls);
    await unregisterForPush(c, async () => null);
    await unregisterForPush(c, async () => native({ isPhysicalDevice: false }));
    await unregisterForPush(c, async () => native({ push: { ...native().push, getPermissionsAsync: async () => ({ status: 'denied' }) } }));
    expect(calls).toEqual([]);
  });
  it('never asks the person for permission', async () => {
    const request = vi.fn(async () => ({ status: 'granted' }));
    await unregisterForPush(authClient([]), async () => native({ push: { ...native().push, getPermissionsAsync: async () => ({ status: 'undetermined' }), requestPermissionsAsync: request } }));
    expect(request).not.toHaveBeenCalled();
  });
});

describe('signOutWithPush', () => {
  it('removes the token first and signs out second', async () => {
    const calls: string[] = [];
    expect(await signOutWithPush(authClient(calls), async () => native())).toEqual({ ok: true });
    expect(calls).toEqual(['unregister_push_token', 'signOut']);
  });
  it('still signs out when removing the token fails or throws', async () => {
    const warn = vi.fn();
    const a: string[] = [];
    expect(await signOutWithPush(authClient(a, null, { message: 'down' }), async () => native(), warn)).toEqual({ ok: true });
    expect(a).toContain('signOut');
    const b: string[] = [];
    expect(await signOutWithPush(authClient(b), async () => { throw new Error('boom'); }, warn)).toEqual({ ok: true });
    expect(b).toEqual(['signOut']);
    expect(warn).toHaveBeenCalled();
  });
  it('does not wait longer than the limit for a stuck network call', async () => {
    const calls: string[] = [];
    const stuck = async (): Promise<NativePush | null> => new Promise(() => undefined);
    expect(await signOutWithPush(authClient(calls), stuck, vi.fn(), 20)).toEqual({ ok: true });
    expect(calls).toEqual(['signOut']);
  });
  it('ends only this phone\'s session; "everywhere" removes every token and ends every session', async () => {
    const c = authClient([]);
    await signOutWithPush(c, async () => null);
    expect(c.auth.signOut).toHaveBeenLastCalledWith({ scope: 'local' });
    const calls: string[] = [];
    const all = authClient(calls);
    expect(await signOutEverywhere(all)).toEqual({ ok: true });
    expect(calls).toEqual(['remove_all_my_push_tokens', 'signOut']);
    expect(all.auth.signOut).toHaveBeenLastCalledWith({ scope: 'global' });
  });
  it('reports a sign-out failure in plain words', async () => {
    const r = await signOutWithPush(authClient([], { message: 'network' }), async () => null);
    expect(r).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
});
