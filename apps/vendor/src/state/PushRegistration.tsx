import { Platform } from 'react-native';
import { usePushRegistration, type NativePush } from '@lelelolo/supabase';
import { useAuth } from './AuthProvider';

/** Loads the notification modules only when this build includes them. A build without them returns null and push stays off. */
const loadNativePush = async (): Promise<NativePush | null> => {
  try {
    const [Notifications, Device, Constants] = await Promise.all([import('expo-notifications'), import('expo-device'), import('expo-constants')]);
    Notifications.setNotificationHandler({ handleNotification: async () => ({ shouldShowAlert: true, shouldPlaySound: true, shouldSetBadge: false }) });
    const projectId = Constants.default.expoConfig?.extra?.eas?.projectId ?? Constants.default.easConfig?.projectId ?? null;
    return { push: Notifications, platform: Platform.OS === 'ios' ? 'ios' : 'android', projectId, isPhysicalDevice: Device.isDevice };
  } catch (error) {
    console.warn('[push] notification modules are not in this build yet', error);
    return null;
  }
};

/** Put once inside the sign-in provider. Saves this phone's push token after sign-in. Shows nothing. */
export const PushRegistration = () => {
  const { client, userId } = useAuth();
  usePushRegistration(client, userId, 'vendor', loadNativePush);
  return null;
};
