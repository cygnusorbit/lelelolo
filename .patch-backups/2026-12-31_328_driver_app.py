"""Patch 328 - Driver app (apps/driver), step 1: the driver screens get their own app and leave the vendor app; migration 0115; plan, status, readme, checklist, CLAUDE.md.
Follows docs/MASTER_PLAN.md section 14, "Driver app" (decided by the user 2026-12-31). Migration 0115 is only written, not applied. Run npm install afterwards (new workspace).
Files that leave the vendor app are moved to .patch-backups/_to_delete/, not deleted.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_328_driver_app.py"""
import hashlib
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import ROOT, Patch

p = Patch('328_driver_app')

# Files that leave the vendor app, with the fingerprint they must have: nothing is written when one was changed by someone else.
GONE = {'apps/vendor/app/team/[token].tsx': 'c0f8ca1ef79a9b94378be76a540c7950bdab95de',
        'apps/vendor/src/components/DriverHome.tsx': '5241fccfcba2d89dc4e3e3d2b38a5db466ee6daf',
        'apps/vendor/src/components/JobCustomer.tsx': '910c2028c922951ee7103188059e6f3f210e8894',
        'apps/vendor/src/components/TeamJoinOffer.tsx': '88d1f60064b6a8edcba2bf263cb71b3915acd756',
        'apps/vendor/src/state/driverMode.ts': '94f6e95ff31390b3a1c1f824c93703c127595eb2',
        'apps/vendor/src/state/pendingTeamInvite.ts': '3157b5b8e0bc42e40ff9703346187b02dc989c05'}
for rel, digest in GONE.items():
    f = ROOT / rel
    if f.exists() and hashlib.sha1(f.read_bytes()).hexdigest() != digest:
        p.abort(f"{rel} was changed; not moving it away")

p.create('apps/driver/app.config.js', '''// Reads app.json and adds the notification plugin only when ENABLE_PUSH=1 (set it after the paid Apple Developer Program and Firebase file exist).
// The plugin adds Apple's push entitlement, which a free Apple account cannot sign, so a normal build leaves it out.
module.exports = ({ config }) => ({
  ...config,
  plugins: [...(config.plugins ?? []), ...(process.env.ENABLE_PUSH === '1' ? ['expo-notifications'] : [])],
});
''')

p.create('apps/driver/app.json', '''{
  "expo": {
    "name": "Lelelolo Driver",
    "slug": "lelelolo-driver",
    "scheme": "lelelolo-driver",
    "version": "0.0.14",
    "orientation": "portrait",
    "plugins": [
      "expo-router",
      [
        "expo-image-picker",
        {
          "photosPermission": "Lelelolo Driver needs your photos so you can add a proof photo of a job.",
          "cameraPermission": "Lelelolo Driver needs the camera so you can take a proof photo of a job."
        }
      ],
      [
        "expo-location",
        {
          "locationWhenInUsePermission": "Lelelolo Driver uses your location to show the customer you are on the way. It stops when you arrive."
        }
      ]
    ],
    "ios": {
      "bundleIdentifier": "com.lelelolo.driver",
      "infoPlist": {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleLocalizations": ["en", "th"]
      }
    },
    "android": {
      "package": "com.lelelolo.driver"
    }
  }
}
''')

p.create('apps/driver/app/_layout.tsx', '''import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useMemo, type ReactNode } from 'react';
import { appWordingSource, asRewardsActions, countrySettingsLoader, paletteLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { CountrySettingsProvider, RewardPopupHost, ThemeProvider } from '@lelelolo/ui';
import { FeedbackHost } from '../src/components/FeedbackHost';
import { AuthProvider, client, useApis, useAuth } from '../src/state/AuthProvider';
import { PushRegistration } from '../src/state/PushRegistration';

// The same start-up as the vendor app (apps/vendor/app/_layout.tsx): the admin's colours, text and wording, and the Country's settings.
const loadPalette = client ? paletteLoader(client) : null;
const loadTypography = client ? typographyLoader(client) : null;
const loadCountry = client ? countrySettingsLoader(client) : null;
const wording = client ? appWordingSource(client) : undefined;

const Screens = () => {
  const t = useT();
  return (
    <Stack screenOptions={{ headerShown: true, headerStyle: { backgroundColor: colors.background }, headerTintColor: colors.text, headerTitleStyle: navTitleStyle(), headerShadowVisible: false, contentStyle: { backgroundColor: colors.background } }}>
      <Stack.Screen name="index" options={{ title: t('driver.jobs') }} />
      <Stack.Screen name="sign-in" options={{ title: t('common.signIn') }} />
      <Stack.Screen name="orders/[id]" options={{ title: t('c.title.order') }} />
      <Stack.Screen name="account" options={{ title: t('tab.account') }} />
      <Stack.Screen name="edit-profile" options={{ title: t('acct.editProfile') }} />
      <Stack.Screen name="rewards" options={{ title: t('rewards.title') }} />
      <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />
      <Stack.Screen name="safety" options={{ title: t('safety.title') }} />
      <Stack.Screen name="help" options={{ title: t('help.title') }} />
      <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
      <Stack.Screen name="language" options={{ title: t('plat.language') }} />
      <Stack.Screen name="team/[token]" options={{ title: t('team.title') }} />
    </Stack>
  );
};

/** Shows a banner when new rewards have landed. Nothing when signed out. */
const RewardWatcher = () => {
  const apis = useApis();
  const { userId } = useAuth();
  const actions = useMemo(() => (apis && userId ? asRewardsActions(apis.rewards) : null), [apis, userId]);
  return <RewardPopupHost actions={actions} />;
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
      <ThemeProvider storage={AsyncStorage} load={loadPalette} loadTypography={loadTypography}>
        <AuthProvider>
          <CountryGate>
            <PushRegistration />
            <CountryLanguage />
            <StatusBar style="auto" />
            <Screens />
            <RewardWatcher />
            <FeedbackHost />
          </CountryGate>
        </AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
''')

p.create('apps/driver/app/account.tsx', '''import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import type { MyProfile } from '@lelelolo/types';
import { MenuGroup, MenuRow, ProfileHeader, Screen, SignOutButton } from '@lelelolo/ui';
import { useApis, useAuth, useNotifications } from '../src/state/AuthProvider';
import { useSignOut } from '../src/state/PushRegistration';

/** Account of a driver: own details, rewards, notifications, help, safety, settings, language, sign out. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { locale } = useLocale();
  const { status } = useAuth();
  const signOut = useSignOut();
  const apis = useApis();
  const { unread, reload } = useNotifications();
  const [profile, setProfile] = useState<MyProfile | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn || !apis) return undefined;
    let alive = true;
    void reload();
    void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    return () => { alive = false; };
  }, [signedIn, apis, reload]));
  return (
    <Screen scroll>
      {signedIn ? <ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} /> : null}
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} onPress={() => router.push('/rewards')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={signedIn ? unread : 0} onPress={() => router.push('/notifications')} />
      </MenuGroup>
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
      </MenuGroup>
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
''')

p.create('apps/driver/app/edit-profile.tsx', '''import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { EmptyState, ProfileEditor, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Edit profile: name, email and preferred payment method. The phone number is the one used to sign in. */
export default function EditProfile() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('acct.editProfile')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : <ProfileEditor actions={apis.account} />}
    </Screen>
  );
}
''')

p.create('apps/driver/app/help.tsx', '''import { useCallback, useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { HelpCentre, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** Help Centre: questions and answers, how to reach the team, and the message form. */
export default function Help() {
  const apis = useApis();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
  const loadSettings = useCallback(async () => (apis ? apis.account.settings() : { ok: false as const, message: '' }), [apis]);
  const loadBrand = useCallback(async () => (apis ? apis.account.brand() : { ok: false as const, message: '' }), [apis]);
  return <Screen scroll>{actions ? <HelpCentre actions={actions} loadBrand={loadBrand} screen="driver-help" loadSettings={loadSettings} /> : null}</Screen>;
}
''')

p.create('apps/driver/app/index.tsx', '''import { Redirect, Stack, useRouter } from 'expo-router';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { EmptyState, HeaderButton, Screen } from '@lelelolo/ui';
import { Jobs } from '../src/components/Jobs';
import { TeamJoinOffer } from '../src/components/TeamJoinOffer';
import { useAuth } from '../src/state/AuthProvider';
import { useMyTeam } from '../src/state/useMyTeam';

/** Home of the Driver app: the driver's jobs, or, for someone on no Team yet, the invitations waiting for them. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { team, error, reload } = useMyTeam();
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  return (
    <Screen scroll>
      <Stack.Screen options={{ headerRight: () => <HeaderButton icon="person-circle-outline" label={t('tab.account')} onPress={() => router.push('/account')} /> }} />
      {status === 'unconfigured' ? <EmptyState title={t('signin.notSetUp')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {team === undefined && !error && status !== 'unconfigured' ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {team ? <Jobs team={team} onLeft={reload} /> : null}
      {team === null ? <><TeamJoinOffer onJoined={reload} /><EmptyState title={t('driver.noTeam')} help={t('driver.noTeamHelp')} /></> : null}
    </Screen>
  );
}
''')

