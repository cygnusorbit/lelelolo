import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, type ReactNode } from 'react';
import { appWordingSource, countrySettingsLoader, paletteLoader, lookLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { CountrySettingsProvider, ThemeProvider } from '@lelelolo/ui';
import { AuthProvider, client, useApis, useAuth } from '../src/state/AuthProvider';
import { PushRegistration } from '../src/state/PushRegistration';

// The same start-up as the vendor app (apps/vendor/app/_layout.tsx): the admin's colours, text and wording, and the Country's settings.
const loadPalette = client ? paletteLoader(client) : null;
const loadTypography = client ? typographyLoader(client) : null;
const loadLook = client ? lookLoader(client) : null;
const loadCountry = client ? countrySettingsLoader(client) : null;
const wording = client ? appWordingSource(client) : undefined;

const Screens = () => {
  const t = useT();
  return (
    <Stack screenOptions={{ headerShown: true, headerStyle: { backgroundColor: colors.background }, headerTintColor: colors.text, headerTitleStyle: navTitleStyle(), headerShadowVisible: false, contentStyle: { backgroundColor: colors.background } }}>
      <Stack.Screen name="index" options={{ title: t('store.titleBoth') }} />
      <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
      <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
      <Stack.Screen name="language" options={{ title: t('plat.language') }} />
    </Stack>
  );
};

/** Once signed in, a person who never picked a language gets the language of their territory's Country (website: Admin, Countries). */
const CountryLanguage = () => {
  const apis = useApis();
  const { status } = useAuth();
  const apply = useCountryLanguage();
  useEffect(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.appearance.countryLanguage().then((r) => { if (alive && r.ok && r.data) void apply(r.data); });
    return () => { alive = false; };
  }, [apis, status, apply]);
  return null;
};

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
            <PushRegistration />
            <CountryLanguage />
            <StatusBar style="auto" />
            <Screens />
          </CountryGate>
        </AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
