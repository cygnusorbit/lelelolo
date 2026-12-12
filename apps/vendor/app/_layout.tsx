import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useMemo } from 'react';
import { asRewardsActions, paletteLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { RewardPopupHost, ThemeProvider } from '@lelelolo/ui';
import { AuthProvider, client, useApis, useAuth } from '../src/state/AuthProvider';
import { VendorProvider } from '../src/state/VendorProvider';
import { PushRegistration } from '../src/state/PushRegistration';
import { InviteClaimer } from '../src/state/InviteClaimer';
import { FeedbackHost } from '../src/components/FeedbackHost';
import { OnboardingGate } from '../src/components/OnboardingGate';

/** Loads the admin's colours (platform, or the provider's white-label franchise). null when Supabase is not configured: the defaults stay. */
const loadPalette = client ? paletteLoader(client) : null;
const loadTypography = client ? typographyLoader(client) : null;

/** Shows a banner when new rewards have landed. Nothing when signed out. */
const RewardWatcher = () => {
  const apis = useApis();
  const { userId } = useAuth();
  const actions = useMemo(() => (apis && userId ? asRewardsActions(apis.rewards) : null), [apis, userId]);
  return <RewardPopupHost actions={actions} />;
};

/** The screen titles live inside the provider so they change with the language. The five main screens are tabs, in app/(tabs). */
const Screens = () => {
  const t = useT();
  return (
        <Stack screenOptions={{ headerShown: true, headerStyle: { backgroundColor: colors.background }, headerTintColor: colors.text, headerTitleStyle: navTitleStyle(), headerShadowVisible: false, contentStyle: { backgroundColor: colors.background } }}>
          <Stack.Screen name="(tabs)" options={{ headerShown: false, title: t('tab.home') }} />
          <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
          <Stack.Screen name="profile" options={{ title: t('vh.shopProfile') }} />
          <Stack.Screen name="catalog" options={{ title: t('vh.services') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
          <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
          <Stack.Screen name="chat/[id]" options={{ title: t('c.title.chat') }} />
          <Stack.Screen name="reviews" options={{ title: t('review.title') }} />
          <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
          <Stack.Screen name="language" options={{ title: t('plat.language') }} />
          <Stack.Screen name="shopfront" options={{ title: t('shop.front.title') }} />
          <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />
          <Stack.Screen name="affiliate" options={{ title: t('aff.title') }} />
          <Stack.Screen name="rewards" options={{ title: t('rewards.title') }} />
          <Stack.Screen name="edit-profile" options={{ title: t('acct.editProfile') }} />
          <Stack.Screen name="earnings" options={{ title: t('earn.title') }} />
          <Stack.Screen name="billing" options={{ title: t('bill.title') }} />
          <Stack.Screen name="customers" options={{ title: t('cust.title') }} />
          <Stack.Screen name="documents" options={{ title: t('doc.title') }} />
          <Stack.Screen name="safety" options={{ title: t('safety.title') }} />
          <Stack.Screen name="help" options={{ title: t('help.title') }} />
          <Stack.Screen name="invite/[token]" options={{ title: t('invite.partner.title') }} />
        </Stack>
  );
};

export default function RootLayout() {
  return (
    <I18nProvider storage={AsyncStorage}>
      <ThemeProvider storage={AsyncStorage} load={loadPalette} loadTypography={loadTypography}>
        <AuthProvider>
          <VendorProvider>
            <PushRegistration />
            <InviteClaimer />
            <StatusBar style="auto" />
            <Screens />
            <RewardWatcher />
            <FeedbackHost />
            <OnboardingGate />
          </VendorProvider>
        </AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
