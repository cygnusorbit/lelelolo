import { useCallback, useMemo } from 'react';
import { Platform } from 'react-native';
import { useRouter } from 'expo-router';
import { useLocale, type Locale } from '@lelelolo/i18n';
import { signOutEverywhere, signOutWithPush, usePushRegistration, usePushTap, type AuthResult, type NativePush, type PushTapModule } from '@lelelolo/supabase';
import { useAuth } from './session';

/** Loads the notification modules only when this build includes them. A build without them returns null and push stays off. */
const loadNativePush = async (locale: Locale): Promise<NativePush | null> => {
  try {
    const [Notifications, Device, Constants] = await Promise.all([import('expo-notifications'), import('expo-device'), import('expo-constants')]);
    Notifications.setNotificationHandler({ handleNotification: async () => ({ shouldShowAlert: true, shouldPlaySound: true, shouldSetBadge: false }) });
    const projectId = Constants.default.expoConfig?.extra?.eas?.projectId ?? Constants.default.easConfig?.projectId ?? null;
    return { push: Notifications, platform: Platform.OS === 'ios' ? 'ios' : 'android', projectId, isPhysicalDevice: Device.isDevice, locale };
  } catch (error) {
    console.warn('[push] notification modules are not in this build yet', error);
    return null;
  }
};

/** Loads the notification module for tap handling. Null in a build that does not have it yet. */
const loadPushTap = async (): Promise<PushTapModule | null> => {
  try { return await import('expo-notifications'); } catch { return null; }
};

/** Sign out of the customer app: this phone's push token is removed first. */
export const useSignOut = (): (() => Promise<AuthResult>) => {
  const { client } = useAuth();
  const { locale } = useLocale();
  const load = useMemo(() => () => loadNativePush(locale), [locale]);
  return useCallback(async () => (client ? signOutWithPush(client, load) : { ok: true }), [client, load]);
};

/** Log out of all devices: every push token of this account is removed, then every session ends (phones and website). */
export const useSignOutEverywhere = (): (() => Promise<AuthResult>) => {
  const { client } = useAuth();
  return useCallback(async () => (client ? signOutEverywhere(client) : { ok: true }), [client]);
};

/** Put once inside the sign-in provider. Saves this phone's push token and language after sign-in, and opens the right screen when a notification is tapped. Shows nothing. */
export const PushRegistration = () => {
  const { client, userId } = useAuth();
  const router = useRouter();
  const { locale } = useLocale();
  // A new function when the language changes, so the phone registers again and notifications switch language too.
  const loadForLocale = useMemo(() => () => loadNativePush(locale), [locale]);
  usePushRegistration(client, userId, 'customer', loadForLocale);
  const open = useCallback((path: string) => router.push(path as Parameters<typeof router.push>[0]), [router]);
  usePushTap(userId, 'customer', loadPushTap, open);
  return null;
};
