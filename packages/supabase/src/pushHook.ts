import { useEffect } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPushApi, type PushApp, type PushModule } from './push';

/** What an app hands over once its build has the notification modules. Null means this build does not have them yet. */
export type NativePush = { push: PushModule; platform: 'ios' | 'android'; projectId: string | null; isPhysicalDevice: boolean };
export type LoadNativePush = () => Promise<NativePush | null>;

/** Gets this phone's push token and saves it for the signed-in person. Problems are logged in plain words, never thrown at the screen. */
export const registerForPush = async (client: SupabaseClient, app: PushApp, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn): Promise<string | null> => {
  const native = await loadNative();
  if (!native) return null;
  const result = await createPushApi(client, native.push).register({ app, platform: native.platform, projectId: native.projectId, isPhysicalDevice: native.isPhysicalDevice });
  if (!result.ok) {
    warn('[push]', result.message);
    return null;
  }
  return result.data;
};

/** Call once inside the sign-in provider. Registers after sign-in; does nothing while signed out. */
export const usePushRegistration = (client: SupabaseClient | null, userId: string | null, app: PushApp, loadNative: LoadNativePush): void => {
  useEffect(() => {
    if (!client || !userId) return;
    registerForPush(client, app, loadNative).catch((error: unknown) => console.warn('[push] registration failed', error));
  }, [client, userId, app, loadNative]);
};