p.create('apps/driver/app/language.tsx', '''import { useEffect, useState } from 'react';
import { LanguageSettings, Screen } from '@lelelolo/ui';
import type { LanguageOption } from '@lelelolo/types';
import { useApis } from '../src/state/AuthProvider';

/** Language: the app language (opens the phone's Settings on iPhone) and the list of languages the person's Country offers. */
export default function Language() {
  const apis = useApis();
  const [languages, setLanguages] = useState<LanguageOption[] | null>(null);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.appearance.myLanguages().then((r) => { if (alive && r.ok) setLanguages(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <Screen scroll>
      <LanguageSettings languages={languages} />
    </Screen>
  );
}
''')

p.create('apps/driver/app/notifications.tsx', '''import { useRouter } from 'expo-router';
import { Text } from 'react-native';
import { nativeText } from '@lelelolo/tokens';
import { NotificationList, Screen } from '@lelelolo/ui';
import { useNotifications } from '../src/state/AuthProvider';

export default function Notifications() {
  const router = useRouter();
  const { items, error, markAllRead } = useNotifications();
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <NotificationList items={items} onMarkAll={() => { void markAllRead(); }} onOpen={(n) => { if (n.orderId) router.push({ pathname: '/orders/[id]', params: { id: n.orderId } }); }} />
    </Screen>
  );
}
''')

p.create('apps/driver/app/orders/[id].tsx', '''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { driverActions, photoKinds, photoLabel, type OrderAction } from '@lelelolo/types';
import { Button, Card, CompletionCard, OrderDetailView, PhotoGrid, Screen } from '@lelelolo/ui';
import { JobCustomer } from '../../src/components/JobCustomer';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { choosePhoto, currentPosition } from '../../src/state/device';
import { useLiveShare } from '../../src/state/useLiveShare';

/** One job: On my way, Arrived, Start work, photos, the customer's code and Mark done. No cancel, price change, payment or chat: those belong to the vendor (migration 0048). */
export default function Job() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { detail, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const { photos, reload: reloadPhotos } = useOrderPhotos(id);
  // Location is shared only between "On my way" and "Arrived".
  const share = useLiveShare(id, detail?.order.status === 'on_the_way');

  if (!detail) return <Screen><Text style={{ ...nativeText.body, color: error ? colors.danger : colors.textMuted }}>{error ?? t('common.loading')}</Text></Screen>;
  const { order } = detail;

  const run = async (to: OrderAction['to']) => {
    if (!apis) return;
    const r = await apis.orders.setStatus(order.id, to);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const addPhoto = async (kind: (typeof photoKinds)[number]) => {
    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    try {
      const uri = await choosePhoto();
      if (!uri) { setProblem(t('vd.noPhoto')); return; }
      const here = await currentPosition();
      const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
      setProblem(r.ok ? null : r.message);
    } catch {
      setProblem(t('vd.photoFailed'));
    } finally {
      setUploading(false);
    }
    await Promise.all([reload(), reloadPhotos()]);
  };
  const confirmCode = async (code?: string) => {
    if (!apis) return { ok: false, message: t('signin.notSetUp') };
    const r = await apis.trust.confirmCompletion(order.id, code ?? '');
    if (r.ok) void reload();
    return r;
  };

  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  const actions = driverActions(order.status, order.proofPhotoCount);
  return (
    <Screen scroll>
      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      <JobCustomer orderId={order.id} />
      {actions.length > 0 ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('vd.nextStep')}</Text>
          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} disabled={a.blockedReason !== undefined} onPress={() => { void run(a.to); }} />
              {a.blockedReason ? <Text style={{ ...nativeText.caption }}>{a.blockedReason}</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {order.status === 'on_the_way' ? (
        <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption, color: share === 'sharing' ? colors.success : colors.textMuted }}>
          {share === 'denied' ? t('vd.shareDenied') : share === 'failed' ? t('vd.shareFailed') : share === 'sharing' ? t('vd.sharing') : t('vd.shareStarting')}
        </Text>
      ) : null}
      {canAddPhotos || photos.length > 0 ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('common.photos')}</Text>
          {photos.length > 0 ? <PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /> : <Text style={{ ...nativeText.caption }}>{t('vd.proofNeeded')}</Text>}
          {canAddPhotos ? (
            <View style={{ gap: spacing.sm }}>
              {photoKinds.map((k) => <Button key={k} label={uploading ? t('vd.uploading') : t('vd.addPhoto', { kind: photoLabel[k].toLowerCase() })} variant={k === 'proof' ? 'primary' : 'secondary'} disabled={uploading} onPress={() => { void addPhoto(k); }} />)}
            </View>
          ) : null}
        </Card>
      ) : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      <CompletionCard role="vendor" order={order} code={null} onConfirm={confirmCode} />
      <Button label={t('safety.openFromOrder')} variant="secondary" onPress={() => router.push({ pathname: '/safety', params: { order: order.id } })} />
    </Screen>
  );
}
''')

p.create('apps/driver/app/rewards.tsx', '''import { useMemo } from 'react';
import { asRewardsActions } from '@lelelolo/supabase';
import { RewardsPanel, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Rewards of a driver (reward rules can be aimed at drivers: website, Rewards). */
export default function Rewards() {
  const apis = useApis();
  const { userId } = useAuth();
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  return <Screen scroll>{actions && userId ? <RewardsPanel actions={actions} /> : null}</Screen>;
}
''')

p.create('apps/driver/app/safety.tsx', '''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { isUuid } from '@lelelolo/types';
import { EmptyState, SafetyCentre, Screen } from '@lelelolo/ui';
import { currentPosition } from '../src/state/device';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Safety Centre: SOS (with the emergency numbers the admin sets), emergency contacts and safety tips. Opened from an order, the SOS names that order. */
export default function Safety() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { order } = useLocalSearchParams<{ order?: string }>();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('safety.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} />
        : <SafetyCentre actions={apis.account} locate={currentPosition} orderId={order && isUuid(order) ? order : null} />}
    </Screen>
  );
}
''')

p.create('apps/driver/app/settings.tsx', '''import Constants from 'expo-constants';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { AppVersion, Screen, SettingsPanel, SignOutButton } from '@lelelolo/ui';
import { useSignOut, useSignOutEverywhere } from '../src/state/PushRegistration';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Settings: notifications, privacy, blocked people, account deletion, sign out (this phone or every device) and the app version. */
export default function Settings() {
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const signOutEverywhere = useSignOutEverywhere();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
  const signedIn = status === 'signed_in';
  return (
    <Screen scroll>
      {actions && signedIn ? <SettingsPanel actions={actions} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOutEverywhere} everywhere /> : null}
      <AppVersion version={Constants.expoConfig?.version ?? null} />
    </Screen>
  );
}
''')

p.create('apps/driver/app/sign-in.tsx', '''import { Redirect } from 'expo-router';
import { legalUrl } from '@lelelolo/types';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/AuthProvider';

/** A new driver signs up with the role vendor and becomes a driver by tapping Join Team (accept_team_invite, migration 0046). */
export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;
  return (
    <Screen>
      <PhoneSignIn phoneAuth={phoneAuth} role="vendor" termsUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'terms')} privacyUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'privacy')} />
    </Screen>
  );
}
''')

p.create('apps/driver/app/team/[token].tsx', '''import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../../src/state/AuthProvider';
import { savePendingTeamInvite } from '../../src/state/pendingTeamInvite';

/** Opened from a Team invitation link or QR code (lelelolo-driver://team/<code>). The code is remembered; the person signs in and taps Join Team on Home. */
export default function TeamInviteLink() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { token } = useLocalSearchParams<{ token?: string }>();
  const [saved, setSaved] = useState<boolean | null>(null);
  const [shop, setShop] = useState<string | null>(null);
  useEffect(() => {
    if (!token || !TEAM_INVITE_TOKEN.test(token)) { setSaved(false); return; }
    void savePendingTeamInvite(token).then(setSaved).catch(() => setSaved(false));
    if (apis) void apis.team.preview(token).then((r) => { if (r.ok && r.data !== null && r.data.trim() !== '') setShop(r.data); });
  }, [token, apis]);
  const signedIn = status === 'signed_in';
  return (
    <Screen>
      {saved === false
        ? <EmptyState title={t('invite.partner.badTitle')} help={t('invite.partner.badHelp')} actionLabel={t('invite.partner.home')} onAction={() => router.replace('/')} />
        : <EmptyState
            title={t('team.link.title')}
            help={shop !== null ? t('team.link.helpShop', { shop }) : t('team.link.help')}
            actionLabel={t(signedIn ? 'invite.partner.home' : 'common.signIn')}
            onAction={() => router.replace(signedIn ? '/' : '/sign-in')}
          />}
    </Screen>
  );
}
''')

p.create('apps/driver/eas.json', '''{
  "cli": { "version": ">= 12.0.0", "appVersionSource": "remote" },
  "build": {
    "development": { "developmentClient": true, "distribution": "internal", "ios": { "simulator": false } },
    "development-simulator": { "extends": "development", "ios": { "simulator": true } },
    "preview": { "distribution": "internal" },
    "production": { "autoIncrement": true }
  },
  "submit": { "production": {} }
}
''')

p.create('apps/driver/env.d.ts', '''declare module '*.png';
declare const process: { env: Record<string, string | undefined> };
''')

