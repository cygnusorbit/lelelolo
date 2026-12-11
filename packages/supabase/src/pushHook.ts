import { useEffect } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPhoneAuth, type AuthResult } from './auth';
import { createPushApi, pickPushLocale, type PushApp, type PushLocale, type PushModule } from './push';

/** What an app hands over once its build has the notification modules. Null means this build does not have them yet. */
export type NativePush = { push: PushModule; platform: 'ios' | 'android'; projectId: string | null; isPhysicalDevice: boolean; locale?: PushLocale };
export type LoadNativePush = () => Promise<NativePush | null>;

/** The phone's own language, read from the JavaScript runtime. Falls back to English when the runtime cannot say. */
const phoneLocale = (): PushLocale => {
  try { return pickPushLocale(Intl.DateTimeFormat().resolvedOptions().locale); } catch { return 'en'; }
};

/** Gets this phone's push token and saves it for the signed-in person. Problems are logged in plain words, never thrown at the screen. */
export const registerForPush = async (client: SupabaseClient, app: PushApp, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn): Promise<string | null> => {
  const native = await loadNative();
  if (!native) return null;
  const result = await createPushApi(client, native.push).register({ app, platform: native.platform, projectId: native.projectId, isPhysicalDevice: native.isPhysicalDevice, locale: native.locale ?? phoneLocale() });
  if (!result.ok) {
    warn('[push]', result.message);
    return null;
  }
  return result.data;
};

/** Removes this phone's token from the signed-in account. It never asks for permission: no permission means no token was saved. */
export const unregisterForPush = async (client: SupabaseClient, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn): Promise<void> => {
  const native = await loadNative();
  if (!native || !native.isPhysicalDevice || !native.projectId) return;
  if ((await native.push.getPermissionsAsync()).status !== 'granted') return;
  const token = (await native.push.getExpoPushTokenAsync({ projectId: native.projectId })).data;
  const result = await createPushApi(client, native.push).unregister(token);
  if (!result.ok) warn('[push]', result.message);
};

export const UNREGISTER_WAIT_MS = 5000;

/**
 * Sign out. The token is removed first, while the person is still signed in (the database only lets the owner remove it).
 * A slow network or a failure there is logged and never keeps someone signed in: sign-out waits at most UNREGISTER_WAIT_MS for it.
 */
export const signOutWithPush = async (client: SupabaseClient, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn, waitMs: number = UNREGISTER_WAIT_MS): Promise<AuthResult> => {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const limit = new Promise<void>((resolve) => { timer = setTimeout(resolve, waitMs); });
  try {
    await Promise.race([unregisterForPush(client, loadNative, warn), limit]);
  } catch (error) {
    warn('[push] could not remove this phone before sign-out', error);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
  return createPhoneAuth(client.auth).signOut();
};

/** Call once inside the sign-in provider. Registers after sign-in; does nothing while signed out. */
export const usePushRegistration = (client: SupabaseClient | null, userId: string | null, app: PushApp, loadNative: LoadNativePush): void => {
  useEffect(() => {
    if (!client || !userId) return;
    registerForPush(client, app, loadNative).catch((error: unknown) => console.warn('[push] registration failed', error));
  }, [client, userId, app, loadNative]);
};
