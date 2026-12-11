import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useMemo } from 'react';
import { asRewardsActions } from '@lelelolo/supabase';
import { RewardPopupHost } from '@lelelolo/ui';
import { AuthProvider, useApis, useAuth } from '../src/state/session';
import { PushRegistration } from '../src/state/PushRegistration';

/** Shows a banner when new rewards have landed. Nothing when signed out. */
const RewardWatcher = () => {
  const apis = useApis();
  const { status } = useAuth();
  const actions = useMemo(() => (apis && status === 'signed_in' ? asRewardsActions(apis.rewards) : null), [apis, status]);
  return <RewardPopupHost actions={actions} />;
};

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
        <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
        <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />
        <Stack.Screen name="rewards" options={{ title: t('rewards.title') }} />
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
        <RewardWatcher />
      </AuthProvider>
    </I18nProvider>
  );
}
