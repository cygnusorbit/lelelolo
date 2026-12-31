import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useMemo, type ReactNode } from 'react';
import { appWordingSource, asRewardsActions, countrySettingsLoader, paletteLoader, lookLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { AutoTranslateProvider, CountrySettingsProvider, RewardPopupHost, ThemeProvider, type TranslateFn } from '@lelelolo/ui';
import { AuthProvider, client, useApis, useAuth } from '../src/state/session';
import { CountryProvider, useCountry } from '../src/state/country';
import { PushRegistration } from '../src/state/PushRegistration';
import { FeedbackHost } from '../src/components/FeedbackHost';
import { OnboardingGate } from '../src/components/OnboardingGate';
import { NameCardGate } from '../src/components/NameCardGate';

/** Loads the admin's colours and text settings (platform, or the user's white-label franchise). null when Supabase is not configured: the defaults stay. */
const loadPalette = client ? paletteLoader(client) : null;
const loadTypography = client ? typographyLoader(client) : null;
const loadLook = client ? lookLoader(client) : null;
/** Downloads the app wording of languages beyond English and Thai (Master: App wording). null when Supabase is not configured. */
const wording = client ? appWordingSource(client) : undefined;

/** Shows a banner when new rewards have landed. Nothing when signed out. */
const RewardWatcher = () => {
  const apis = useApis();
  const { status } = useAuth();
  const actions = useMemo(() => (apis && status === 'signed_in' ? asRewardsActions(apis.rewards) : null), [apis, status]);
  return <RewardPopupHost actions={actions} />;
};

/** The screen titles live inside the provider so they change with the language. The five main screens are tabs, in app/(tabs). */
const Screens = () => {
  const t = useT();
  return (
      <Stack screenOptions={{ headerShown: true, headerStyle: { backgroundColor: colors.background }, headerTintColor: colors.text, headerTitleStyle: navTitleStyle(), headerShadowVisible: false, contentStyle: { backgroundColor: colors.background } }}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false, title: t('tab.home') }} />
        <Stack.Screen name="look-around" options={{ title: t('c.home.title') }} />
        <Stack.Screen name="search" options={{ headerShown: false }} />
        <Stack.Screen name="activity-history" options={{ title: t('activity.historyTitle') }} />
        <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
        <Stack.Screen name="order/[vendorId]" options={{ title: t('c.title.order') }} />
        <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
        <Stack.Screen name="chat/[id]" options={{ title: t('c.title.chat') }} />
        <Stack.Screen name="request/new" options={{ title: t('c.home.requestNow') }} />
        <Stack.Screen name="request/[id]" options={{ title: t('c.title.request') }} />
        <Stack.Screen name="requests/index" options={{ title: t('c.title.myRequests') }} />
        <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
        <Stack.Screen name="language" options={{ title: t('plat.language') }} />
        <Stack.Screen name="notifications" options={{ title: t('msg.latestUpdates') }} />
        <Stack.Screen name="offers" options={{ title: t('msg.offers') }} />
        <Stack.Screen name="affiliate" options={{ title: t('aff.title') }} />
        <Stack.Screen name="edit-profile" options={{ title: t('acct.editProfile') }} />
        <Stack.Screen name="member" options={{ title: t('member.title') }} />
        <Stack.Screen name="leaderboard" options={{ title: t('leaderboard.title') }} />
        <Stack.Screen name="places" options={{ title: t('place.title') }} />
        <Stack.Screen name="favourites" options={{ title: t('fav.title') }} />
        <Stack.Screen name="scan" options={{ title: t('scan.title') }} />
        <Stack.Screen name="shop/[id]" options={{ title: t('c.title.order') }} />
        <Stack.Screen name="place-alerts" options={{ title: t('palert.title') }} />
        <Stack.Screen name="safety" options={{ title: t('safety.title') }} />
        <Stack.Screen name="help" options={{ title: t('help.title') }} />
      </Stack>
  );
};

/** AI Translate for vendor-typed text (shop names, service titles). Not available without a connection; the function also needs its secret (see docs/STATUS.md). */
const AutoTranslate = ({ children }: { children: ReactNode }) => {
  const apis = useApis();
  const { status } = useAuth();
  const translate = useMemo<TranslateFn | null>(() => (apis && status === 'signed_in' ? async (texts, target) => { const r = await apis.translate.translate(texts, target); return r.ok ? { ok: true, data: r.data } : { ok: false }; } : null), [apis, status]);
  return <AutoTranslateProvider translate={translate} storage={AsyncStorage}>{children}</AutoTranslateProvider>;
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

/** Loads the Country's currency, time zone and distance unit once, and again after a sign-in, a sign-out or another Country on the Country button. */
const CountryGate = ({ children }: { children: ReactNode }) => {
  const { status } = useAuth();
  const { visitorCountry, version } = useCountry();
  const load = useMemo(() => (client ? countrySettingsLoader(client, visitorCountry) : null), [visitorCountry]);
  return <CountrySettingsProvider load={load} reloadKey={`${status}|${version}`}>{children}</CountrySettingsProvider>;
};

export default function RootLayout() {
  return (
    <I18nProvider storage={AsyncStorage} wording={wording}>
      <ThemeProvider storage={AsyncStorage} load={loadPalette} loadTypography={loadTypography} loadLook={loadLook}>
        <AuthProvider>
        <CountryProvider>
         <CountryGate>
          <AutoTranslate>
            <PushRegistration />
            <CountryLanguage />
            <StatusBar style="auto" />
            <Screens />
            <RewardWatcher />
            <FeedbackHost />
            <OnboardingGate />
            <NameCardGate />
          </AutoTranslate>
         </CountryGate>
        </CountryProvider>
        </AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