p.create('apps/driver/package.json', '''{
  "name": "@lelelolo/driver",
  "version": "0.0.14",
  "private": true,
  "main": "expo-router/entry",
  "scripts": {
    "dev": "expo start",
    "typecheck": "tsc -p tsconfig.json",
    "android": "expo run:android",
    "ios": "expo run:ios"
  },
  "dependencies": {
    "@expo/vector-icons": "^14.0.4",
    "@lelelolo/i18n": "*",
    "@lelelolo/supabase": "*",
    "@lelelolo/tokens": "*",
    "@lelelolo/types": "*",
    "@lelelolo/ui": "*",
    "@react-native-async-storage/async-storage": "1.23.1",
    "expo": "~52.0.0",
    "expo-constants": "~17.0.8",
    "expo-device": "~7.0.2",
    "expo-font": "~13.0.4",
    "expo-image-picker": "~16.0.3",
    "expo-linking": "~7.0.5",
    "expo-location": "~18.0.4",
    "expo-notifications": "~0.29.13",
    "expo-router": "~4.0.0",
    "expo-status-bar": "~2.0.0",
    "react": "18.3.1",
    "react-native": "0.76.5",
    "react-native-safe-area-context": "4.12.0",
    "react-native-screens": "~4.4.0",
    "react-native-url-polyfill": "^2.0.0"
  },
  "devDependencies": {
    "@types/react": "~18.3.12",
    "typescript": "^5.6.0"
  }
}
''')

p.create('apps/driver/src/components/FeedbackHost.tsx', '''import { usePathname } from 'expo-router';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { FeedbackButton } from '@lelelolo/ui';
import { useApis, useAuth, useBetaInfo } from '../state/AuthProvider';

/** The floating Beta / Feedback button on every screen, for signed-in drivers. The screen it was sent from is the route, never the content. */
export const FeedbackHost = () => {
  const apis = useApis();
  const { userId } = useAuth();
  const beta = useBetaInfo();
  const pathname = usePathname();
  const actions = useMemo(() => (apis && userId ? asPlatformActions(apis.platform) : null), [apis, userId]);
  return <FeedbackButton actions={actions} screen={pathname.slice(0, 60)} beta={beta.open} />;
};
''')

p.create('apps/driver/src/components/JobCustomer.tsx', '''import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** The customer's name on an assigned job (no phone number: the chat and the phone stay with the vendor). */
export const JobCustomer = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const [name, setName] = useState<string | null>(null);
  useEffect(() => {
    if (!apis) return;
    void apis.orders.people(orderId).then((r) => setName(r.ok ? r.data.customerName : null));
  }, [apis, orderId]);
  if (name === null || name.trim() === '') return null;
  return <Card><Text style={{ ...nativeText.h3 }}>{t('job.customer', { name })}</Text></Card>;
};
''')

p.create('apps/driver/src/components/Jobs.tsx', '''import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox, type DriverInfoView } from '@lelelolo/types';
import { Button, Card, EmptyState, OrderListItem, confirmAction } from '@lelelolo/ui';
import { useApis, useOrders } from '../state/AuthProvider';

/** The jobs of a driver on a Team. Only the orders the shop Assigned to them appear here (the database shows a driver nothing else). */
export const Jobs = ({ team, onLeft }: { team: DriverInfoView; onLeft: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const router = useRouter();
  const { orders, error: loadError, reload } = useOrders();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const shop = team.shopName.trim() === '' ? t('team.thisShop') : team.shopName;
  const leave = async () => {
    if (!apis) return;
    if (!(await confirmAction(t('driver.leaveTitle'), t('driver.leaveBody', { shop }), t('driver.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.team.leave();
    setBusy(false);
    if (r.ok) await onLeft(); else setError(r.message);
  };
  return (
    <>
      <Card><Text style={{ ...nativeText.body }}>{t('driver.worksFor', { shop })}</Text></Card>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{loadError}</Text> : null}
      {orders !== null && orders.length === 0 ? <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} /> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={t('driver.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} />
    </>
  );
};
''')

p.create('apps/driver/src/components/TeamJoinOffer.tsx', '''import { useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Button, Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { clearPendingTeamInvite, loadPendingTeamInvite } from '../state/pendingTeamInvite';

type Offer = { token: string; shopName: string };
const CHECK_EVERY_MS = 15_000;

/**
 * On Home: a Team invitation waiting for this person, from a link or QR code they opened (remembered on the phone) or one written for their phone
 * number. They choose Join Team. Nothing is joined without that tap. Lookups that fail stay quiet (no invitation is the normal case).
 */
export const TeamJoinOffer = ({ onJoined }: { onJoined: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [offers, setOffers] = useState<Offer[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refused = useRef(new Set<string>()); // Not now: stays away until the app is opened again
  const load = useCallback(async () => {
    if (!apis) return;
    const list: Offer[] = [];
    const forMe = await apis.team.invitesForMe();
    if (forMe.ok) forMe.data.forEach((o) => list.push({ token: o.token, shopName: o.shopName }));
    const pending = await loadPendingTeamInvite();
    if (pending !== null && !list.some((o) => o.token === pending)) {
      const shop = await apis.team.preview(pending);
      if (shop.ok && shop.data !== null) list.push({ token: pending, shopName: shop.data });
      else if (shop.ok) await clearPendingTeamInvite(); // used, cancelled or expired
    }
    setOffers(list.filter((o) => !refused.current.has(o.token)));
  }, [apis]);
  useFocusEffect(useCallback(() => {
    void load();
    const timer = setInterval(() => { void load(); }, CHECK_EVERY_MS);
    return () => clearInterval(timer);
  }, [load]));

  const join = async (offer: Offer) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.team.accept(offer.token);
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    await clearPendingTeamInvite();
    await onJoined();
  };
  const notNow = async (offer: Offer) => {
    refused.current.add(offer.token);
    const pending = await loadPendingTeamInvite();
    if (pending === offer.token) await clearPendingTeamInvite();
    setOffers((cur) => cur.filter((o) => o.token !== offer.token));
  };

  return (
    <>
      {offers.map((o) => (
        <Card key={o.token}>
          <Text style={{ ...nativeText.h2 }}>{t('team.offer.title', { shop: o.shopName.trim() === '' ? t('team.thisShop') : o.shopName })}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('team.offer.help')}</Text>
          <Button label={t('team.offer.join')} disabled={busy} onPress={() => { void join(o); }} />
          <Button label={t('team.offer.notNow')} variant="secondary" disabled={busy} onPress={() => { void notNow(o); }} />
        </Card>
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </>
  );
};
''')

p.create('apps/driver/src/state/AuthProvider.tsx', '''import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createSessionKit } from '@lelelolo/supabase';

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const kit = createSessionKit(
  { EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL, EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY },
  AsyncStorage,
);
export const { client, AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useOrderPhotos, useNotifications, useBetaInfo } = kit;
''')

p.create('apps/driver/src/state/PushRegistration.tsx', '''import { useCallback, useMemo } from 'react';
import { Platform } from 'react-native';
import { useRouter } from 'expo-router';
import { translate, useLanguage } from '@lelelolo/i18n';
import { signOutEverywhere, signOutWithPush, usePushRegistration, usePushTap, type AuthResult, type NativePush, type PushTapModule } from '@lelelolo/supabase';
import { useAuth } from './AuthProvider';

/** Loads the notification modules only when this build includes them. A build without them returns null and push stays off. */
const loadNativePush = async (locale: string): Promise<NativePush | null> => {
  try {
    const [Notifications, Device, Constants] = await Promise.all([import('expo-notifications'), import('expo-device'), import('expo-constants')]);
    Notifications.setNotificationHandler({ handleNotification: async () => ({ shouldShowAlert: true, shouldPlaySound: true, shouldSetBadge: false }) });
    if (Platform.OS === 'android') {
      // A high-importance channel with its own vibration. The push sender names it (supabase/functions/send-push/ring.ts).
      await Notifications.setNotificationChannelAsync('requests', { name: translate('push.channelRequests'), importance: Notifications.AndroidImportance.MAX, sound: 'default', vibrationPattern: [0, 400, 250, 400], enableVibrate: true });
    }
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

/** Sign out of the Driver app: this phone's push token is removed first. */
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

/** Put once inside the sign-in provider. Saves this phone's push token and language after sign-in, and opens the right screen when a notification is tapped. Shows nothing. */
export const PushRegistration = () => {
  const { client, userId } = useAuth();
  const router = useRouter();
  const { language: locale } = useLanguage();
  // A new function when the language changes, so the phone registers again and notifications switch language too.
  const loadForLocale = useMemo(() => () => loadNativePush(locale), [locale]);
  usePushRegistration(client, userId, 'driver', loadForLocale);
  const open = useCallback((path: string) => router.push(path as Parameters<typeof router.push>[0]), [router]);
  usePushTap(userId, 'driver', loadPushTap, open);
  return null;
};
''')

p.create('apps/driver/src/state/device.ts', '''import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';

/** Opens the camera. When camera access is not allowed it falls back to the photo library. Null when the person cancels. */
export const choosePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (cam.granted) {
    try {
      const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
      return res.canceled ? null : res.assets?.[0]?.uri ?? null;
    } catch {
      // No camera on this device (for example a Simulator): use the photo library instead of failing.
      return pickFromLibrary();
    }
  }
  return pickFromLibrary();
};

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** Best-effort position for stamping a photo. Null when location is off or slow: the photo is still accepted. */
export const currentPosition = async (): Promise<{ lat: number; lng: number } | null> => {
  try {
    const perm = await Location.requestForegroundPermissionsAsync();
    if (perm.status !== 'granted') return null;
    const pos = await Location.getCurrentPositionAsync({});
    return { lat: pos.coords.latitude, lng: pos.coords.longitude };
  } catch {
    return null;
  }
};
''')

