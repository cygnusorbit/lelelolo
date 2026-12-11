import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { registerForPush, type NativePush } from './pushHook';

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
