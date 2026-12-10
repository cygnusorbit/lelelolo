import type { SupabaseClient } from '@supabase/supabase-js';
import { failed, ok, type ApiResult } from './result';

/** The part of expo-notifications this code uses. The apps pass the real module; tests pass a stand-in. */
export type PushModule = {
  getPermissionsAsync: () => Promise<{ status: string }>;
  requestPermissionsAsync: () => Promise<{ status: string }>;
  getExpoPushTokenAsync: (options: { projectId: string }) => Promise<{ data: string }>;
};
export type PushApp = 'customer' | 'vendor';
export type PushContext = { app: PushApp; platform: 'ios' | 'android'; projectId: string | null; isPhysicalDevice: boolean };

/** Asks for permission (only if not yet decided), gets this phone's Expo token and saves it for the signed-in person. */
export const createPushApi = (client: SupabaseClient, push: PushModule) => ({
  async register(ctx: PushContext): Promise<ApiResult<string | null>> {
    if (!ctx.isPhysicalDevice) return ok(null); // simulators cannot receive push
    if (!ctx.projectId) return { ok: false, message: 'Notifications are not set up for this build yet' };
    let status: string;
    try {
      status = (await push.getPermissionsAsync()).status;
      if (status !== 'granted') status = (await push.requestPermissionsAsync()).status;
    } catch { return { ok: false, message: 'Could not ask for notification permission' }; }
    if (status !== 'granted') return ok(null); // the person said no: not an error
    let token: string;
    try { token = (await push.getExpoPushTokenAsync({ projectId: ctx.projectId })).data; } catch { return { ok: false, message: 'Could not get a notification token. Check your connection' }; }
    const { error } = await client.rpc('register_push_token', { p_token: token, p_platform: ctx.platform, p_app: ctx.app });
    if (error) return failed(error);
    return ok(token);
  },
  /** Call on sign-out so the next person on this phone does not get the previous person's notifications. */
  async unregister(token: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('unregister_push_token', { p_token: token });
    return error ? failed(error) : ok(null);
  },
});