p.create('apps/driver/src/state/pendingTeamInvite.ts', '''import AsyncStorage from '@react-native-async-storage/async-storage';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';

const KEY = 'driver.pendingTeamInvite.v1';
/** Remembers a Team invitation opened from a link or QR code until the person has signed in and can tap Join Team. */
export const savePendingTeamInvite = async (token: string): Promise<boolean> => {
  if (!TEAM_INVITE_TOKEN.test(token)) return false;
  await AsyncStorage.setItem(KEY, token);
  return true;
};
export const loadPendingTeamInvite = async (): Promise<string | null> => {
  const raw = await AsyncStorage.getItem(KEY);
  return raw !== null && TEAM_INVITE_TOKEN.test(raw) ? raw : null;
};
export const clearPendingTeamInvite = async (): Promise<void> => AsyncStorage.removeItem(KEY);
''')

p.create('apps/driver/src/state/useLiveShare.ts', '''import * as Location from 'expo-location';
import { useEffect, useState } from 'react';
import { useApis } from './AuthProvider';

const SHARE_EVERY_MS = 10_000;

export type ShareState = 'off' | 'starting' | 'sharing' | 'denied' | 'failed';

/**
 * Shares this phone's position with the customer while `active` (the order is "on the way"), and stops the moment it is not.
 * Foreground only: it works while the app is open. The database also refuses and deletes the position after arrival.
 */
export const useLiveShare = (orderId: string, active: boolean): ShareState => {
  const apis = useApis();
  const [state, setState] = useState<ShareState>('off');
  useEffect(() => {
    if (!active || !apis) { setState('off'); return undefined; }
    let alive = true;
    let sub: Location.LocationSubscription | null = null;
    setState('starting');
    void (async () => {
      const perm = await Location.requestForegroundPermissionsAsync();
      if (!alive) return;
      if (perm.status !== 'granted') { setState('denied'); return; }
      const s = await Location.watchPositionAsync({ accuracy: Location.Accuracy.Balanced, timeInterval: SHARE_EVERY_MS, distanceInterval: 0 }, (pos) => {
        void apis.tracking.pushLocation(orderId, pos.coords.latitude, pos.coords.longitude).then((r) => { if (alive) setState(r.ok ? 'sharing' : 'failed'); });
      });
      if (alive) sub = s; else s.remove();
    })().catch(() => { if (alive) setState('failed'); });
    return () => { alive = false; sub?.remove(); };
  }, [apis, orderId, active]);
  return state;
};
''')

p.create('apps/driver/src/state/useMyTeam.ts', '''import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import type { DriverInfoView } from '@lelelolo/types';
import { useApis } from './AuthProvider';

const CHECK_EVERY_MS = 15_000;

/**
 * The shop this driver works for: undefined = not known yet, null = on no Team. Read again every few seconds while the screen is open, so a new
 * invitation or a removal by the shop shows without a restart. A failed check keeps the last answer and gives the reason.
 */
export const useMyTeam = (): { team: DriverInfoView | null | undefined; error: string | null; reload: () => Promise<void> } => {
  const apis = useApis();
  const [team, setTeam] = useState<DriverInfoView | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(async () => {
    if (!apis) return;
    const r = await apis.team.myDriverInfo();
    if (r.ok) { setTeam(r.data); setError(null); } else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => {
    void reload();
    const timer = setInterval(() => { void reload(); }, CHECK_EVERY_MS);
    return () => clearInterval(timer);
  }, [reload]));
  return { team, error, reload };
};
''')

p.create('apps/driver/tsconfig.json', '''{ "extends": "../../tsconfig.base.json", "compilerOptions": { "jsx": "react-native", "lib": ["ES2022"] }, "include": ["app", "*.d.ts"] }
''')

p.create('apps/vendor/src/components/DriverAppNotice.tsx', '''import { useState } from 'react';
import { Linking, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { DRIVER_APP_URL } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';

/** Home of the vendor app for someone who signed in with a driver's phone number: their jobs are in the Driver app. */
export const DriverAppNotice = () => {
  const t = useT();
  const [missing, setMissing] = useState(false);
  return (
    <Screen scroll safeTop>
      <Card>
        <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('driver.useApp')}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('driver.useAppHelp')}</Text>
        <Button label={t('driver.openApp')} onPress={() => { setMissing(false); Linking.openURL(DRIVER_APP_URL).catch(() => setMissing(true)); }} />
        {missing ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{t('driver.appMissing')}</Text> : null}
      </Card>
    </Screen>
  );
};
''')

p.create('apps/vendor/src/state/isDriver.ts', '''import { useEffect, useSyncExternalStore } from 'react';
import { useApis, useAuth } from './AuthProvider';

/**
 * Whether the signed-in person is a driver on a Team. Drivers work in the Driver app (apps/driver); the vendor app only needs to know, so it saves no
 * shop for them and sends them there. One shared value for the shop sync, the tabs and Home: undefined = not known yet.
 * A failed lookup counts as "not a driver" so a vendor is never locked out of their own shop.
 */
let current: boolean | undefined;
const listeners = new Set<() => void>();
const publish = (next: boolean | undefined): void => { current = next; listeners.forEach((l) => l()); };
const subscribe = (l: () => void): (() => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const useIsDriver = (): boolean | undefined => useSyncExternalStore(subscribe, () => current, () => current);

/** Keeps the shared value up to date while someone is signed in. Mount once (the shop sync does). */
export const useIsDriverLoader = (): void => {
  const { status } = useAuth();
  const apis = useApis();
  const signedIn = status === 'signed_in';
  useEffect(() => {
    if (!signedIn || !apis) { publish(undefined); return; }
    void apis.team.myDriverInfo().then((r) => publish(r.ok && r.data !== null));
  }, [signedIn, apis]);
};
''')

p.create('scripts/dev-driver-build.sh', '''#!/usr/bin/env bash
# Builds and runs the Driver app as a native dev build (no Expo Go). Run on the Mac, not in the VM:
#   bash scripts/dev-driver-build.sh                 # Simulator
#   bash scripts/dev-driver-build.sh --device        # a connected iPhone (needs an Apple Developer team in Xcode)
# After the first build, scripts/dev-driver.sh is enough to start its Metro server again.
set -euo pipefail
cd "$(dirname "$0")/../apps/driver"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
npx expo prebuild --platform ios
exec npx expo run:ios --port 8084 "$@"
''')

p.create('scripts/dev-driver.sh', '''#!/usr/bin/env bash
# Starts the Driver app's own Metro server on port 8084 (vendor 8081, customer 8082, store 8083). Run on the Mac, not in the VM:
#   bash scripts/dev-driver.sh
set -euo pipefail
cd "$(dirname "$0")/../apps/driver"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
exec npx expo start --dev-client --port 8084 --clear
''')

p.create('supabase/migrations/0115_driver_app_push.sql', '''-- 0115: the Driver app (apps/driver) may save its push token. Plan: section 14, "Driver app" (decided by the user 2026-12-31).
alter table device_push_tokens drop constraint device_push_tokens_app_check;
alter table device_push_tokens add constraint device_push_tokens_app_check check (app in ('customer', 'vendor', 'store', 'driver'));
''')

p.replace_once('CLAUDE.md',
'''- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor, apps/store (Kitchen / BackStore), apps/web.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, i18n, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app is apps/store.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: http://localhost:3001/ (the website, started with `npm --workspace @lelelolo/web run dev`).
''',
'''- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor, apps/store (Kitchen / BackStore), apps/driver (Driver app), apps/web.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, i18n, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app is apps/store, the Driver app is apps/driver.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: http://localhost:3001/ (the website, started with `npm --workspace @lelelolo/web run dev`).
''')

p.replace_once('apps/vendor/app/(tabs)/_layout.tsx',
'''import { useAuth, useInbox } from '../../src/state/AuthProvider';
import { useDriverMode } from '../../src/state/driverMode';

''',
'''import { useAuth, useInbox } from '../../src/state/AuthProvider';
import { useIsDriver } from '../../src/state/isDriver';

''')

p.replace_once('apps/vendor/app/(tabs)/_layout.tsx',
'''  const { items, reload } = useInbox();
  const isDriver = Boolean(useDriverMode()); // Driver mode shows only Home, Orders and Account
  // Keep the unread count fresh: when the tabs come back into view (after a chat) and when the vendor switches tab.
''',
'''  const { items, reload } = useInbox();
  const isDriver = useIsDriver() === true; // a driver works in the Driver app; here only Home (which says so) and Account are left
  // Keep the unread count fresh: when the tabs come back into view (after a chat) and when the vendor switches tab.
''')

