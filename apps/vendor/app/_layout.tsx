import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useMemo, type ReactNode } from 'react';
import { appWordingSource, asRewardsActions, countrySettingsLoader, paletteLoader, lookLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { CountrySettingsProvider, RewardPopupHost, ThemeProvider } from '@lelelolo/ui';
import { AuthProvider, client, useApis, useAuth } from '../src/state/AuthProvider';
import { VendorProvider } from '../src/state/VendorProvider';
import { PushRegistration } from '../src/state/PushRegistration';
import { InviteClaimer } from '../src/state/InviteClaimer';
import { FeedbackHost } from '../src/components/FeedbackHost';
import { OnboardingGate } from '../src/components/OnboardingGate';

/** Loads the admin's colours (platform, or the vendor's white-label franchise). null when Supabase is not configured: the defaults stay. */
const loadPalette = client ? paletteLoader(client) : null;
const loadTypography = client ? typographyLoader(client) : null;
const loadLook = client ? lookLoader(client) : null;
const loadCountry = client ? countrySettingsLoader(client) : null;
/** Downloads the app wording of languages beyond English and Thai (Master: App wording). null when Supabase is not configured. */
const wording = client ? appWordingSource(client) : undefined;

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
          <Stack.Screen name="services" options={{ title: t('vh.services') }} />
          <Stack.Screen name="products" options={{ title: t('vh.products') }} />
          <Stack.Screen name="currency" options={{ title: t('cur.title') }} />
          <Stack.Screen name="delivery" options={{ title: t('dlv.title') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
          <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
          <Stack.Screen name="chat/[id]" options={{ title: t('c.title.chat') }} />
          <Stack.Screen name="reviews" options={{ title: t('review.title') }} />
          <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
          <Stack.Screen name="language" options={{ title: t('plat.language') }} />
          <Stack.Screen name="shopfront" options={{ title: t('shop.front.title') }} />
          <Stack.Screen name="name-card" options={{ title: t('nameCard.title') }} />
          <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />
          <Stack.Screen name="affiliate" options={{ title: t('aff.title') }} />
          <Stack.Screen name="rewards" options={{ title: t('rewards.title') }} />
          <Stack.Screen name="vouchers" options={{ title: t('voucher.title') }} />
          <Stack.Screen name="voucher-scan" options={{ title: t('voucher.vendor.scan') }} />
          <Stack.Screen name="edit-profile" options={{ title: t('acct.editProfile') }} />
          <Stack.Screen name="earnings" options={{ title: t('earn.title') }} />
          <Stack.Screen name="my-ranking" options={{ title: t('rank.title') }} />
          <Stack.Screen name="billing" options={{ title: t('bill.title') }} />
          <Stack.Screen name="customers" options={{ title: t('cust.title') }} />
          <Stack.Screen name="documents" options={{ title: t('doc.title') }} />
          <Stack.Screen name="safety" options={{ title: t('safety.title') }} />
          <Stack.Screen name="help" options={{ title: t('help.title') }} />
          <Stack.Screen name="invite/[token]" options={{ title: t('invite.partner.title') }} />
          <Stack.Screen name="team" options={{ title: t('team.title') }} />
        </Stack>
  );
};

/** Once signed in, a person who never picked a language gets the language of their territory's Country (website: Admin, Countries). */
const CountryLanguage = () => {
  const apis = useApis();
  const { status } = useAuth();
  const apply = useCountryLanguage();
  useEffect(() => {
    if (!apis || status !== 'signed_in') return;
    let alive = true;
    void apis.appearance.countryLanguage().then((r) => { if (alive && r.ok && r.data) void apply(r.data); });
    return () => { alive = false; };
  }, [apis, status, apply]);
  return null;
};

/** Loads the Country's currency, time zone and distance unit once, and again after a sign-in or sign-out. */
const CountryGate = ({ children }: { children: ReactNode }) => {
  const { status } = useAuth();
  return <CountrySettingsProvider load={loadCountry} reloadKey={status}>{children}</CountrySettingsProvider>;
};

export default function RootLayout() {
  return (
    <I18nProvider storage={AsyncStorage} wording={wording}>
      <ThemeProvider storage={AsyncStorage} load={loadPalette} loadTypography={loadTypography} loadLook={loadLook}>
        <AuthProvider>
         <CountryGate>
          <VendorProvider>
            <PushRegistration />
            <CountryLanguage />
            <InviteClaimer />
            <StatusBar style="auto" />
            <Screens />
            <RewardWatcher />
            <FeedbackHost />
            <OnboardingGate />
          </VendorProvider>
         </CountryGate>
        </AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
