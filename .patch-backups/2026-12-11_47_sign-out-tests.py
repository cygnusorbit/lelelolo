"""Tests for unregisterForPush and signOutWithPush (token removed first, never blocks sign-out).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_47_sign-out-tests.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("sign-out-tests")
f = "packages/supabase/src/pushHook.test.ts"
p.replace_once(f, "import { registerForPush, type NativePush } from './pushHook';", "import { registerForPush, signOutWithPush, unregisterForPush, type NativePush } from './pushHook';")
tail = "    expect(warn).toHaveBeenCalledWith('[push]', 'Notifications are not set up for this build yet');\n  });\n});\n"
p.replace_once(f, tail, tail + """
const authClient = (calls: string[], signOutError: { message: string } | null = null, rpcError: { message: string } | null = null) => ({
  rpc: vi.fn(async (name: string) => { calls.push(name); return { data: null, error: rpcError }; }),
  auth: { signInWithOtp: vi.fn(), verifyOtp: vi.fn(), signOut: vi.fn(async () => { calls.push('signOut'); return { error: signOutError }; }) },
}) as unknown as SupabaseClient;

describe('unregisterForPush', () => {
  it('removes this phone\\'s token', async () => {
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
  it('reports a sign-out failure in plain words', async () => {
    const r = await signOutWithPush(authClient([], { message: 'network' }), async () => null);
    expect(r).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
});
""")
p.apply()
