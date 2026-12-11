import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '../src/state/session';
import { PushRegistration } from '../src/state/PushRegistration';

/** The screen titles live inside the provider so they change with the language. */
const Screens = () => {
  const t = useT();
  return (
      <Stack screenOptions={{ headerShown: true }}>
        <Stack.Screen name="index" options={{ headerShown: false, title: t('c.home.title') }} />
        <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
        <Stack.Screen name="order/[vendorId]" options={{ title: t('c.title.order') }} />
        <Stack.Screen name="orders/index" options={{ title: t('c.home.myOrders') }} />
        <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
        <Stack.Screen name="chat/[id]" options={{ title: t('c.title.chat') }} />
        <Stack.Screen name="request/new" options={{ title: t('c.home.requestNow') }} />
        <Stack.Screen name="request/[id]" options={{ title: t('c.title.request') }} />
        <Stack.Screen name="requests/index" options={{ title: t('c.title.myRequests') }} />
      </Stack>
  );
};

export default function RootLayout() {
  return (
    <I18nProvider storage={AsyncStorage}>
      <AuthProvider>
        <PushRegistration />
        <StatusBar style="auto" />
        <Screens />
      </AuthProvider>
    </I18nProvider>
  );
}