p.replace_once('apps/vendor/app/(tabs)/_layout.tsx',
'''      <Tabs.Screen name="requests" options={{ href: isDriver ? null : undefined, title: t('tab.jobs'), headerTitle: t('vh.requests'), tabBarIcon: tabIcon('flash', 'flash-outline') }} />
      <Tabs.Screen name="orders" options={{ title: t('tab.orders'), tabBarIcon: tabIcon('receipt', 'receipt-outline') }} />
      <Tabs.Screen name="messages" options={{ href: isDriver ? null : undefined, title: t('tab.messages'), tabBarIcon: tabIcon('chatbubbles', 'chatbubbles-outline'), tabBarBadge: unread > 0 ? (unread > 99 ? '99+' : unread) : undefined }} />
''',
'''      <Tabs.Screen name="requests" options={{ href: isDriver ? null : undefined, title: t('tab.jobs'), headerTitle: t('vh.requests'), tabBarIcon: tabIcon('flash', 'flash-outline') }} />
      <Tabs.Screen name="orders" options={{ href: isDriver ? null : undefined, title: t('tab.orders'), tabBarIcon: tabIcon('receipt', 'receipt-outline') }} />
      <Tabs.Screen name="messages" options={{ href: isDriver ? null : undefined, title: t('tab.messages'), tabBarIcon: tabIcon('chatbubbles', 'chatbubbles-outline'), tabBarBadge: unread > 0 ? (unread > 99 ? '99+' : unread) : undefined }} />
''')

p.replace_once('apps/vendor/app/(tabs)/account.tsx',
'''import { useApis, useAuth, useBetaInfo, useNotifications } from '../../src/state/AuthProvider';
import { useDriverMode } from '../../src/state/driverMode';
import { useSignOut } from '../../src/state/PushRegistration';
''',
'''import { useApis, useAuth, useBetaInfo, useNotifications } from '../../src/state/AuthProvider';
import { useIsDriver } from '../../src/state/isDriver';
import { useSignOut } from '../../src/state/PushRegistration';
''')

p.replace_once('apps/vendor/app/(tabs)/account.tsx',
'''  const beta = useBetaInfo();
  const isDriver = Boolean(useDriverMode()); // a driver has no shop, so the shop entries are hidden
  const [founding, setFounding] = useState(false);
''',
'''  const beta = useBetaInfo();
  const isDriver = useIsDriver() === true; // a driver has no shop, so the shop entries are hidden
  const [founding, setFounding] = useState(false);
''')

p.replace_once('apps/vendor/app/(tabs)/index.tsx',
'''import { blockerText, publishBlockers, type PublishBlocker } from '@lelelolo/vendor-core';
import { DriverHome } from '../../src/components/DriverHome';
import { TeamJoinOffer } from '../../src/components/TeamJoinOffer';
import { VendorWidgetView } from '../../src/home/VendorWidgets';
import { useAuth, useHomeWidgets } from '../../src/state/AuthProvider';
import { useDriverMode } from '../../src/state/driverMode';
import { useVendor } from '../../src/state/VendorProvider';
''',
'''import { blockerText, publishBlockers, type PublishBlocker } from '@lelelolo/vendor-core';
import { DriverAppNotice } from '../../src/components/DriverAppNotice';
import { VendorWidgetView } from '../../src/home/VendorWidgets';
import { useAuth, useHomeWidgets } from '../../src/state/AuthProvider';
import { useIsDriver } from '../../src/state/isDriver';
import { useVendor } from '../../src/state/VendorProvider';
''')

p.replace_once('apps/vendor/app/(tabs)/index.tsx',
'''  const { state, sync } = useVendor();
  const driver = useDriverMode();
  const widgets = visibleWidgets(useHomeWidgets('vendor'), VENDOR_WIDGETS);
''',
'''  const { state, sync } = useVendor();
  const isDriver = useIsDriver() === true;
  const widgets = visibleWidgets(useHomeWidgets('vendor'), VENDOR_WIDGETS);
''')

p.replace_once('apps/vendor/app/(tabs)/index.tsx',
'''  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  if (driver) return <DriverHome info={driver} />;

''',
'''  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  if (isDriver) return <DriverAppNotice />;

''')

p.replace_once('apps/vendor/app/(tabs)/index.tsx',
'''        {status === 'unconfigured' ? <Card><Text style={{ ...nativeText.body }}>{t('vh.unconfigured')}</Text></Card> : null}
        {status === 'signed_in' ? <TeamJoinOffer /> : null}
        {blockers.length > 0 ? (
''',
'''        {status === 'unconfigured' ? <Card><Text style={{ ...nativeText.body }}>{t('vh.unconfigured')}</Text></Card> : null}
        {blockers.length > 0 ? (
''')

p.replace_once('apps/vendor/app/_layout.tsx',
'''          <Stack.Screen name="team" options={{ title: t('team.title') }} />
          <Stack.Screen name="team/[token]" options={{ title: t('team.title') }} />
        </Stack>
''',
'''          <Stack.Screen name="team" options={{ title: t('team.title') }} />
        </Stack>
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { canProposeExtra, driverActions, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
''',
'''import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { canProposeExtra, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''import { choosePhoto, currentPosition } from '../../src/state/device';
import { useApis, useAuth, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';
import { AssignOrder } from '../../src/components/AssignOrder';
import { JobCustomer } from '../../src/components/JobCustomer';
import { OrderTrust } from '../../src/components/OrderTrust';
''',
'''import { choosePhoto, currentPosition } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';
import { AssignOrder } from '../../src/components/AssignOrder';
import { OrderTrust } from '../../src/components/OrderTrust';
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''  const apis = useApis();
  const { userId } = useAuth();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
''',
'''  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  // Someone who is not the order's vendor but can open it is the Team driver it was assigned to (Driver mode).
  const isDriver = userId !== null && order.vendorId !== userId;
  const actions = (isDriver ? driverActions : vendorActions)(order.status, order.proofPhotoCount);
  return (
''',
'''  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  const actions = vendorActions(order.status, order.proofPhotoCount);
  return (
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      {isDriver ? <JobCustomer orderId={order.id} /> : <AssignOrder order={order} onChanged={() => { void reload(); }} />}
      {actions.length > 0 ? (
''',
'''      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      <AssignOrder order={order} onChanged={() => { void reload(); }} />
      {actions.length > 0 ? (
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''      ) : null}
      {!isDriver && canProposeExtra(order.status) ? (
        <Card>
''',
'''      ) : null}
      {canProposeExtra(order.status) ? (
        <Card>
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      <OrderTrust order={order} driver={isDriver} onChanged={() => { void reload(); }} />
      {!isDriver && order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}
      {isDriver
        ? <Button label={t('safety.openFromOrder')} variant="secondary" onPress={() => router.push({ pathname: '/safety', params: { order: order.id } })} />
        : <Safety otherUserId={order.customerId} orderId={order.id} />}
      {!isDriver && conversationId ? <Button label={t('vd.chatCustomer')} variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
    </Screen>
''',
'''      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      <OrderTrust order={order} onChanged={() => { void reload(); }} />
      {order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}
      <Safety otherUserId={order.customerId} orderId={order.id} />
      {conversationId ? <Button label={t('vd.chatCustomer')} variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
    </Screen>
''')

p.replace_once('apps/vendor/app/team.tsx',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, type MyTeamView } from '@lelelolo/types';
import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
''',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { driverAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, type MyTeamView } from '@lelelolo/types';
import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
''')

p.replace_once('apps/vendor/app/team.tsx',
'''/** What the QR code and the shared message carry: the website page when the web address is set (a phone camera opens it), else the app link. */
const linkFor = (token: string): string => (WEB_URL ? teamInviteLink(WEB_URL, token) : partnerAppTeamUrl(token));

''',
'''/** What the QR code and the shared message carry: the website page when the web address is set (a phone camera opens it), else the app link. */
const linkFor = (token: string): string => (WEB_URL ? teamInviteLink(WEB_URL, token) : driverAppTeamUrl(token));

''')

p.replace_once('apps/vendor/src/components/OrderTrust.tsx',
'''/** Vendor side of trust: enter the customer's code, and mark the payment as received. */
export const OrderTrust = ({ order, onChanged, driver = false }: { order: OrderView; onChanged: () => void; driver?: boolean }) => {
  const apis = useApis();
''',
'''/** Vendor side of trust: enter the customer's code, and mark the payment as received. */
export const OrderTrust = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {
  const apis = useApis();
''')

p.replace_once('apps/vendor/src/components/OrderTrust.tsx',
'''  const after = async (job: Promise<{ ok: boolean; message?: string }>) => { const r = await job; if (r.ok) onChanged(); return r; };
  // A driver only enters the completion code; payment, cancellation notes and disputes belong to the vendor.
  if (driver) return <CompletionCard role="vendor" order={order} code={null} onConfirm={(code) => after(apis.trust.confirmCompletion(order.id, code ?? ''))} />;
  return (
''',
'''  const after = async (job: Promise<{ ok: boolean; message?: string }>) => { const r = await job; if (r.ok) onChanged(); return r; };
  return (
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''import { useApis, useAuth } from './AuthProvider';
import { useDriverMode, useDriverModeLoader } from './driverMode';

''',
'''import { useApis, useAuth } from './AuthProvider';
import { useIsDriver, useIsDriverLoader } from './isDriver';

''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  const apis = useApis();
  useDriverModeLoader();
  const driverMode = useDriverMode(); // null = not a driver. A driver has no shop of their own, so nothing is saved for them.
  const enabled = status === 'signed_in' && apis !== null && userId !== null && driverMode === null;
  const [saving, setSaving] = useState(false);
''',
'''  const apis = useApis();
  useIsDriverLoader();
  const isDriver = useIsDriver(); // undefined = not known yet. A driver has no shop of their own, so nothing is saved for them.
  const enabled = status === 'signed_in' && apis !== null && userId !== null && isDriver === false;
  const [saving, setSaving] = useState(false);
''')

