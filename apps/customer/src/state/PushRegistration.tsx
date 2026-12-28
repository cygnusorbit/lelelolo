import { useCallback, useMemo, useState } from 'react';
import { Linking, Platform } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { useLanguage } from '@lelelolo/i18n';
import { registerForPush, signOutEverywhere, signOutWithPush, usePushRegistration, usePushTap, type AuthResult, type NativePush, type PushTapModule } from '@lelelolo/supabase';
import { useAuth } from './session';

/** Loads the notification modules only when this build includes them. A build without them returns null and push stays off. */
const loadNativePush = async (locale: string): Promise<NativePush | null> => {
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
  const { language: locale } = useLanguage();
  const load = useMemo(() => () => loadNativePush(locale), [locale]);
  return useCallback(async () => (client ? signOutWithPush(client, load) : { ok: true }), [client, load]);
};

/** Log out of all devices: every push token of this account is removed, then every session ends (phones and website). */
export const useSignOutEverywhere = (): (() => Promise<AuthResult>) => {
  const { client } = useAuth();
  return useCallback(async () => (client ? signOutEverywhere(client) : { ok: true }), [client]);
};

/**
 * The Notification prompt on Home: `show` is true for a signed-in person whose phone notifications are off. `turnOn` asks the phone for permission and saves the
 * push token; when the phone will not ask again it opens the app's page in the phone's Settings. A build without the notification module never shows the prompt.
 */
export const useNotificationPrompt = (): { show: boolean; turnOn: () => Promise<void> } => {
  const { client, userId } = useAuth();
  const { language: locale } = useLanguage();
  const [granted, setGranted] = useState<boolean | null>(null);
  const refresh = useCallback(async () => {
    try {
      const Notifications = await import('expo-notifications');
      setGranted((await Notifications.getPermissionsAsync()).granted);
    } catch { setGranted(null); }
  }, []);
  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));
  const turnOn = useCallback(async () => {
    try {
      const Notifications = await import('expo-notifications');
      const asked = await Notifications.requestPermissionsAsync();
      if (asked.granted) {
        if (client) await registerForPush(client, 'customer', () => loadNativePush(locale));
      } else if (!asked.canAskAgain) {
        await Linking.openSettings();
      }
    } catch (error) {
      console.warn('[push] could not turn on notifications', error);
    }
    await refresh();
  }, [client, locale, refresh]);
  return { show: userId !== null && granted === false, turnOn };
};

/** Put once inside the sign-in provider. Saves this phone's push token and language after sign-in, and opens the right screen when a notification is tapped. Shows nothing. */
export const PushRegistration = () => {
  const { client, userId } = useAuth();
  const router = useRouter();
  const { language: locale } = useLanguage();
  // A new function when the language changes, so the phone registers again and notifications switch language too.
  const loadForLocale = useMemo(() => () => loadNativePush(locale), [locale]);
  usePushRegistration(client, userId, 'customer', loadForLocale);
  const open = useCallback((path: string) => router.push(path as Parameters<typeof router.push>[0]), [router]);
  usePushTap(userId, 'customer', loadPushTap, open);
  return null;
};
