import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '../src/state/AuthProvider';
import { VendorProvider } from '../src/state/VendorProvider';
import { PushRegistration } from '../src/state/PushRegistration';

/** The screen titles live inside the provider so they change with the language. */
const Screens = () => {
  const t = useT();
  return (
        <Stack screenOptions={{ headerShown: true }}>
          <Stack.Screen name="index" options={{ title: t('vh.myShop') }} />
          <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
          <Stack.Screen name="profile" options={{ title: t('vh.shopProfile') }} />
          <Stack.Screen name="catalog" options={{ title: t('vh.services') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
          <Stack.Screen name="orders/index" options={{ title: t('vh.orders') }} />
          <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
          <Stack.Screen name="chat/[id]" options={{ title: t('c.title.chat') }} />
          <Stack.Screen name="requests" options={{ title: t('vh.requests') }} />
          <Stack.Screen name="reviews" options={{ title: t('review.title') }} />
        </Stack>
  );
};

export default function RootLayout() {
  return (
    <I18nProvider storage={AsyncStorage}>
      <AuthProvider>
        <VendorProvider>
          <PushRegistration />
          <StatusBar style="auto" />
          <Screens />
        </VendorProvider>
      </AuthProvider>
    </I18nProvider>
  );
}