p.replace_once('apps/web/src/app/team/[token]/page.tsx',
'''import { useParams } from 'next/navigation';
import { TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, partnerAppTeamUrl, toTeamInvitePreview } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''',
'''import { useParams } from 'next/navigation';
import { TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, driverAppTeamUrl, toTeamInvitePreview } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''')

p.replace_once('apps/web/src/app/team/[token]/page.tsx',
'''
/** What a person sees after scanning a Team invitation QR code with the phone camera. No sign-in. Opens the partner app, where they tap Join Team. */
export default function TeamInvitePage() {
''',
'''
/** What a person sees after scanning a Team invitation QR code with the phone camera. No sign-in. Opens the Driver app, where they tap Join Team. */
export default function TeamInvitePage() {
''')

p.replace_once('apps/web/src/app/team/[token]/page.tsx',
'''      <H1>{shop.trim() === '' ? 'You are invited to join a Team' : `${shop} invites you to join its Team`}</H1>
      <Muted>Open the partner app, sign in with your phone number, then tap Join Team on the home screen. You will work as a driver for this shop.</Muted>
      <Row>
        <a href={partnerAppTeamUrl(token)}><Button label="Open the partner app" /></a>
      </Row>
      <Muted>No app yet? Install the lelelolo partner app from your app store, then open this page again.</Muted>
    </Stack>
''',
'''      <H1>{shop.trim() === '' ? 'You are invited to join a Team' : `${shop} invites you to join its Team`}</H1>
      <Muted>Open the Driver app, sign in with your phone number, then tap Join Team on the home screen. You will work as a driver for this shop.</Muted>
      <Row>
        <a href={driverAppTeamUrl(token)}><Button label="Open the Driver app" /></a>
      </Row>
      <Muted>No app yet? Install the Lelelolo Driver app from your app store, then open this page again.</Muted>
    </Stack>
''')

p.replace_once('docs/MASTER_PLAN.md',
'''
Status: draft for approval · Last updated 2026-12-31 (Kitchen / BackStore has a Declined list and lists that fold; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''',
'''
Status: draft for approval · Last updated 2026-12-31 (a separate Driver app, freelance drivers moved forward; Kitchen / BackStore has a Declined list and lists that fold; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''')

p.replace_once('docs/MASTER_PLAN.md',
'''
**Non-goals for launch:** in-app card payments, platform drivers, event ticketing, pay-per-question experts, advanced franchise tools, affiliate payouts, and open selling by anyone. All of these are planned in later releases.

''',
'''
**Non-goals for launch:** in-app card payments, event ticketing, pay-per-question experts, advanced franchise tools, affiliate payouts, and open selling by anyone. All of these are planned in later releases. (Platform drivers left this list on 2026-12-31: the user wants freelance drivers in the Driver app, see section 14.)

''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
| **Driver** | Delivers or travels for a vendor. Either a member of the vendor's own team, assigned by the vendor (Release 1.5), or a freelance platform driver hired per job (Release 4). Uses driver mode in the vendor app (see the open decision in section 14). |
| **Affiliate / Reseller** | Earns commission from referral codes, with single-level rates set by Master. Simple affiliate program with manual payouts in Release 1.1; resellers and automatic payouts in Release 6. |
''',
'''| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
| **Driver** | Delivers or travels for a vendor. Either a member of the vendor's own team, assigned by the vendor (Release 1.5), or a freelance platform driver hired per job (moved forward from Release 4, see section 14). Uses the **Driver app**. |
| **Affiliate / Reseller** | Earns commission from referral codes, with single-level rates set by Master. Simple affiliate program with manual payouts in Release 1.1; resellers and automatic payouts in Release 6. |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''### Who uses what
Four products in total: the **customer app** and the **vendor app** (both mobile), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, built with Manual the same day).

''',
'''### Who uses what
Five products in total: the **customer app**, the **vendor app** and the **Driver app** (all mobile; the Driver app was decided and built for Team drivers on 2026-12-31), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, built with Manual the same day).

''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Vendor** | Vendor app | Shop, catalog, schedule, jobs, chat, On my way, proof photos, earnings, Team |
| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings; the only amount they see is the cash to collect on a pickup |
''',
'''| **Vendor** | Vendor app | Shop, catalog, schedule, jobs, chat, On my way, proof photos, earnings, Team |
| **Driver** | Driver app | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings; the only amount they see is the cash to collect on a pickup |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |
| **Team**, **Driver mode**, **Invite a driver**, **Assign** | Vendor app: the vendor's own drivers (Account tab entry and screen), what a driver sees, the invite button, the order button | Vendor row (line 45) and Release 1.5 "Vendor's own drivers and team" (line 234). Approved by the user 2026-12-15 |
| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | Approved 2026-12-15 ("go") |
''',
'''| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |
| **Driver app** | The app for drivers only (apps/driver): Join Team, Your jobs, On my way with the live pin, photos, the customer's code, Safety Centre. It replaced Driver mode in the vendor app | Section 14, Driver app; decided and named by the user 2026-12-31; built for Team drivers |
| **Team**, **Invite a driver**, **Assign** | Vendor app: the vendor's own drivers (Account tab entry and screen), the invite button, the order button | Vendor row (line 45) and Release 1.5 "Vendor's own drivers and team" (line 234). Approved by the user 2026-12-15 |
| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | Approved 2026-12-15 ("go") |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''  - **Customer app:** Look Around, shops and cart, Request now, booking, live tracking of the vendor, chat, reviews, rewards and contests. No background location, which keeps store review simpler.
  - **Vendor app (partner app):** shop and catalog management, schedule and online/offline switch, Request now job alerts, orders, chat, On my way with background location, proof of delivery, earnings, coupons, contests, invites, Pro tools and Team. **Driver mode lives in the vendor app:** team drivers (Release 1.5) and platform drivers (Release 4) sign in with their own phone number and see only jobs assigned to them. (A separate driver app is an open question; see section 14.)
  - One login system for both: the same phone number works in both apps for someone who is both a customer and a vendor. Separate store listings, icons and push setups.
''',
'''  - **Customer app:** Look Around, shops and cart, Request now, booking, live tracking of the vendor, chat, reviews, rewards and contests. No background location, which keeps store review simpler.
  - **Vendor app (partner app):** shop and catalog management, schedule and online/offline switch, Request now job alerts, orders, chat, On my way with background location, proof of delivery, earnings, coupons, contests, invites, Pro tools and Team. Someone who signs in here with a driver's phone number is sent to the Driver app.
  - **Driver app (apps/driver, decided 2026-12-31):** team drivers sign in with their own phone number, tap Join Team and see only jobs assigned to them; freelance platform drivers come next (section 14).
  - One login system for both: the same phone number works in both apps for someone who is both a customer and a vendor. Separate store listings, icons and push setups.
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- Group chat screens: name and photo, roles, invite by link or QR, mute, leave, and moderation. Groups start with a 200-member limit.
- **Vendor's own drivers and team (Vendor Pro "Team"):** vendors invite their staff or drivers by phone or QR into driver mode; assign each order to themselves or a team member; team members see only jobs assigned to them; the customer sees the assigned driver's name, photo and live pin; the vendor sees the team on a map with busy/free status and completed jobs; same proof of delivery.

''',
'''- Group chat screens: name and photo, roles, invite by link or QR, mute, leave, and moderation. Groups start with a 200-member limit.
- **Vendor's own drivers and team (Vendor Pro "Team"):** vendors invite their staff or drivers by phone or QR into the Driver app; assign each order to themselves or a team member; team members see only jobs assigned to them; the customer sees the assigned driver's name, photo and live pin; the vendor sees the team on a map with busy/free status and completed jobs; same proof of delivery.

''')

p.replace_once('docs/MASTER_PLAN.md',
'''- A simple affiliate program in Release 1.1, with manual monthly payouts.
- Three products: a customer app and a vendor app (both mobile, with driver mode inside the vendor app for now), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30 (apps/store).
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).
''',
'''- A simple affiliate program in Release 1.1, with manual monthly payouts.
- Three products: a customer app and a vendor app (both mobile), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30 (apps/store), and a fifth, the Driver app, on 2026-12-31 (apps/driver).
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- White-label at launch means branding inside the shared app and web; separate store apps only as a later premium add-on.
- Vendor's own drivers in Release 1.5 (hiring platform drivers stays in Release 4).
- Every vendor gets the shop front, cart and web shop page; Pro adds shop themes and stats.
''',
'''- White-label at launch means branding inside the shared app and web; separate store apps only as a later premium add-on.
- Vendor's own drivers in Release 1.5 (hiring platform drivers was in Release 4 and was moved forward on 2026-12-31).
- Every vendor gets the shop front, cart and web shop page; Pro adds shop themes and stats.
''')

p.replace_once('docs/MASTER_PLAN.md',
'''## 14. Open decisions (not decided yet)
- **Driver app.** Today this document puts driver mode inside the vendor app. An earlier conversation said a separate driver app is also needed. Options: (1) driver mode inside the vendor app; (2) driver mode first, a standalone driver app later; (3) a separate driver app from the start. Recommendation: option 2. Drivers only appear from Release 1.5 (a vendor's own team) and Release 4 (platform drivers), so the beta doesn't need one, and a standalone app can later reuse the shared tracking, proof-of-delivery and login code. **Decided 2026-12-15 by the user: option 2.** Driver mode is built inside the vendor app first (team drivers, Release 1.5); a standalone driver app comes later only if needed. Platform drivers (Release 4) stay after launch.
- **Before or after the Bangkok launch?** Which of the 2026-12-30 additions (restaurant tools, Kitchen / BackStore, Franchise control, supermarket tools) must be ready for the first launch is not decided. Services and Products is.
''',
'''## 14. Open decisions (not decided yet)
- **Driver app. DECIDED 2026-12-31 by the user:** a separate Driver app now, for the shop's own drivers and for freelance drivers (this replaces the decision of 2026-12-15 to keep driver mode inside the vendor app). Build order: 1 the Driver app with the finished driver screens, driver mode taken out of the vendor app (built 2026-12-31); 2 a ring for a new job, job cards, map and directions to the customer; 3 freelance sign-up with vehicle and documents, approved by the Master or Franchise on the website; 4 Online / Offline and Find a driver; 5 driver earnings. **Still open, before step 3:** who holds the cash (proposal: the driver pays the shop at pickup, collects the full amount from the customer and keeps the delivery fee); the place of an online driver is needed to find the nearest one but may never be shown outside an active order (section 2); Thai labour-status and insurance rules (Release 4) need a lawyer's answer; Find a driver is also Lalamove's button (proposal: own drivers first, Lalamove second).
- **Before or after the Bangkok launch?** Which of the 2026-12-30 additions (restaurant tools, Kitchen / BackStore, Franchise control, supermarket tools) must be ready for the first launch is not decided. Services and Products is.
''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322), the button Close Empty Tab (323), a big queue number per order (325). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
''',
'''## Current position
- Driver app, step 1 of 5 (2026-12-31, patch 328, migration 0115 NOT yet applied to TEST; it only lets the app save a push token): new app apps/driver (port 8084) with the driver screens that were in the vendor app; Driver mode is gone from the vendor app. A whole delivery (Assign and Ready in Kitchen / BackStore, On my way with the live pin, Arrived, photo, wrong and right code, done), Join Team and Leave Team ran in a browser against a local database; not yet on a phone. GAP for step 2: a driver sees the customer's name but not the place, and a new job does not ring. Steps 2 to 5 and the open questions: MASTER_PLAN section 14.
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322), the button Close Empty Tab (323), a big queue number per order (325). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
''')

p.replace_once('docs/STATUS.md',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: finish checklist items 96, 97 and 98; then Lalamove, then Auto.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: apply migration 0115 to TEST (needs the user's OK), npm install, build the Driver app, checklist item 99; Driver app steps 2 to 5; checklist items 96, 97 and 98; then Lalamove, then Auto.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''')

p.replace_once('docs/STATUS.md',
'''## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). DECIDED 2026-12-15 by the user: option 2. Nothing driver-specific is built yet; it may now be built, inside the vendor app.
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.
''',
'''## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). DECIDED 2026-12-15 by the user: option 2; CHANGED 2026-12-31 by the user: a separate Driver app now, also for freelance drivers (MASTER_PLAN section 14).
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''74. [ ] Website: sign-in, No access, Affiliate, Terms/Privacy pages and dialogs keep their widths; the shop page logo is the same size; category icon rows and the franchise payment rows are spaced as before.
97. [ ] Road route (needs your steps: turn on Google Routes API, make a key limited to it, store it as the Supabase secret GOOGLE_ROUTES_API_KEY, deploy the function route-eta; never paste the key in chat): website, Country settings, Thailand: switch Show road route on order page on, limit 200, Save basics. Phone: a Customer with an order that the Vendor has set On my way, open the order: the map line follows the roads (not straight), the card shows the road distance and minutes with the note that it follows the roads. Move the Vendor about 300 m: the line and time update within a minute. Switch it off on the website: the straight line and the rough estimate come back. Set the limit to 1: after one request the straight line is used. Thai text: no cut-off words.
''',
'''74. [ ] Website: sign-in, No access, Affiliate, Terms/Privacy pages and dialogs keep their widths; the shop page logo is the same size; category icon rows and the franchise payment rows are spaced as before.
99. [ ] Driver app (npm install; copy apps/vendor/.env to apps/driver/.env; bash scripts/dev-driver-build.sh; migration 0115 on TEST for notifications): Vendor app, Team: Invite a driver with a second phone number. Driver app: sign in with it: the invitation shows, tap Join Team. Kitchen / BackStore: accept a delivery, Assign that driver, press Ready. Driver app: the job is in Your jobs; press On my way: the customer sees the moving pin; I have arrived: the pin is gone; Start work, add a proof photo, a wrong code is refused, the right one is accepted, Mark as done. No Cancel, chat or payment buttons. Account: Leave Team is on the jobs screen. Vendor app, signed in as the driver: only a note with Open the Driver app.
97. [ ] Road route (needs your steps: turn on Google Routes API, make a key limited to it, store it as the Supabase secret GOOGLE_ROUTES_API_KEY, deploy the function route-eta; never paste the key in chat): website, Country settings, Thailand: switch Show road route on order page on, limit 200, Save basics. Phone: a Customer with an order that the Vendor has set On my way, open the order: the map line follows the roads (not straight), the card shows the road distance and minutes with the note that it follows the roads. Move the Vendor about 300 m: the line and time update within a minute. Switch it off on the website: the straight line and the rough estimate come back. Set the limit to 1: after one request the straight line is used. Thai text: no cut-off words.
''')

p.replace_once('packages/db-tests/src/assignOrders.test.ts',
'''
describe('Driver mode: what a driver sees and does', () => {
  it('sees nothing until assigned, then only that order with its items and exact location', async () => {
''',
'''
describe('Driver app: what a driver sees and does', () => {
  it('sees nothing until assigned, then only that order with its items and exact location', async () => {
''')

p.replace_once('packages/db-tests/src/driverPush.test.ts',
'''const outbox = async (user: string) => (await db.query<Out>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, body, data from push_outbox where user_id = '${user}' order by created_at, title`)).rows;
const token = (user: string, name: string) => db.exec(`insert into device_push_tokens (user_id, token, platform, app) values ('${user}', 'ExponentPushToken[${name}]', 'ios', 'vendor')`);

''',
'''const outbox = async (user: string) => (await db.query<Out>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, body, data from push_outbox where user_id = '${user}' order by created_at, title`)).rows;
const token = (user: string, app: 'vendor' | 'driver') => as(db, user, `select public.register_push_token('ExponentPushToken[${app}]', 'ios', '${app}')`);

''')

p.replace_once('packages/db-tests/src/harness.ts',
'''  await db.exec(migration('0114_declined_list.sql'));
  await db.exec(`
''',
'''  await db.exec(migration('0114_declined_list.sql'));
  await db.exec(migration('0115_driver_app_push.sql'));
  await db.exec(`
''')

p.replace_once('packages/i18n/src/coverage.test.ts',
'''const SCANNED = [
  'apps/customer/app', 'apps/customer/src', 'apps/vendor/app', 'apps/vendor/src', 'apps/store/app', 'apps/store/src',
  'packages/ui/src', 'packages/supabase/src', 'packages/types/src', 'packages/vendor-core/src', 'packages/discovery/src',
''',
'''const SCANNED = [
  'apps/customer/app', 'apps/customer/src', 'apps/vendor/app', 'apps/vendor/src', 'apps/store/app', 'apps/store/src', 'apps/driver/app', 'apps/driver/src',
  'packages/ui/src', 'packages/supabase/src', 'packages/types/src', 'packages/vendor-core/src', 'packages/discovery/src',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'team.title': 'Team',
  'team.hint': 'Invite your drivers here. They sign in to this app with their own phone and join your Team. Team is a Pro tool.',
  'team.invite': 'Invite a driver',
''',
'''  'team.title': 'Team',
  'team.hint': 'Invite your drivers here. They sign in to the Driver app with their own phone and join your Team. Team is a Pro tool.',
  'team.invite': 'Invite a driver',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'team.cancelInvite': 'Cancel invitation',
  'team.qrHelp': 'The driver scans this with the phone camera, installs the partner app if needed, signs in and taps Join Team.',
  'team.inviteMade': 'Invitation created.',
''',
'''  'team.cancelInvite': 'Cancel invitation',
  'team.qrHelp': 'The driver scans this with the phone camera, installs the Driver app if needed, signs in and taps Join Team.',
  'team.inviteMade': 'Invitation created.',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'team.link.help': 'Sign in with your phone number, then tap Join Team on the home screen.',
  'driver.title': 'Driver mode',
  'driver.worksFor': 'You work as a driver for {{shop}}.',
''',
'''  'team.link.help': 'Sign in with your phone number, then tap Join Team on the home screen.',
  'driver.noTeam': 'You are not on a Team yet',
  'driver.noTeamHelp': 'Ask the shop to invite this phone number: vendor app, Team, Invite a driver. The invitation then shows here.',
  'driver.useApp': 'You work as a driver',
  'driver.useAppHelp': 'Your jobs are in the Driver app. Sign in there with the same phone number.',
  'driver.openApp': 'Open the Driver app',
  'driver.appMissing': 'The Driver app is not on this phone yet. Install it first.',
  'driver.worksFor': 'You work as a driver for {{shop}}.',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'team.title': 'ทีม',
  'team.hint': 'เชิญคนขับของคุณที่นี่ พวกเขาเข้าสู่ระบบแอปนี้ด้วยโทรศัพท์ของตัวเองและเข้าร่วมทีมของคุณ ทีมเป็นเครื่องมือของ Pro',
  'team.invite': 'เชิญคนขับ',
''',
'''  'team.title': 'ทีม',
  'team.hint': 'เชิญคนขับของคุณที่นี่ พวกเขาเข้าสู่ระบบแอปคนขับด้วยโทรศัพท์ของตัวเองและเข้าร่วมทีมของคุณ ทีมเป็นเครื่องมือของ Pro',
  'team.invite': 'เชิญคนขับ',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'team.cancelInvite': 'ยกเลิกคำเชิญ',
  'team.qrHelp': 'คนขับสแกนด้วยกล้องโทรศัพท์ ติดตั้งแอปพาร์ทเนอร์หากยังไม่มี เข้าสู่ระบบ แล้วแตะเข้าร่วมทีม',
  'team.inviteMade': 'สร้างคำเชิญแล้ว',
''',
'''  'team.cancelInvite': 'ยกเลิกคำเชิญ',
  'team.qrHelp': 'คนขับสแกนด้วยกล้องโทรศัพท์ ติดตั้งแอปคนขับหากยังไม่มี เข้าสู่ระบบ แล้วแตะเข้าร่วมทีม',
  'team.inviteMade': 'สร้างคำเชิญแล้ว',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'team.link.help': 'เข้าสู่ระบบด้วยเบอร์โทรของคุณ แล้วแตะเข้าร่วมทีมที่หน้าหลัก',
  'driver.title': 'โหมดคนขับ',
  'driver.worksFor': 'คุณทำงานเป็นคนขับให้ {{shop}}',
''',
'''  'team.link.help': 'เข้าสู่ระบบด้วยเบอร์โทรของคุณ แล้วแตะเข้าร่วมทีมที่หน้าหลัก',
  'driver.noTeam': 'คุณยังไม่ได้อยู่ในทีม',
  'driver.noTeamHelp': 'ให้ร้านเชิญเบอร์โทรนี้: แอปผู้ขาย ทีม เชิญคนขับ แล้วคำเชิญจะแสดงที่นี่',
  'driver.useApp': 'คุณทำงานเป็นคนขับ',
  'driver.useAppHelp': 'งานของคุณอยู่ในแอปคนขับ เข้าสู่ระบบที่นั่นด้วยเบอร์โทรเดิม',
  'driver.openApp': 'เปิดแอปคนขับ',
  'driver.appMissing': 'ยังไม่มีแอปคนขับในโทรศัพท์นี้ กรุณาติดตั้งก่อน',
  'driver.worksFor': 'คุณทำงานเป็นคนขับให้ {{shop}}',
''')

p.replace_once('packages/supabase/src/push.ts',
'''};
export type PushApp = 'customer' | 'vendor' | 'store';
/** The phone's language code. The database saves it only when the Master switched that language on, otherwise English. */
''',
'''};
export type PushApp = 'customer' | 'vendor' | 'store' | 'driver';
/** The phone's language code. The database saves it only when the Master switched that language on, otherwise English. */
''')

p.replace_once('packages/supabase/src/pushTap.test.ts',
'''    expect(notificationTarget('store', { orderId: B })).toBe('/'); // Kitchen / BackStore has one screen
    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();
''',
'''    expect(notificationTarget('store', { orderId: B })).toBe('/'); // Kitchen / BackStore has one screen
    expect(notificationTarget('driver', { orderId: B })).toBe(`/orders/${B}`); // the Driver app has only jobs
    expect(notificationTarget('driver', { conversationId: B, requestId: B })).toBeNull();
    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();
''')

p.replace_once('packages/supabase/src/pushTap.ts',
'''  const d = data as Record<string, unknown>;
  const conversation = idOf(d['conversationId']);
''',
'''  const d = data as Record<string, unknown>;
  if (app === 'driver') { const job = idOf(d['orderId']); return job ? `/orders/${job}` : null; } // a driver has only jobs
  const conversation = idOf(d['conversationId']);
''')

p.replace_once('packages/supabase/src/team.ts',
'''
/** The vendor's Team and Driver mode (migration 0046). Both tables are closed; everything goes through database functions. */
export const createTeamApi = (client: SupabaseClient) => {
''',
'''
/** The vendor's Team and its drivers (migration 0046). Both tables are closed; everything goes through database functions. */
export const createTeamApi = (client: SupabaseClient) => {
''')

p.replace_once('packages/types/src/team.test.ts',
'''import { describe, expect, it } from 'vitest';
import { DriverInfoRowSchema, MyTeamRowSchema, partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, toDriverInfoView, toMyTeamView } from './team';

''',
'''import { describe, expect, it } from 'vitest';
import { DriverInfoRowSchema, MyTeamRowSchema, driverAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, toDriverInfoView, toMyTeamView } from './team';

''')

p.replace_once('packages/types/src/team.test.ts',
'''    expect(teamInviteLink('https://x.test/', '0123456789abcdef')).toBe('https://x.test/team/0123456789abcdef');
    expect(partnerAppTeamUrl('0123456789abcdef')).toBe('lelelolo-partner://team/0123456789abcdef');
  });
''',
'''    expect(teamInviteLink('https://x.test/', '0123456789abcdef')).toBe('https://x.test/team/0123456789abcdef');
    expect(driverAppTeamUrl('0123456789abcdef')).toBe('lelelolo-driver://team/0123456789abcdef');
  });
''')

p.replace_once('packages/types/src/team.ts',
'''/** Opens the vendor app on the Team invitation when it is installed (the vendor app's own address scheme). */
export const partnerAppTeamUrl = (token: string): string => `lelelolo-partner://team/${token}`;

''',
'''/** Opens the vendor app on the Team invitation when it is installed (the vendor app's own address scheme). */
export const DRIVER_APP_URL = 'lelelolo-driver://';
export const driverAppTeamUrl = (token: string): string => `${DRIVER_APP_URL}team/${token}`;

''')

p.replace_once('readme.txt',
'''Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer, vendor and Kitchen / BackStore apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

''',
'''Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer, vendor, Driver and Kitchen / BackStore apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

''')

p.replace_once('readme.txt',
'''  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor app, with Driver mode for the drivers of a Team (Expo Router)
  apps/store         Kitchen / BackStore app for tablets: order lists, ring, Assign, pickup (Expo Router; bash scripts/dev-store-build.sh, port 8083)
''',
'''  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor app (Expo Router)
  apps/driver        Driver app for the drivers of a Team: Join Team, jobs, live pin, photos, code (Expo Router; bash scripts/dev-driver-build.sh, port 8084)
  apps/store         Kitchen / BackStore app for tablets: order lists, ring, Assign, pickup (Expo Router; bash scripts/dev-store-build.sh, port 8083)
''')

p.replace_once('readme.txt',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0114. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0115. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''')

p.replace_once('readme.txt',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0114 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0115 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''')

p.replace_once('readme.txt',
'''  8. Kitchen / BackStore: on the website open Categories and switch Restaurant on for food categories. In the vendor app open Team and press Invite shop staff with a phone number. Copy apps/vendor/.env to apps/store/.env, run npm install, build with bash scripts/dev-store-build.sh, sign in with that number and tap Join shop.

''',
'''  8. Kitchen / BackStore: on the website open Categories and switch Restaurant on for food categories. In the vendor app open Team and press Invite shop staff with a phone number. Copy apps/vendor/.env to apps/store/.env, run npm install, build with bash scripts/dev-store-build.sh, sign in with that number and tap Join shop.
  9. Driver app: copy apps/vendor/.env to apps/driver/.env, run npm install, build with bash scripts/dev-driver-build.sh. In the vendor app open Team and press Invite a driver with a phone number; sign in to the Driver app with it and tap Join Team. Give the driver an order with Assign (Kitchen / BackStore or vendor app).

''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: a big number on each New and Preparing order shows its place in the queue; it moves up when an order before it is Ready. Orders placed at the same moment no longer swap places (patch 325).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  New app: Driver app (apps/driver, patch 328, migration 0115 not yet applied to TEST): the driver screens of the vendor app have their own app: Join Team, Your jobs, On my way with the live pin, photos, the customer's code, Safety Centre, Account. Run npm install after this change.
  2026-12-31  The vendor app has no Driver mode any more; someone who signs in there with a driver's phone number is sent to the Driver app. Team invitations (QR code, link, website page) open the Driver app.
  2026-12-31  Kitchen / BackStore: a big number on each New and Preparing order shows its place in the queue; it moves up when an order before it is Ready. Orders placed at the same moment no longer swap places (patch 325).
''')

p.replace_once('scripts/names_rules.py',
'''SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src", "apps/store/app", "apps/store/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "apps/store/app.json", "docs/STATUS.md",
]
''',
'''SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src", "apps/store/app", "apps/store/src", "apps/driver/app", "apps/driver/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "apps/store/app.json", "apps/driver/app.json", "docs/STATUS.md",
]
''')

p.apply()
for rel in GONE:
    f = ROOT / rel
    if f.exists():
        to = ROOT / ".patch-backups" / "_to_delete" / "328_driver_app" / rel
        to.parent.mkdir(parents=True, exist_ok=True)
        os.replace(f, to)
        print("moved away ", rel)
