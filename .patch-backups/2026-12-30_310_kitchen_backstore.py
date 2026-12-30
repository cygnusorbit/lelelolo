"""Patch 310 - Kitchen / BackStore with Manual (apps/store, migration 0113), Shop staff, the Restaurant switch; plan, status, changelog, readme and checklist.
Follows docs/MASTER_PLAN.md section 7, "Kitchen / BackStore", and "Who uses what", Shop staff. Pattern: Team (0046) and Assign (0048).
Migration 0113 is only written, not applied. Run npm install afterwards (new workspace apps/store, expo-av).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_310_kitchen_backstore.py"""
import base64
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import ROOT, Patch

p = Patch('310_kitchen_backstore')

p.create('apps/store/app.config.js', '''// Reads app.json and adds the notification plugin only when ENABLE_PUSH=1 (set it after the paid Apple Developer Program and Firebase file exist).
// The plugin adds Apple's push entitlement, which a free Apple account cannot sign, so a normal build leaves it out.
module.exports = ({ config }) => ({
  ...config,
  plugins: [...(config.plugins ?? []), ...(process.env.ENABLE_PUSH === '1' ? ['expo-notifications'] : [])],
});
''')

p.create('apps/store/app.json', '''{
  "expo": {
    "name": "Lelelolo Kitchen / BackStore",
    "slug": "lelelolo-store",
    "scheme": "lelelolo-store",
    "version": "0.0.14",
    "orientation": "default",
    "plugins": [
      "expo-router",
      [
        "expo-image-picker",
        {
          "photosPermission": "Lelelolo Kitchen / BackStore needs your photos so you can add a proof photo of an order.",
          "cameraPermission": "Lelelolo Kitchen / BackStore needs the camera so you can take a proof photo when an order is picked up."
        }
      ],
      [
        "expo-av",
        {
          "microphonePermission": false
        }
      ]
    ],
    "ios": {
      "bundleIdentifier": "com.lelelolo.store",
      "infoPlist": {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleLocalizations": [
          "en",
          "th"
        ]
      },
      "supportsTablet": true
    },
    "android": {
      "package": "com.lelelolo.store"
    }
  }
}
''')

p.create('apps/store/app/_layout.tsx', '''import AsyncStorage from '@react-native-async-storage/async-storage';
import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, type ReactNode } from 'react';
import { appWordingSource, countrySettingsLoader, paletteLoader, typographyLoader } from '@lelelolo/supabase';
import { colors, navTitleStyle } from '@lelelolo/tokens';
import { CountrySettingsProvider, ThemeProvider } from '@lelelolo/ui';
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
      <ThemeProvider storage={AsyncStorage} load={loadPalette} loadTypography={loadTypography}>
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
''')

p.create('apps/store/app/index.tsx', '''import { Redirect, Stack, useRouter } from 'expo-router';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { HeaderButton, Screen } from '@lelelolo/ui';
import { JoinShop } from '../src/components/JoinShop';
import { OrderLists } from '../src/components/OrderLists';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';

/** Kitchen (restaurants) or BackStore (shops): the order lists of the one shop this person works for. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { board, invites, error, reload } = useStoreBoard();
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  const name = board ? `${t(board.kitchen ? 'store.kitchen' : 'store.backstore')} · ${board.shopName}` : t('store.titleBoth');
  return (
    <>
      <Stack.Screen options={{ title: name, headerRight: () => <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} /> }} />
      {board ? <OrderLists board={board} error={error} reload={reload} />
        : board === null ? <JoinShop invites={invites} error={error} reload={reload} />
        : <Screen><Text style={{ ...(error ? nativeText.error : nativeText.bodyMuted) }}>{error ?? t(status === 'unconfigured' ? 'signin.notSetUp' : 'common.loading')}</Text></Screen>}
    </>
  );
}
''')

p.create('apps/store/app/language.tsx', '''import { useEffect, useState } from 'react';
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

p.create('apps/store/app/settings.tsx', '''import Constants from 'expo-constants';
import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { AppVersion, Button, MenuGroup, MenuRow, Screen, SignOutButton, confirmAction, useLoaded } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';
import { useSignOut } from '../src/state/PushRegistration';

/** Settings of the tablet: language, Leave shop (Shop staff only; the vendor owns the shop), sign out and the app version. */
export default function Settings() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const signedIn = status === 'signed_in';
  const { data: board, error: loadError } = useLoaded(useMemo(() => (apis && signedIn ? apis.store.board : null), [apis, signedIn]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const leave = async () => {
    if (!apis || !board || !(await confirmAction(t('store.leaveTitle'), t('store.leaveBody', { shop: board.shopName }), t('store.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.store.leave();
    setBusy(false);
    if (r.ok) router.replace('/'); else setError(r.message);
  };
  return (
    <Screen scroll>
      <MenuGroup><MenuRow icon="language-outline" label={t('plat.language')} onPress={() => router.push('/language')} /></MenuGroup>
      {board && !board.isVendor ? <Button label={t('store.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
      {error ?? loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error ?? loadError}</Text> : null}
      <AppVersion version={Constants.expoConfig?.version ?? null} />
    </Screen>
  );
}
''')

p.create('apps/store/app/sign-in.tsx', '''import { Redirect } from 'expo-router';
import { legalUrl } from '@lelelolo/types';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/AuthProvider';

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

p.create('apps/store/eas.json', '''{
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

p.create('apps/store/env.d.ts', '''declare module '*.png';
declare const process: { env: Record<string, string | undefined> };
declare module '*.wav';
''')

p.create('apps/store/package.json', '''{
  "name": "@lelelolo/store",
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
    "expo-av": "~15.0.2",
    "expo-constants": "~17.0.8",
    "expo-device": "~7.0.2",
    "expo-font": "~13.0.4",
    "expo-image-picker": "~16.0.3",
    "expo-keep-awake": "~14.0.3",
    "expo-linking": "~7.0.5",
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

p.create('apps/store/src/components/AssignSheet.tsx', '''import { useState } from 'react';
import { Modal, ScrollView, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import { BottomSheet, ToggleSwitch } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Manual: Shop staff (or the vendor) choose the driver of the Team for this order. One slide toggle per driver, as Assign in the vendor app. */
export const AssignSheet = ({ order, drivers, onChanged, onClose }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; onChanged: () => Promise<void>; onClose: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const assign = async (driverId: string | null) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.orders.assign(order.id, driverId);
    if (r.ok) await onChanged(); else setError(r.message);
    setBusy(false);
    if (r.ok && driverId !== null) onClose();
  };
  return (
    <Modal transparent animationType="slide" onRequestClose={onClose}>
      <BottomSheet title={t('team.assign.title')} closeLabel={t('common.cancel')} onClose={onClose}>
        <ScrollView contentContainerStyle={{ paddingHorizontal: spacing.lg, paddingBottom: spacing.xl, gap: spacing.sm }}>
          <Text style={{ ...nativeText.bodyMuted }}>{t(drivers.length === 0 ? 'store.noTeam' : 'store.assignHelp')}</Text>
          {drivers.map((d) => (
            <ToggleSwitch
              key={d.driverId}
              label={`${teamMemberLabel(d)} · ${d.openJobs > 0 ? t('team.busy', { count: d.openJobs }) : t('team.free')}`}
              value={order.driverId === d.driverId}
              disabled={busy}
              onValueChange={(on) => { void assign(on ? d.driverId : null); }}
            />
          ))}
          {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        </ScrollView>
      </BottomSheet>
    </Modal>
  );
};
''')

p.create('apps/store/src/components/HandOver.tsx', '''import { useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { isCompletionCode, photoLabel, type StoreOrderView } from '@lelelolo/types';
import { Button, TextField } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { takePhoto } from '../state/takePhoto';

/** A pickup at the counter: a proof photo (needed for every order that is done) and the customer's code, then Mark as done. The photo is kept when the code was wrong. */
export const HandOver = ({ order, onChanged }: { order: StoreOrderView; onChanged: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [photo, setPhoto] = useState<string | null>(null);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const addPhoto = async () => {
    setError(null);
    try {
      const uri = await takePhoto();
      if (uri) setPhoto(uri); else setError(t('vd.noPhoto'));
    } catch {
      setError(t('vd.photoFailed'));
    }
  };
  const done = async () => {
    if (!apis || !photo) return;
    setBusy(true); setError(null);
    const r = await apis.photos.handOver(order.id, photo, code);
    if (r.ok) await onChanged(); else setError(r.message);
    setBusy(false);
  };
  return (
    <>
      <Button label={t('vd.addPhoto', { kind: photoLabel.proof.toLowerCase() })} variant={photo ? 'secondary' : 'primary'} disabled={busy} onPress={() => { void addPhoto(); }} />
      <TextField kind="integer" label={t('trust.code.enter')} value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={4} />
      <Text style={{ ...nativeText.caption }}>{t('store.codeHelp')}</Text>
      <Button label={busy ? t('vd.uploading') : t('action.markDone')} disabled={busy || !photo || (code.trim() !== '' && !isCompletionCode(code))} onPress={() => { void done(); }} />
      <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption }}>{t(photo ? 'store.photoAdded' : 'action.proofFirst')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </>
  );
};
''')

p.create('apps/store/src/components/JoinShop.tsx', '''import { useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import type { ShopInviteView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Someone who signed in and works for no shop yet: the shops that invited this phone number, each with Join shop. Nothing is joined without that tap. */
export const JoinShop = ({ invites, error: loadError, reload }: { invites: readonly ShopInviteView[]; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const join = async (id: string) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.store.join(id);
    if (!r.ok) setError(r.message);
    await reload();
    setBusy(false);
  };
  return (
    <Screen scroll>
      {invites.map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{t('store.joinTitle', { shop: i.shopName })}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('store.joinHelp')}</Text>
          <Button label={t('store.join')} disabled={busy} onPress={() => { void join(i.id); }} />
        </Card>
      ))}
      {invites.length === 0 ? <EmptyState title={t('store.noShop')} help={t('store.noShopHelp')} /> : null}
      {error ?? loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error ?? loadError}</Text> : null}
    </Screen>
  );
};
''')

p.create('apps/store/src/components/OrderCard.tsx', '''import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesWaiting, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { bookingId, Button, Card, confirmAction, H2, H3, Muted } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { AssignSheet } from './AssignSheet';
import { HandOver } from './HandOver';

/** One order in one of the four lists, with what can be done next: Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; onChanged: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assigning, setAssigning] = useState(false);
  if (!apis) return null;
  const run = async (job: Promise<ApiResult<null>>) => {
    setBusy(true); setError(null);
    const r = await job;
    if (!r.ok) setError(r.message);
    await onChanged();
    setBusy(false);
  };
  const decline = async () => {
    if (await confirmAction(t('store.declineTitle'), t('store.declineBody'), t('action.decline'))) await run(apis.store.answer(order.id, false));
  };
  const pickup = order.fulfilment === 'pickup';
  const accepted = order.status === 'accepted';
  const driver = drivers.find((d) => d.driverId === order.driverId);
  return (
    <Card>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: spacing.sm }}>
        <H2>{bookingId(order.id)}</H2>
        <Muted>{t('store.waiting', { count: minutesWaiting(order, nowMs) })}</Muted>
      </View>
      <Muted>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Muted>
      {order.items.map((i, n) => (
        <View key={n}>
          <H3>{i.quantity} × {i.title}</H3>
          {i.choices ? <Muted>{i.choices}</Muted> : null}
        </View>
      ))}
      {order.collectMinor !== null ? <Text style={{ ...nativeText.body }}>{t('store.collect', { amount: formatMoney(order.collectMinor, order.currency) })}</Text> : null}
      {order.list === 'new' ? (
        <>
          <Button label={t('action.accept')} disabled={busy} onPress={() => { void run(apis.store.answer(order.id, true)); }} />
          <Button label={t('action.decline')} variant="secondary" disabled={busy} onPress={() => { void decline(); }} />
        </>
      ) : null}
      {order.list !== 'new' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
      {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
      {order.list === 'preparing' ? <Button label={t('order.status.ready')} disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, true)); }} /> : null}
      {order.list === 'ready' && pickup ? <HandOver order={order} onChanged={onChanged} /> : null}
      {order.list === 'ready' && accepted ? <Button label={t('store.preparing')} variant="secondary" disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, false)); }} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {assigning ? <AssignSheet order={order} drivers={drivers} onChanged={onChanged} onClose={() => setAssigning(false)} /> : null}
    </Card>
  );
};
''')

p.create('apps/store/src/components/OrderLists.tsx', '''import { useKeepAwake } from 'expo-keep-awake';
import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { storeListLabel, storeLists, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, H2, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { OrderCard } from './OrderCard';

/** The four lists: side by side on a wide tablet, one at a time (picked with a chip) on a narrow screen. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  useKeepAwake();
  const { width } = useWindowDimensions();
  const [shown, setShown] = useState<StoreList>('new');
  const ring = useRing(board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.railCard * storeLists.length;
  const nowMs = Date.now();
  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
  const cards = (list: StoreList) => (inList(list).length === 0
    ? <Muted>{t('store.empty')}</Muted>
    : inList(list).map((o) => <OrderCard key={o.id} order={o} drivers={board.drivers} nowMs={nowMs} onChanged={reload} />));
  return (
    // A browser starts sound only after a tap, so any tap tries the ring again. Returning false lets the tap reach the button.
    <View style={{ flex: 1, backgroundColor: colors.background }} onStartShouldSetResponderCapture={() => { if (ring.failed) ring.retry(); return false; }}>
      {ring.failed || error ? (
        <View style={{ paddingHorizontal: spacing.lg, paddingTop: spacing.sm }}>
          {ring.failed ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.warning }}>{t('store.ringFailed')}</Text> : null}
          {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{t('store.offline', { reason: error })}</Text> : null}
        </View>
      ) : null}
      {wide ? (
        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => (
            <ScrollView key={list} style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
              <H2>{title(list)}</H2>
              {cards(list)}
            </ScrollView>
          ))}
        </View>
      ) : (
        <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {storeLists.map((list) => <Chip key={list} label={title(list)} selected={list === shown} onPress={() => setShown(list)} />)}
          </View>
          {cards(shown)}
        </ScrollView>
      )}
    </View>
  );
};
''')

p.create('apps/store/src/state/AuthProvider.tsx', '''import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createSessionKit } from '@lelelolo/supabase';

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const kit = createSessionKit(
  { EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL, EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY },
  AsyncStorage,
);
export const { client, AuthProvider, useAuth, useApis, useStoreBoard } = kit;
''')

p.create('apps/store/src/state/PushRegistration.tsx', '''import { useCallback, useMemo } from 'react';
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
      // Job requests ring: a high-importance channel with its own vibration. The push sender names it (supabase/functions/send-push/ring.ts).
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

/** Sign out of Kitchen / BackStore: this tablet's push token is removed first. */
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
  usePushRegistration(client, userId, 'store', loadForLocale);
  const open = useCallback((path: string) => router.push(path as Parameters<typeof router.push>[0]), [router]);
  usePushTap(userId, 'store', loadPushTap, open);
  return null;
};
''')

p.create('apps/store/src/state/takePhoto.ts', '''import * as ImagePicker from 'expo-image-picker';

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** Opens the camera, or the photo library when the camera is not allowed or missing (the same steps as the vendor app). Null when the person cancels. */
export const takePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (!cam.granted) return pickFromLibrary();
  try {
    const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
    return res.canceled ? null : res.assets?.[0]?.uri ?? null;
  } catch {
    return pickFromLibrary(); // no camera on this device (for example a Simulator)
  }
};
''')

p.create('apps/store/src/state/useRing.ts', '''import { Audio } from 'expo-av';
import { useCallback, useEffect, useState } from 'react';
import { Vibration } from 'react-native';
import ringSound from '../../assets/ring.wav';

/** Wait, buzz, wait: repeated for as long as the ring is on. */
const VIBRATION_MS = [0, 400, 1100];

/**
 * Rings (sound and vibration, over and over) for as long as `on` is true, also when the tablet is on silent.
 * `failed` is true when the sound could not start (a browser blocks sound until the first tap): the screen says so and calls `retry` on a tap.
 */
export const useRing = (on: boolean): { failed: boolean; retry: () => void } => {
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!on) { setFailed(false); return undefined; }
    let stopped = false;
    let sound: Audio.Sound | null = null;
    const start = async () => {
      try {
        await Audio.setAudioModeAsync({ playsInSilentModeIOS: true });
        const made = await Audio.Sound.createAsync(ringSound, { isLooping: true });
        if (stopped) { await made.sound.unloadAsync(); return; }
        sound = made.sound;
        await sound.playAsync();
        if (!stopped) setFailed(false);
      } catch (error) {
        console.warn('[ring] the sound could not start', error);
        if (!stopped) setFailed(true);
      }
    };
    void start();
    Vibration.vibrate(VIBRATION_MS, true);
    return () => {
      stopped = true;
      Vibration.cancel();
      if (sound) void sound.unloadAsync();
    };
  }, [on, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { failed, retry };
};
''')

p.create('apps/store/tsconfig.json', '''{ "extends": "../../tsconfig.base.json", "compilerOptions": { "jsx": "react-native", "lib": ["ES2022"] }, "include": ["app", "*.d.ts"] }
''')

p.create('apps/vendor/src/components/ShopStaff.tsx', '''import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { teamMemberLabel, teamPhoneProblem, type ShopStaffView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { Button, Card, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Shop staff, on the Team screen (Pro): Invite shop staff by phone number, the people who joined, and the invitations still open. They work in Kitchen / BackStore. */
export const ShopStaff = () => {
  const t = useT();
  const apis = useApis();
  const [list, setList] = useState<ShopStaffView | null>(null);
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.store.shopStaff();
    if (r.ok) setList(r.data); else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const run = async (job: Promise<ApiResult<null>>, done: string): Promise<boolean> => {
    setBusy(true); setError(null); setMessage(null);
    const r = await job;
    setBusy(false);
    if (r.ok) { setMessage(done); await load(); } else setError(r.message);
    return r.ok;
  };
  const phoneBad = teamPhoneProblem(phone);
  const invite = async () => { if (apis && await run(apis.store.inviteStaff(phone), t('team.inviteMade'))) setPhone(''); };
  const remove = async (staffId: string, name: string) => {
    if (apis && await confirmAction(t('staff.removeTitle'), t('staff.removeBody', { name }), t('team.remove'))) await run(apis.store.removeStaff(staffId), t('staff.removed'));
  };

  return (
    <>
      <SectionHeader title={t('staff.title')} />
      <Text style={{ ...nativeText.caption }}>{t('staff.hint')}</Text>
      <Card>
        <TextField kind="phone" label={t('staff.phoneLabel')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" error={phoneBad ? t('team.phoneBad') : undefined} />
        <Text style={{ ...nativeText.caption }}>{t('staff.phoneHelp')}</Text>
        <Button label={t('staff.invite')} disabled={busy || phoneBad || phone.trim() === '' || apis === null} onPress={() => { void invite(); }} />
        {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.bodyMuted }}>{message}</Text> : null}
      </Card>
      {(list?.invites ?? []).map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{i.phone}</Text>
          <Text style={{ ...nativeText.caption }}>{t('team.expires', { date: new Date(i.expiresAt).toLocaleDateString() })}</Text>
          <Button label={t('team.cancelInvite')} variant="secondary" disabled={busy} onPress={() => { if (apis) void run(apis.store.cancelInvite(i.id), t('team.cancelled')); }} />
        </Card>
      ))}
      {list && list.staff.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('staff.none')}</Text> : null}
      {(list?.staff ?? []).map((s) => (
        <Card key={s.staffId}>
          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(s)}</Text>
          <Button label={t('team.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(s.staffId, teamMemberLabel(s)); }} />
        </Card>
      ))}
    </>
  );
};
''')

p.create('packages/db-tests/src/kitchenBackstore.test.ts', '''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

type Board = {
  shop_name: string; kitchen: boolean; is_vendor: boolean; drivers: { driver_id: string; open_jobs: number }[];
  orders: { id: string; status: string; ready_at: string | null; fulfilment: string; driver_id: string | null; collect_minor: number | null; currency: string; items: { title: string; quantity: number; choices: string[] }[] }[];
};
let db: PGlite;
let noodles: string;
beforeEach(async () => {
  db = await makeDb();
  await su(`update vendors set address = '1 Test Road' where id = '${ID.vendorA}'`);
  noodles = (await db.query<{ id: string }>(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, type) values ('${ID.fA}','${ID.vendorA}','${ID.cat}','Noodles',12000,'product') returning id`)).rows[0]!.id;
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const newPerson = async (phone: string) => (await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('${phone}', '{"role":"vendor"}'::jsonb) returning id`)).rows[0]!.id;
const invites = async (who: string) => (await as<{ r: { id: string; shop_name: string }[] }>(db, who, 'select public.my_shop_invites() as r'))[0]!.r;
const staffOf = async (vendor: string, phone: string) => {
  const id = await newPerson(phone);
  await as(db, vendor, `select public.invite_shop_staff('${phone}')`);
  await as(db, id, `select public.join_shop('${(await invites(id))[0]!.id}')`);
  return id;
};
const board = async (who: string) => (await as<{ b: Board | null }>(db, who, 'select public.store_board() as b'))[0]!.b;
const place = async () => {
  return (await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${noodles}","quantity":2}]'::jsonb, null, 'cash', null, null, 'pickup') as id`))[0]!.id;
};
const statusOf = async (id: string) => (await db.query<{ status: string; cancel_reason: string | null }>(`select status, cancel_reason from orders where id = '${id}'`)).rows[0]!;
const told = async (who: string) => (await db.query<{ k: string }>(`select data->>'messageKey' as k from notifications where user_id = '${who}' order by created_at`)).rows.map((r) => r.k);
const roleOf = async (id: string) => (await db.query<{ role: string }>(`select role::text as role from profiles where id = '${id}'`)).rows[0]!.role;
const answer = (who: string, id: string, yes: boolean) => errorOf(db, who, `select public.store_answer('${id}', ${yes})`);
const ready = (who: string, id: string, yes = true) => errorOf(db, who, `select public.store_ready('${id}', ${yes})`);
const driverOf = async (vendor: string, phone: string) => {
  const id = await newPerson(phone);
  const token = (await as<{ t: string }>(db, vendor, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, id, `select public.accept_team_invite('${token}')`);
  return id;
};
const deliveryOrder = async () => { const id = await place(); await su(`alter table orders disable trigger user; update orders set fulfilment = 'delivery' where id = '${id}'; alter table orders enable trigger user`); return id; };

describe('Shop staff: inviting and joining', () => {
  it('only an approved vendor with Pro can invite, by phone number', async () => {
    expect(await errorOf(db, ID.custA, `select public.invite_shop_staff('0812345678')`)).toContain('only approved vendors');
    expect(await errorOf(db, ID.vendorB, `select public.invite_shop_staff('0812345678')`)).toContain('only approved vendors');
    expect(await errorOf(db, 'anon', `select public.invite_shop_staff('0812345678')`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.invite_shop_staff('123')`)).toContain('8 to 15 digits');
    await su('update pro_settings set everyone_pro = false');
    expect(await errorOf(db, ID.vendorA, `select public.invite_shop_staff('0812345678')`)).toContain('Pro feature');
  });

  it('only the invited phone sees and accepts the invitation, then works for that one shop', async () => {
    const mint = await newPerson('+66812345678');
    const other = await newPerson('+66899999999');
    await as(db, ID.vendorA, `select public.invite_shop_staff('081 234 5678')`);
    const offer = (await invites(mint))[0]!;
    expect(offer.shop_name).toBe('Shop A');
    expect(await invites(other)).toEqual([]);
    expect(await errorOf(db, other, `select public.join_shop('${offer.id}')`)).toContain('not valid any more');
    expect(await errorOf(db, ID.custA, `select public.join_shop('${offer.id}')`)).toContain('cannot join a shop');
    expect(await errorOf(db, ID.vendorA2, `select public.join_shop('${offer.id}')`)).toContain('already has a shop');
    expect(await errorOf(db, mint, `select public.join_shop('${offer.id}')`)).toBeNull();
    expect(await roleOf(mint)).toBe('shop_staff');
    expect(await told(ID.vendorA)).toContain('staff.joined');
    await as(db, ID.vendorA2, `select public.invite_shop_staff('0812345678')`);
    expect(await invites(mint)).toEqual([]);
    const second = (await db.query<{ id: string }>(`select id from shop_staff_invites where vendor_id = '${ID.vendorA2}'`)).rows[0]!.id;
    expect(await errorOf(db, mint, `select public.join_shop('${second}')`)).toContain('already work for a shop');
  });

  it('the vendor cancels an invitation and removes staff; staff can leave; nobody else can', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const nok = await staffOf(ID.vendorA, '+66812345679');
    const list = (await as<{ r: { staff: { staff_id: string }[]; invites: { id: string }[] } }>(db, ID.vendorA, 'select public.my_shop_staff() as r'))[0]!.r;
    expect(list.staff.map((s) => s.staff_id).sort()).toEqual([mint, nok].sort());
    expect(list.invites).toEqual([]);
    expect(await errorOf(db, ID.vendorA2, `select public.remove_shop_staff('${mint}')`)).toContain('not your shop staff');
    expect(await errorOf(db, mint, `select public.my_shop_staff()`)).toContain('only vendors');
    await as(db, ID.vendorA, `select public.remove_shop_staff('${mint}')`);
    await as(db, nok, 'select public.leave_shop()');
    for (const id of [mint, nok]) { expect(await roleOf(id)).toBe('vendor'); expect(await board(id)).toBeNull(); }
    await as(db, ID.vendorA, `select public.invite_shop_staff('0812345678')`);
    const open = (await invites(mint))[0]!;
    expect(await errorOf(db, ID.vendorA2, `select public.cancel_shop_staff_invite('${open.id}')`)).toContain('not found');
    await as(db, ID.vendorA, `select public.cancel_shop_staff_invite('${open.id}')`);
    expect(await invites(mint)).toEqual([]);
  });

  it('the tables are closed', async () => {
    for (const t of ['shop_staff', 'shop_staff_invites']) expect(await errorOf(db, ID.vendorA, `select * from ${t}`)).toContain('permission denied');
  });
});

describe('The order lists', () => {
  it('shows product orders to the vendor and the staff of that shop, without prices or customer data', async () => {
    const id = await place();
    await su(`alter table orders disable trigger user; update orders set payment_method = 'promptpay' where id = '${id}'; alter table orders enable trigger user`);
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const elsewhere = await staffOf(ID.vendorA2, '+66812345679');
    for (const who of [ID.vendorA, mint]) {
      const b = (await board(who))!;
      expect(b.orders.map((o) => o.id)).toEqual([id]); // the seeded service order at the customer's place is not here
      expect(b.orders[0]).toMatchObject({ status: 'requested', fulfilment: 'pickup', collect_minor: null, items: [{ title: 'Noodles', quantity: 2, choices: [] }] });
      expect(JSON.stringify(b)).not.toMatch(/customer|price|12000|24000|Cust A/);
      expect(b.is_vendor).toBe(who === ID.vendorA);
    }
    expect((await board(elsewhere))!.orders).toEqual([]);
    expect(await board(ID.custA)).toBeNull();
    expect(await errorOf(db, 'anon', 'select public.store_board()')).not.toBeNull();
    // The staff member still cannot read orders, items or the private location themselves.
    for (const t of ['orders', 'order_items', 'order_private_location', 'order_completion_codes']) expect(await as(db, mint, `select * from ${t}`)).toEqual([]);
  });

  it('shows the amount only on a pickup paid in cash', async () => {
    await place();
    await deliveryOrder();
    const o = (await board(ID.vendorA))!.orders;
    expect(o.map((x) => [x.fulfilment, x.collect_minor]).sort()).toEqual([['delivery', null], ['pickup', 24000]]);
  });

  it('is Kitchen when the Master switched Restaurant on for the category, else BackStore', async () => {
    expect((await board(ID.vendorA))!.kitchen).toBe(false);
    await as(db, ID.vendorA, `update categories set is_restaurant = true where id = '${ID.cat}'`);
    expect((await board(ID.vendorA))!.kitchen).toBe(false);
    await as(db, ID.master, `update categories set is_restaurant = true where id = '${ID.cat}'`);
    expect((await board(ID.vendorA))!.kitchen).toBe(true);
  });
});

describe('Working an order', () => {
  it('tells the staff once about a new order, and staff accept it', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await told(mint)).toEqual(['order.new_request']);
    expect(await answer(ID.vendorA2, id, true)).toContain('order not found');
    expect(await answer(ID.custA, id, true)).toContain('order not found');
    expect(await answer(mint, id, true)).toBeNull();
    expect((await statusOf(id)).status).toBe('accepted');
    expect(await told(ID.custA)).toContain('order.accepted');
    expect(await answer(mint, id, true)).toContain('illegal order transition');
    expect(await answer(mint, id, false)).toContain('illegal order transition'); // after accepting only the vendor can cancel
  });

  it('a decline by staff counts as declined by the vendor and gives no strike', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await answer(mint, id, false)).toBeNull();
    expect(await statusOf(id)).toEqual({ status: 'cancelled', cancel_reason: 'vendor' });
    expect((await db.query('select 1 from vendor_strikes')).rows).toHaveLength(0);
    expect(await told(ID.vendorA)).toContain('order.cancelled');
  });

  it('Ready and back to Preparing; only through the function; the pickup customer is told', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    expect(await ready(mint, id)).toContain('illegal order transition');
    await answer(mint, id, true);
    expect(await errorOf(db, ID.vendorA, `update orders set ready_at = now() where id = '${id}'`)).toContain('order details are fixed');
    expect(await ready(mint, id)).toBeNull();
    expect((await board(mint))!.orders[0]!.ready_at).not.toBeNull();
    expect(await told(ID.custA)).toContain('order.ready_pickup');
    expect(await ready(mint, id, false)).toBeNull();
    expect((await board(mint))!.orders[0]!.ready_at).toBeNull();
  });

  it('Manual: staff give the order to a driver of the Team, who hears when it is ready and goes On my way', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const driver = await driverOf(ID.vendorA, '+66811111111');
    const stranger = await driverOf(ID.vendorA2, '+66822222222');
    const id = await deliveryOrder();
    const assign = (who: string, d: string) => errorOf(db, who, `select public.assign_order('${id}', '${d}')`);
    expect(await assign(mint, driver)).toContain('after you accept');
    await answer(mint, id, true);
    expect(await assign(mint, stranger)).toContain('not on your Team');
    expect(await assign(stranger, stranger)).toContain('order not found');
    expect(await assign(mint, driver)).toBeNull();
    const b = (await board(mint))!;
    expect(b.drivers).toMatchObject([{ driver_id: driver, open_jobs: 1 }]);
    expect(b.orders[0]!.driver_id).toBe(driver);
    await ready(mint, id);
    expect(await told(driver)).toEqual(['job.new', 'job.ready']);
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/a.jpg')`)).toContain('only a pickup');
    expect(await errorOf(db, driver, `update orders set status = 'on_the_way' where id = '${id}'`)).toBeNull();
    expect((await board(mint))!.orders[0]!.status).toBe('on_the_way');
    expect(await ready(mint, id, false)).toContain('illegal order transition');
  });

  it('a pickup is handed over with a proof photo and the code', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    const hand = (code: string, photo = `${id}/p.jpg`) => errorOf(db, mint, `select public.store_hand_over('${id}', '${photo}', ${code})`);
    const code = (await db.query<{ code: string }>(`select code from order_completion_codes where order_id = '${id}'`)).rows[0]!.code;
    await answer(mint, id, true);
    expect(await hand(`'${code}'`)).toContain('illegal order transition'); // not Ready yet
    await ready(mint, id);
    expect(await hand(`'${code === '0000' ? '0001' : '0000'}'`)).toContain('wrong code');
    expect(await hand(`'${code}'`, 'elsewhere/p.jpg')).toContain('invalid photo path');
    expect((await statusOf(id)).status).toBe('accepted'); // nothing half done
    expect(await hand(`'${code}'`)).toBeNull();
    const o = (await db.query<{ status: string; m: string; n: number }>(`select status, completion_method as m, proof_photo_count as n from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ status: 'done', m: 'code', n: 1 });
    expect((await board(mint))!.orders).toEqual([]);
  });

  it('photo files: Shop staff only for a pickup of their own shop', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const elsewhere = await staffOf(ID.vendorA2, '+66812345679');
    const pickup = await place();
    const delivery = await deliveryOrder();
    const may = async (who: string, id: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '${who}', false)`); return (await db.query<{ ok: boolean }>(`select app.order_folder_access('${id}', true) as ok`)).rows[0]!.ok; };
    expect([await may(mint, pickup), await may(mint, delivery), await may(elsewhere, pickup)]).toEqual([true, false, false]);
  });
});

describe('Shop staff have no other power', () => {
  it('cannot change orders, the shop or prices', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    await as(db, mint, `update orders set status = 'accepted' where id = '${id}'`);
    expect((await statusOf(id)).status).toBe('requested');
    await as(db, mint, `update offers set price_minor = 1 where id = '${noodles}'`);
    await as(db, mint, `update vendors set shop_name = 'Mine' where id = '${ID.vendorA}'`);
    expect((await db.query(`select 1 from offers o join vendors v on v.id = o.vendor_id where o.id = '${noodles}' and o.price_minor = 12000 and v.shop_name = 'Shop A'`)).rows).toHaveLength(1);
    expect(await errorOf(db, mint, `select public.my_team()`)).toContain('only vendors');
    expect(await errorOf(db, mint, `select public.order_people('${id}')`)).toContain('order not found');
  });
});
''')

p.create('packages/supabase/src/store.ts', '''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { ShopInviteRowSchema, ShopStaffRowSchema, StoreBoardRowSchema, toShopInvite, toShopStaffView, toStoreBoard, type ShopInviteView, type ShopStaffView, type StoreBoardView } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Kitchen / BackStore and Shop staff (migration 0113). Everything goes through database functions, which decide who may do what. */
export const createStoreApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** The orders and drivers of the shop this person works for, or null when they have none. */
    async board(): Promise<ApiResult<StoreBoardView | null>> {
      const { data, error } = await client.rpc('store_board');
      if (error) return failed(error);
      const parsed = StoreBoardRowSchema.safeParse(data);
      return parsed.success ? ok(toStoreBoard(parsed.data)) : unexpected();
    },
    answer: (orderId: string, accept: boolean): Promise<ApiResult<null>> => call('store_answer', { p_order: orderId, p_accept: accept }),
    setReady: (orderId: string, ready: boolean): Promise<ApiResult<null>> => call('store_ready', { p_order: orderId, p_ready: ready }),

    /** Vendor: the Shop staff and the invitations still open. */
    async shopStaff(): Promise<ApiResult<ShopStaffView>> {
      const { data, error } = await client.rpc('my_shop_staff');
      if (error) return failed(error);
      const parsed = ShopStaffRowSchema.safeParse(data);
      return parsed.success ? ok(toShopStaffView(parsed.data)) : unexpected();
    },
    inviteStaff: (phone: string): Promise<ApiResult<null>> => call('invite_shop_staff', { p_phone: phone.trim() }),
    cancelInvite: (inviteId: string): Promise<ApiResult<null>> => call('cancel_shop_staff_invite', { p_invite: inviteId }),
    removeStaff: (staffId: string): Promise<ApiResult<null>> => call('remove_shop_staff', { p_staff: staffId }),

    /** Shop staff: the invitations written for this phone number. */
    async invitesForMe(): Promise<ApiResult<ShopInviteView[]>> {
      const { data, error } = await client.rpc('my_shop_invites');
      if (error) return failed(error);
      const parsed = z.array(ShopInviteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toShopInvite)) : unexpected();
    },
    join: (inviteId: string): Promise<ApiResult<null>> => call('join_shop', { p_invite: inviteId }),
    leave: (): Promise<ApiResult<null>> => call('leave_shop'),
  };
};
export type StoreApi = ReturnType<typeof createStoreApi>;
''')

p.create('packages/types/src/store.test.ts', '''import { describe, expect, it } from 'vitest';
import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { minutesWaiting, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';

const id = '11111111-1111-4111-8111-111111111111';
const row = (over: Record<string, unknown>) => toOrderView(OrderRowSchema.parse({
  id, vendor_id: id, customer_id: id, status: 'accepted', locked_price_minor: 100, currency: 'THB', approved_extras_minor: 0, payment_method: 'cash',
  booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-12-30T10:00:00Z', ...over,
}));

describe('Kitchen / BackStore lists', () => {
  it('moves an order from New to On my way; a pickup stays in Ready until it is handed over', () => {
    const at = (status: Parameters<typeof storeListOf>[0]['status'], ready: boolean, fulfilment: 'pickup' | 'delivery') => storeListOf({ status, ready, fulfilment });
    expect([at('requested', false, 'delivery'), at('accepted', false, 'delivery'), at('accepted', true, 'delivery'), at('on_the_way', true, 'delivery'), at('arrived', false, 'delivery')])
      .toEqual(['new', 'preparing', 'ready', 'on_my_way', 'on_my_way']);
    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });

  it('reads the answer of the database, and null means no shop', () => {
    expect(toStoreBoard(StoreBoardRowSchema.parse(null))).toBeNull();
    const board = toStoreBoard(StoreBoardRowSchema.parse({
      shop_name: 'Noodle House', kitchen: true, is_vendor: false, drivers: [{ driver_id: id, name: null, phone: '+66811111111', open_jobs: 2 }],
      orders: [{ id, status: 'requested', created_at: '2026-12-30T10:00:00Z', ready_at: null, fulfilment: 'pickup', driver_id: null, collect_minor: 24000, currency: 'THB', items: [{ title: 'Noodles', quantity: 2, choices: ['Large', 'Egg'] }] }],
    }))!;
    expect(board).toMatchObject({ shopName: 'Noodle House', kitchen: true, isVendor: false, drivers: [{ openJobs: 2 }], orders: [{ list: 'new', collectMinor: 24000, items: [{ choices: 'Large, Egg' }] }] });
    expect(minutesWaiting(board.orders[0]!, Date.parse('2026-12-30T10:07:59Z'))).toBe(7);
    expect(minutesWaiting(board.orders[0]!, Date.parse('2026-12-30T09:59:00Z'))).toBe(0);
  });
});

describe('Ready for the customer', () => {
  it('an accepted order marked Ready says Ready, and only a pickup shows the code at the counter', () => {
    const waiting = row({ fulfilment: 'pickup' });
    const pickup = row({ fulfilment: 'pickup', ready_at: '2026-12-30T10:10:00Z' });
    const delivery = row({ fulfilment: 'delivery', ready_at: '2026-12-30T10:10:00Z' });
    expect([waiting, pickup].map(orderStatusText)).toEqual(['Accepted', 'Ready']);
    expect([waiting, pickup, delivery].map(showsCodeAtCounter)).toEqual([false, true, false]);
    expect(orderStatusText(row({ status: 'done', ready_at: '2026-12-30T10:10:00Z' }))).toBe('Done');
    expect(row({})).toMatchObject({ ready: false, fulfilment: null }); // a row from an older database
  });
});
''')

p.create('packages/types/src/store.ts', '''import { z } from 'zod';
import type { TranslationKey } from '@lelelolo/i18n';
import { fulfilments, type Fulfilment } from './shopfront';
import { OrderStatusSchema, type OrderStatus } from './orders';

// Kitchen / BackStore (migration 0113). The database sends no prices and no customer data; `collectMinor` is set only on a pickup paid in cash.

export const StoreBoardRowSchema = z.object({
  shop_name: z.string(),
  kitchen: z.boolean(),
  is_vendor: z.boolean(),
  drivers: z.array(z.object({ driver_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), open_jobs: z.number().int() })),
  orders: z.array(z.object({
    id: z.string().uuid(), status: OrderStatusSchema, created_at: z.string(), ready_at: z.string().nullable(), fulfilment: z.enum(fulfilments),
    driver_id: z.string().uuid().nullable(), collect_minor: z.number().int().nullable(), currency: z.string().length(3),
    items: z.array(z.object({ title: z.string(), quantity: z.number().int(), choices: z.array(z.string()) })),
  })),
}).nullable();

/** The four lists of the app, in the order an order goes through them. */
export const storeLists = ['new', 'preparing', 'ready', 'on_my_way'] as const;
export type StoreList = (typeof storeLists)[number];
export const storeListLabel: Readonly<Record<StoreList, TranslationKey>> = { new: 'store.new', preparing: 'store.preparing', ready: 'order.status.ready', on_my_way: 'action.onMyWay' };

export type StoreItemView = { title: string; quantity: number; choices: string };
export type StoreOrderView = {
  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
};
export type StoreDriverView = { driverId: string; name: string | null; phone: string | null; openJobs: number };
export type StoreBoardView = { shopName: string; kitchen: boolean; isVendor: boolean; drivers: StoreDriverView[]; orders: StoreOrderView[] };

/** New until someone answers it, Preparing until it is marked Ready. A pickup stays in Ready until it is handed over; a delivery moves to On my way when it leaves. */
export const storeListOf = (order: { status: OrderStatus; ready: boolean; fulfilment: Fulfilment }): StoreList => {
  if (order.status === 'requested') return 'new';
  if (order.status === 'accepted') return order.ready ? 'ready' : 'preparing';
  return order.fulfilment === 'pickup' ? 'ready' : 'on_my_way';
};

export const toStoreBoard = (row: z.infer<typeof StoreBoardRowSchema>): StoreBoardView | null => (row === null ? null : {
  shopName: row.shop_name, kitchen: row.kitchen, isVendor: row.is_vendor,
  drivers: row.drivers.map((d) => ({ driverId: d.driver_id, name: d.name, phone: d.phone, openJobs: d.open_jobs })),
  orders: row.orders.map((o) => ({
    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
    createdAtMs: Date.parse(o.created_at), driverId: o.driver_id, collectMinor: o.collect_minor, currency: o.currency,
    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
  })),
});

/** Whole minutes since the order was placed, never below zero (the tablet's clock may be behind). */
export const minutesWaiting = (order: Pick<StoreOrderView, 'createdAtMs'>, nowMs: number): number => Math.max(0, Math.floor((nowMs - order.createdAtMs) / 60_000));

// ----- Shop staff, for the vendor -----
export const ShopStaffRowSchema = z.object({
  staff: z.array(z.object({ staff_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), joined_at: z.string() })),
  invites: z.array(z.object({ id: z.string().uuid(), phone: z.string(), expires_at: z.string() })),
});
export type ShopStaffView = { staff: { staffId: string; name: string | null; phone: string | null; joinedAt: string }[]; invites: { id: string; phone: string; expiresAt: string }[] };
export const toShopStaffView = (row: z.infer<typeof ShopStaffRowSchema>): ShopStaffView => ({
  staff: row.staff.map((s) => ({ staffId: s.staff_id, name: s.name, phone: s.phone, joinedAt: s.joined_at })),
  invites: row.invites.map((i) => ({ id: i.id, phone: i.phone, expiresAt: i.expires_at })),
});
export const ShopInviteRowSchema = z.object({ id: z.string().uuid(), shop_name: z.string() });
export type ShopInviteView = { id: string; shopName: string };
export const toShopInvite = (row: z.infer<typeof ShopInviteRowSchema>): ShopInviteView => ({ id: row.id, shopName: row.shop_name });
''')

p.create('scripts/dev-store-build.sh', '''#!/usr/bin/env bash
# Builds and runs the Kitchen / BackStore app as a native dev build (no Expo Go). Run on the Mac, not in the VM:
#   bash scripts/dev-store-build.sh                 # Simulator
#   bash scripts/dev-store-build.sh --device        # a connected iPad or iPhone (needs an Apple Developer team in Xcode)
# After the first build, scripts/dev-store.sh is enough to start its Metro server again.
set -euo pipefail
cd "$(dirname "$0")/../apps/store"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
npx expo prebuild --platform ios
exec npx expo run:ios --port 8083 "$@"
''')

p.create('scripts/dev-store.sh', '''#!/usr/bin/env bash
# Starts the Kitchen / BackStore app's own Metro server on port 8083 (vendor 8081, customer 8082). Run on the Mac, not in the VM:
#   bash scripts/dev-store.sh
set -euo pipefail
cd "$(dirname "$0")/../apps/store"
export PATH="$(brew --prefix node@22)/bin:$PATH"
case "$(node -v)" in v22.*) ;; *) echo "ABORT: need Node 22, found $(node -v)" >&2; exit 1;; esac
exec npx expo start --dev-client --port 8083 --clear
''')

p.create('supabase/migrations/0113_kitchen_backstore.sql', '''-- 0113: Kitchen / BackStore with Manual. Plan: section 7, "Vendors of every kind, control levels and Kitchen / BackStore".
-- One tablet app: "Kitchen" for restaurants, "BackStore" for shops (the Master's Restaurant switch on the category decides).
-- Shop staff sign in for one shop only, following Team (0046): the vendor invites a phone number, the person signs in with it and taps Join shop.
-- Shop staff never read the orders table. store_board() gives them the orders to prepare without prices or customer data; the one amount they see
-- is what to collect on a pickup paid in cash. New = requested, Preparing = accepted, Ready = accepted with ready_at set.
-- Limits (change here): 10 Shop staff per shop, 20 open invitations, 7 days to accept.

alter type app.user_role add value if not exists 'shop_staff';

alter table categories add column is_restaurant boolean not null default false;
alter table orders add column ready_at timestamptz;

create table shop_staff (
  vendor_id uuid not null references vendors(id) on delete cascade,
  staff_id uuid primary key references profiles(id) on delete cascade,   -- one shop only
  joined_at timestamptz not null default now()
);
create index shop_staff_vendor on shop_staff (vendor_id);

create table shop_staff_invites (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  phone text not null check (phone ~ '^[0-9]{8,15}$'),
  status text not null default 'open' check (status in ('open', 'accepted', 'revoked')),
  expires_at timestamptz not null default now() + interval '7 days',
  accepted_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now()
);
create index shop_staff_invites_vendor on shop_staff_invites (vendor_id, status);

alter table shop_staff enable row level security;
alter table shop_staff_invites enable row level security;
revoke all on shop_staff, shop_staff_invites from anon, authenticated;

-- ===== Who works where =====
create function app.works_at(p_vendor uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from shop_staff s where s.vendor_id = p_vendor and s.staff_id = auth.uid())
$$;
-- The shop this person runs orders for: the one they are Shop staff of, or their own. Null for everybody else.
create function app.my_shop() returns uuid language sql stable security definer set search_path = public as $$
  select coalesce((select s.vendor_id from shop_staff s where s.staff_id = auth.uid()), (select v.id from vendors v where v.id = auth.uid()))
$$;
-- Kitchen / BackStore handles orders with products that go out by delivery or pickup. Services at the customer's place stay in the vendor app.
create function app.is_store_order(p_order orders) returns boolean language sql stable security definer set search_path = public as $$
  select p_order.fulfilment <> 'at_my_place'
     and exists (select 1 from order_items i join offers f on f.id = i.offer_id where i.order_id = p_order.id and f.type = 'product')
$$;
grant execute on function app.works_at(uuid) to authenticated;   -- used inside the order rules, which run as the caller
revoke all on function app.works_at(uuid) from public, anon;
revoke all on function app.my_shop(), app.is_store_order(orders) from public, anon, authenticated;

-- ===== The vendor side: Invite shop staff =====
create function public.invite_shop_staff(p_phone text) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); d text := app.digits(p_phone);
begin
  if caller is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from vendors where id = caller and approved) then raise exception 'only approved vendors can invite shop staff'; end if;
  if not app.is_pro(caller) then raise exception 'this is a Pro feature'; end if;
  if length(d) not between 8 and 15 then raise exception 'write the phone number with 8 to 15 digits'; end if;
  if (select count(*) from shop_staff where vendor_id = caller) >= 10 then raise exception 'your shop staff list is full'; end if;
  update shop_staff_invites set status = 'revoked' where vendor_id = caller and status = 'open' and phone = d;
  if (select count(*) from shop_staff_invites where vendor_id = caller and status = 'open' and expires_at > now()) >= 20 then
    raise exception 'too many open invitations; cancel some first';
  end if;
  insert into shop_staff_invites (vendor_id, phone) values (caller, d);
end $$;

create function public.cancel_shop_staff_invite(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update shop_staff_invites set status = 'revoked' where id = p_invite and vendor_id = auth.uid() and status = 'open';
  if not found then raise exception 'invitation not found'; end if;
end $$;

create function public.my_shop_staff() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have shop staff'; end if;
  return jsonb_build_object(
    'staff', coalesce((select jsonb_agg(jsonb_build_object('staff_id', s.staff_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', s.joined_at) order by s.joined_at)
                       from shop_staff s join profiles p on p.id = s.staff_id where s.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'phone', i.phone, 'expires_at', i.expires_at) order by i.created_at desc)
                         from shop_staff_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;

-- Someone who stops being Shop staff goes back to a new vendor-app sign-up, as a driver does (0046).
create function app.end_shop_staff(p_staff uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  delete from shop_staff where staff_id = p_staff;
  update profiles set role = 'vendor' where id = p_staff and role::text = 'shop_staff';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = p_staff and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;
revoke all on function app.end_shop_staff(uuid) from public, anon, authenticated;

create function public.remove_shop_staff(p_staff uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from shop_staff where vendor_id = auth.uid() and staff_id = p_staff) then raise exception 'that person is not your shop staff'; end if;
  perform app.end_shop_staff(p_staff);
end $$;

-- ===== The staff side: Join shop, Leave shop =====
create function public.my_shop_invites() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'vendor' or app.has_shop(caller) then return '[]'::jsonb; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'shop_name', v.shop_name) order by i.created_at desc)
                   from shop_staff_invites i join vendors v on v.id = i.vendor_id
                   where i.status = 'open' and i.expires_at > now() and v.approved and app.same_phone(i.phone, me.phone)), '[]'::jsonb);
end $$;

create function public.join_shop(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; inv shop_staff_invites%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller for update;
  if me.role::text = 'shop_staff' then raise exception 'you already work for a shop; leave it first'; end if;
  if me.id is null or me.role <> 'vendor' then raise exception 'this account cannot join a shop; sign in with another phone number'; end if;
  if app.has_shop(caller) then raise exception 'this phone already has a shop, so it cannot join another one'; end if;
  select * into inv from shop_staff_invites where id = p_invite for update;
  if inv.id is null or inv.status <> 'open' or inv.expires_at <= now() or not app.same_phone(inv.phone, me.phone) then raise exception 'this invitation is not valid any more'; end if;
  select * into v from vendors where id = inv.vendor_id for update;
  if v.id is null or not v.approved then raise exception 'this invitation is not valid any more'; end if;
  if (select count(*) from shop_staff where vendor_id = v.id) >= 10 then raise exception 'the shop staff list of this shop is full'; end if;
  insert into shop_staff (vendor_id, staff_id) values (v.id, caller);
  update shop_staff_invites set status = 'accepted', accepted_by = caller where id = inv.id;
  update profiles set role = 'shop_staff', franchise_id = v.franchise_id where id = caller;
  delete from vendors where id = caller;                    -- the empty shop row of a new sign-up
  perform app.queue_message(v.id, 'staff.joined', '{}'::jsonb, jsonb_build_object('screen', 'team'));
end $$;

create function public.leave_shop() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from shop_staff where staff_id = auth.uid()) then raise exception 'you do not work for a shop'; end if;
  perform app.end_shop_staff(auth.uid());
end $$;

-- ===== The orders =====
-- Everything the app shows, in one answer. Null when this person has no shop to work for. No prices, no customer: only collect_minor on a cash pickup.
create function public.store_board() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare shop uuid := app.my_shop(); v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = shop;
  if v.id is null or (v.id = auth.uid() and not app.has_shop(v.id)) then return null; end if;
  return jsonb_build_object(
    'shop_name', v.shop_name,
    'kitchen', coalesce((select c.is_restaurant from categories c where c.id = v.category_id), false),
    'is_vendor', v.id = auth.uid(),
    'drivers', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = v.id and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled'))) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = v.id), '[]'::jsonb),
    'orders', coalesce((select jsonb_agg(jsonb_build_object(
                          'id', o.id, 'status', o.status, 'created_at', o.created_at, 'ready_at', o.ready_at, 'fulfilment', o.fulfilment, 'driver_id', o.assigned_driver,
                          'collect_minor', case when o.fulfilment = 'pickup' and o.payment_method = 'cash' then o.locked_price_minor + o.approved_extras_minor end,
                          'currency', o.currency,
                          'items', (select jsonb_agg(jsonb_build_object('title', i.title, 'quantity', i.quantity, 'choices', (select coalesce(jsonb_agg(c->>'title'), '[]'::jsonb) from jsonb_array_elements(i.choices) c)) order by i.title, i.id)
                                    from order_items i where i.order_id = o.id)) order by o.created_at)
                        from orders o where o.vendor_id = v.id and o.status not in ('done', 'cancelled') and app.is_store_order(o)), '[]'::jsonb));
end $$;

-- The order, locked, when it belongs to this person's shop and to Kitchen / BackStore.
create function app.store_order(p_order uuid) returns orders
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id is distinct from app.my_shop() or not app.is_store_order(o) then raise exception 'order not found'; end if;
  return o;
end $$;
revoke all on function app.store_order(uuid) from public, anon, authenticated;

-- Accept or Decline a new order. Only while it is New: after that only the vendor can cancel, in the vendor app.
create function public.store_answer(p_order uuid, p_accept boolean) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order); wanted app.order_status := case when p_accept then 'accepted' else 'cancelled' end;
begin
  if p_accept is null then raise exception 'not allowed'; end if;
  if o.status <> 'requested' then raise exception 'illegal order transition % -> %', o.status, wanted; end if;
  update orders set status = wanted where id = o.id;
end $$;

-- Ready, or back to Preparing after a mistake. The driver and a customer who picks it up hear that it is ready.
create function public.store_ready(p_order uuid, p_ready boolean) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order);
begin
  if p_ready is null then raise exception 'not allowed'; end if;
  if o.status <> 'accepted' then raise exception 'illegal order transition % -> ready', o.status; end if;
  if p_ready = (o.ready_at is not null) then return; end if;
  perform set_config('app.order_internal', '1', true);
  update orders set ready_at = case when p_ready then now() end where id = o.id;
  perform set_config('app.order_internal', '', true);
  if not p_ready then return; end if;
  if o.fulfilment = 'pickup' then
    perform app.queue_message(o.customer_id, 'order.ready_pickup', '{}'::jsonb, jsonb_build_object('orderId', o.id));
  elsif o.assigned_driver is not null then
    perform app.queue_message(o.assigned_driver, 'job.ready', '{}'::jsonb, jsonb_build_object('orderId', o.id));
  end if;
end $$;

-- A pickup is handed over at the counter: the proof photo (already uploaded) as for every order, and the customer's code when they show it.
create function public.store_hand_over(p_order uuid, p_photo text, p_code text default null) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order); typed text := nullif(btrim(p_code), '');
begin
  if o.fulfilment <> 'pickup' then raise exception 'only a pickup is handed over in the shop'; end if;
  if not (o.status = 'started' or (o.status = 'accepted' and o.ready_at is not null)) then raise exception 'illegal order transition % -> done', o.status; end if;
  if typed is not null and typed is distinct from (select code from order_completion_codes where order_id = o.id) then raise exception 'wrong code'; end if;
  if o.status = 'accepted' then update orders set status = 'started' where id = o.id; end if;  -- 'started' already when the vendor pressed Start work
  perform public.add_order_photo(o.id, 'proof', p_photo);
  update orders set status = 'done' where id = o.id;
  if typed is not null then
    perform set_config('app.order_internal', '1', true);
    update orders set completion_confirmed_at = now(), completion_method = 'code' where id = o.id;
    perform set_config('app.order_internal', '', true);
  end if;
end $$;

-- ===== Existing rules that now know Shop staff =====
-- ready_at changes only through store_ready; an order declined by Shop staff counts as declined by the vendor.
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor
       or new.ready_at is distinct from old.ready_at then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id or app.works_at(old.vendor_id) then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;
-- The proof photo of a pickup may be added by Shop staff (0048 had the vendor and the assigned driver).
create or replace function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or (o.fulfilment = 'pickup' and app.works_at(o.vendor_id))
           or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;
create or replace function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or (o.vendor_id <> caller and not app.drives(o.vendor_id, o.assigned_driver) and not (o.fulfilment = 'pickup' and app.works_at(o.vendor_id))) then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;
-- Assign: the vendor, or Shop staff of that shop (Manual).
create or replace function public.assign_order(p_order uuid, p_driver uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id is distinct from app.my_shop() then raise exception 'order not found'; end if;
  if o.status <> 'accepted' then raise exception 'an order can be assigned after you accept it and before it is on the way'; end if;
  if p_driver is not null and not exists (select 1 from team_members where vendor_id = o.vendor_id and driver_id = p_driver) then
    raise exception 'that driver is not on your Team';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = p_driver where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;
-- Shop staff hear about a new order too. The items are saved after the order, so this looks at the first product of the order.
create function app.push_new_store_order() returns trigger language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  select * into o from orders where id = new.order_id;
  if o.status = 'requested' and o.fulfilment <> 'at_my_place' and exists (select 1 from offers where id = new.offer_id and type = 'product')
     and not exists (select 1 from order_items i join offers f on f.id = i.offer_id where i.order_id = o.id and i.id <> new.id and f.type = 'product') then
    perform app.queue_message(s.staff_id, 'order.new_request', '{}'::jsonb, jsonb_build_object('orderId', o.id)) from shop_staff s where s.vendor_id = o.vendor_id;
  end if;
  return null;
end $$;
create trigger order_items_push_store after insert on order_items for each row execute function app.push_new_store_order();
revoke all on function app.push_new_store_order() from public, anon, authenticated;

-- ===== Messages =====
insert into message_templates (key, title_en, body_en) values
  ('order.ready_pickup', 'Your order is ready', 'You can pick it up now. Show your code at the counter.'),
  ('job.ready', 'An order is ready', 'You can collect it from the shop now.'),
  ('staff.joined', 'New shop staff', 'Someone you invited joined your shop.')
on conflict (key) do nothing;
insert into message_template_texts (key, language_code, title, body, source) values
  ('order.ready_pickup', 'th', 'คำสั่งซื้อของคุณพร้อมแล้ว', 'มารับได้เลย กรุณาแสดงรหัสของคุณที่เคาน์เตอร์', 'typed'),
  ('job.ready', 'th', 'คำสั่งซื้อพร้อมแล้ว', 'ไปรับของที่ร้านได้เลย', 'typed'),
  ('staff.joined', 'th', 'มีพนักงานร้านคนใหม่', 'คนที่คุณเชิญเข้าร่วมร้านแล้ว', 'typed')
on conflict (key, language_code) do nothing;

-- The new app can receive notifications.
alter table device_push_tokens drop constraint device_push_tokens_app_check;
alter table device_push_tokens add constraint device_push_tokens_app_check check (app in ('customer', 'vendor', 'store'));

revoke all on function public.invite_shop_staff(text), public.cancel_shop_staff_invite(uuid), public.my_shop_staff(), public.remove_shop_staff(uuid), public.my_shop_invites(), public.join_shop(uuid),
  public.leave_shop(), public.store_board(), public.store_answer(uuid, boolean), public.store_ready(uuid, boolean), public.store_hand_over(uuid, text, text) from public, anon;
grant execute on function public.invite_shop_staff(text), public.cancel_shop_staff_invite(uuid), public.my_shop_staff(), public.remove_shop_staff(uuid), public.my_shop_invites(), public.join_shop(uuid),
  public.leave_shop(), public.store_board(), public.store_answer(uuid, boolean), public.store_ready(uuid, boolean), public.store_hand_over(uuid, text, text) to authenticated;
''')

p.replace_once('CLAUDE.md',
'''- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor, apps/web.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, i18n, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app goes in apps/store when it is built.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: http://localhost:3001/ (the website, started with `npm --workspace @lelelolo/web run dev`).
''',
'''- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor, apps/store (Kitchen / BackStore), apps/web.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, i18n, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app is apps/store.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: http://localhost:3001/ (the website, started with `npm --workspace @lelelolo/web run dev`).
''')

p.replace_once('apps/customer/app/(tabs)/activity.tsx',
'''import { sizes, spacing, nativeText } from '@lelelolo/tokens';
import { statusLabel, type Progress } from '@lelelolo/types';
import { ActivityRow, EmptyState, PillButton, Screen, ShortcutCard } from '@lelelolo/ui';
''',
'''import { sizes, spacing, nativeText } from '@lelelolo/tokens';
import { orderStatusText, type Progress } from '@lelelolo/types';
import { ActivityRow, EmptyState, PillButton, Screen, ShortcutCard } from '@lelelolo/ui';
''')

p.replace_once('apps/customer/app/(tabs)/activity.tsx',
'''              when={r.when}
              status={statusLabel[r.order.status]}
              onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
''',
'''              when={r.when}
              status={orderStatusText(r.order)}
              onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
''')

p.replace_once('apps/customer/app/activity-history.tsx',
'''import { spacing, nativeText } from '@lelelolo/tokens';
import { statusLabel } from '@lelelolo/types';
import { ActivityRow, Chip, EmptyState, Screen } from '@lelelolo/ui';
''',
'''import { spacing, nativeText } from '@lelelolo/tokens';
import { orderStatusText } from '@lelelolo/types';
import { ActivityRow, Chip, EmptyState, Screen } from '@lelelolo/ui';
''')

p.replace_once('apps/customer/app/activity-history.tsx',
'''            when={r.when}
            status={statusLabel[r.order.status]}
            onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
''',
'''            when={r.when}
            status={orderStatusText(r.order)}
            onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
''')

p.replace_once('apps/vendor/app/team.tsx',
'''import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';
''',
'''import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { ShopStaff } from '../src/components/ShopStaff';
import { useApis } from '../src/state/AuthProvider';
''')

p.replace_once('apps/vendor/app/team.tsx',
'''      ))}
    </Screen>
''',
'''      ))}

      <ShopStaff />
    </Screen>
''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''
type Category = { id: string; group_name: string; name: string; instant_request: boolean; active: boolean; required_documents: string[]; disclaimer_en: string | null; icon: string | null; icon_path: string | null; group_id: string; sort_order: number; privacy_level: PrivacyLevel };

''',
'''
type Category = { id: string; group_name: string; name: string; instant_request: boolean; is_restaurant: boolean; active: boolean; required_documents: string[]; disclaimer_en: string | null; icon: string | null; icon_path: string | null; group_id: string; sort_order: number; privacy_level: PrivacyLevel };

''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''  const client = getClient();
  const { data, error, loading, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, icon, icon_path, group_id, sort_order, instant_request, active, required_documents, disclaimer_en, privacy_level').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const [moveMessage, setMoveMessage] = useState<string | null>(null);
''',
'''  const client = getClient();
  const { data, error, loading, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, icon, icon_path, group_id, sort_order, instant_request, is_restaurant, active, required_documents, disclaimer_en, privacy_level').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const [moveMessage, setMoveMessage] = useState<string | null>(null);
''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''  };
  const patch = (id: string, change: Partial<Pick<Category, 'instant_request' | 'active'>>) =>
    run(async () => (client ? client.from('categories').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', reload);
''',
'''  };
  const patch = (id: string, change: Partial<Pick<Category, 'instant_request' | 'is_restaurant' | 'active'>>) =>
    run(async () => (client ? client.from('categories').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', reload);
''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''      <Card title="Service categories" action={<Button label="Add group & category" onClick={() => setManage(true)} />}>
        <Muted>"Request now" lets customers ask for this service and get offers within minutes. Turn it on only for urgent services such as plumbing or electrical. Hiding a category hides it from new shops and search.</Muted>
        {error ? <Notice kind="error">{error}</Notice> : null}
''',
'''      <Card title="Service categories" action={<Button label="Add group & category" onClick={() => setManage(true)} />}>
        <Muted>"Request now" lets customers ask for this service and get offers within minutes. Turn it on only for urgent services such as plumbing or electrical. "Restaurant" decides the name of the order app for shops in this category: Kitchen when it is on, BackStore when it is off. Hiding a category hides it from new shops and search.</Muted>
        {error ? <Notice kind="error">{error}</Notice> : null}
''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''        <Table
          head={['Group', 'Category', 'Icon', 'Request now', 'Visible']}
          empty="No categories yet."
''',
'''        <Table
          head={['Group', 'Category', 'Icon', 'Request now', 'Restaurant', 'Visible']}
          empty="No categories yet."
''')

p.replace_once('apps/web/src/app/admin/categories/page.tsx',
'''            <Switch key={`i${c.id}`} label={c.instant_request ? 'On' : 'Off'} value={c.instant_request} disabled={busy} onChange={(v) => { void patch(c.id, { instant_request: v }); }} />,
            <Switch key={`a${c.id}`} label={c.active ? 'Shown' : 'Hidden'} value={c.active} disabled={busy} onChange={(v) => { void patch(c.id, { active: v }); }} />,
''',
'''            <Switch key={`i${c.id}`} label={c.instant_request ? 'On' : 'Off'} value={c.instant_request} disabled={busy} onChange={(v) => { void patch(c.id, { instant_request: v }); }} />,
            <Switch key={`r${c.id}`} label={c.is_restaurant ? 'On' : 'Off'} value={c.is_restaurant} disabled={busy} onChange={(v) => { void patch(c.id, { is_restaurant: v }); }} />,
            <Switch key={`a${c.id}`} label={c.active ? 'Shown' : 'Hidden'} value={c.active} disabled={busy} onChange={(v) => { void patch(c.id, { active: v }); }} />,
''')

p.replace_once('apps/web/src/lib/access.ts',
'''export type Role = 'master' | 'franchise' | 'vendor' | 'customer' | 'driver' | 'affiliate';
/** master: the Master only. franchise: franchise pages (the Master opens them too). staff: pages every staff member has for themselves (Theme). */
''',
'''export type Role = 'master' | 'franchise' | 'vendor' | 'customer' | 'driver' | 'affiliate' | 'shop_staff';
/** master: the Master only. franchise: franchise pages (the Master opens them too). staff: pages every staff member has for themselves (Theme). */
''')

p.replace_once('docs/MASTER_PLAN.md',
'''### Who uses what
Four products in total: the **customer app** and the **vendor app** (both mobile), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, not built yet).

''',
'''### Who uses what
Four products in total: the **customer app** and the **vendor app** (both mobile), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, built with Manual the same day).

''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** (planned) | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings |
| **Affiliate / Reseller** | Customer app and vendor app (Affiliate program), website affiliate page | Referral code and link, referrals, commission |
''',
'''| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings; the only amount they see is the cash to collect on a pickup |
| **Affiliate / Reseller** | Customer app and vendor app (Affiliate program), website affiliate page | Referral code and link, referrals, commission |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Services**, **Products**, **Stock**, **Edit service**, **Edit product**, **Move to Products** | Vendor app, Account menu: the two item screens; how many of a product are left; the buttons that change an item or turn a service into a product. Customer app and website shop page: the two parts Services and Products | Offer type service or product, with stock (section 6) and "a catalog of services and products" (Release 1); approved 2026-12-30; built in migration 0110 |
| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; the Vendor rules page exists with currency and delivery fee only (2026-12-30), the rest is not built yet |
''',
'''| **Services**, **Products**, **Stock**, **Edit service**, **Edit product**, **Move to Products** | Vendor app, Account menu: the two item screens; how many of a product are left; the buttons that change an item or turn a service into a product. Customer app and website shop page: the two parts Services and Products | Offer type service or product, with stock (section 6) and "a catalog of services and products" (Release 1); approved 2026-12-30; built in migration 0110 |
| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built with Manual (migration 0113), Auto is not built yet |
| **Invite shop staff**, **Join shop**, **Leave shop**, **Restaurant** | Vendor app, Team screen: the button that invites Shop staff; Kitchen / BackStore: the buttons Shop staff tap to accept an invitation or to leave; website, Admin, Categories: the slide toggle that makes shops of a category see Kitchen (on) or BackStore (off) | Same section and "Who uses what", Shop staff; approved by the user 2026-12-30; built (migration 0113) |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; the Vendor rules page exists with currency and delivery fee only (2026-12-30), the rest is not built yet |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products (built), 2 Options, Delivery fee and Minimum order, with Shop currency (built 2026-12-30), 3 Kitchen / BackStore with Manual, 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
''',
'''### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products (built), 2 Options, Delivery fee and Minimum order, with Shop currency (built 2026-12-30), 3 Kitchen / BackStore with Manual (built 2026-12-30), 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. Code goes in the monorepo as apps/store.

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready).

''')

p.replace_once('docs/MASTER_PLAN.md',
'''- A simple affiliate program in Release 1.1, with manual monthly payouts.
- Three products: a customer app and a vendor app (both mobile, with driver mode inside the vendor app for now), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30.
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).
''',
'''- A simple affiliate program in Release 1.1, with manual monthly payouts.
- Three products: a customer app and a vendor app (both mobile, with driver mode inside the vendor app for now), plus one website (admin, franchise dashboard, public shop pages), built from one shared codebase. A fourth, the Kitchen / BackStore app, was added on 2026-12-30 (apps/store).
- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).
''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Shop currency, Delivery fee, Minimum order and Options (2026-12-30, patch 303, migrations 0111 and 0112 applied to TEST 2026-12-30: every function matches the files, and a rolled-back trial of an item with options, a delivery fee, an order and a currency change passed). Checked in a browser against a local database with shops in THB, USD and JPY, not on a phone. Vendor rules exists as a page with currency and delivery fee only. Choices made while building, to confirm: a started km counts as a whole km; the minimum order and Free delivery over look at the items before a coupon; a shop that never set a fee delivers for free; after a currency change, saving a new price puts the item back on sale. Known gap: the price filter steps (300, 500, 1000, 2000) are the same numbers in every currency.
''',
'''## Current position
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113, NOT yet applied to TEST): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
- Shop currency, Delivery fee, Minimum order and Options (2026-12-30, patch 303, migrations 0111 and 0112 applied to TEST 2026-12-30: every function matches the files, and a rolled-back trial of an item with options, a delivery fee, an order and a currency change passed). Checked in a browser against a local database with shops in THB, USD and JPY, not on a phone. Vendor rules exists as a page with currency and delivery fee only. Choices made while building, to confirm: a started km counts as a whole km; the minimum order and Free delivery over look at the items before a coupon; a shop that never set a fee delivers for free; after a currency change, saving a new price puts the item back on sale. Known gap: the price filter steps (300, 500, 1000, 2000) are the same numbers in every currency.
''')

p.replace_once('docs/STATUS.md',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: try checklist items 96 and 97, then the Kitchen / BackStore app with Manual.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''',
'''- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: apply migration 0113 to TEST (needs the user's OK), run npm install, try checklist items 96, 97 and 98; then Lalamove, then Auto.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''')

p.replace_once('package-lock.json',
'''  "name": "lelelolo",
  "version": "0.0.12",
  "lockfileVersion": 3,
''',
'''  "name": "lelelolo",
  "version": "0.0.14",
  "lockfileVersion": 3,
''')

p.replace_once('package-lock.json',
'''      "name": "lelelolo",
      "version": "0.0.12",
      "workspaces": [
''',
'''      "name": "lelelolo",
      "version": "0.0.14",
      "workspaces": [
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/customer",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/customer",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''    },
    "apps/customer/node_modules/@react-native-async-storage/async-storage": {
      "version": "1.23.1",
      "resolved": "https://registry.npmjs.org/@react-native-async-storage/async-storage/-/async-storage-1.23.1.tgz",
      "integrity": "sha512-Qd2kQ3yi6Y3+AcUlrHxSLlnBvpdCEMVGFlVBneVOjaFaPU61g1huc38g339ysXspwY1QZA2aNhrk/KlHGO+ewA==",
      "license": "MIT",
      "dependencies": {
        "merge-options": "^3.0.4"
      },
      "peerDependencies": {
        "react-native": "^0.0.0-0 || >=0.60 <1.0"
      }
    },
    "apps/customer/node_modules/@shopify/flash-list": {
''',
'''    },
    "apps/customer/node_modules/@shopify/flash-list": {
''')

p.replace_once('package-lock.json',
'''        "react-native": "*"
      }
    },
    "apps/customer/node_modules/expo-status-bar": {
      "version": "2.0.1",
      "resolved": "https://registry.npmjs.org/expo-status-bar/-/expo-status-bar-2.0.1.tgz",
      "integrity": "sha512-AkIPX7jWHRPp83UBZ1iXtVvyr0g+DgBVvIXTtlmPtmUsm8Vq9Bb5IGj86PW8osuFlgoTVAg7HI/+Ok7yEYwiRg==",
      "license": "MIT",
      "peerDependencies": {
        "react": "*",
        "react-native": "*"
      }
    },
    "apps/customer/node_modules/merge-options": {
      "version": "3.0.4",
      "resolved": "https://registry.npmjs.org/merge-options/-/merge-options-3.0.4.tgz",
      "integrity": "sha512-2Sug1+knBjkaMsMgf1ctR1Ujx+Ayku4EdJN4Z+C2+JzoeF7A3OZ9KM2GY0CpQS51NR61LTurMJrRKPhSs3ZRTQ==",
      "license": "MIT",
      "dependencies": {
        "is-plain-obj": "^2.1.0"
      },
      "engines": {
        "node": ">=10"
      }
''',
'''        "react-native": "*"
      }
''')

p.replace_once('package-lock.json',
'''    },
    "apps/customer/node_modules/react-native-url-polyfill": {
      "version": "2.0.0",
      "resolved": "https://registry.npmjs.org/react-native-url-polyfill/-/react-native-url-polyfill-2.0.0.tgz",
      "integrity": "sha512-My330Do7/DvKnEvwQc0WdcBnFPploYKp9CYlefDXzIdEaA+PAhDYllkvGeEroEzvc4Kzzj2O4yVdz8v6fjRvhA==",
      "license": "MIT",
      "dependencies": {
        "whatwg-url-without-unicode": "8.0.0-3"
      },
      "peerDependencies": {
        "react-native": "*"
      }
    },
    "apps/customer/node_modules/recyclerlistview": {
''',
'''    },
    "apps/customer/node_modules/recyclerlistview": {
''')

p.replace_once('package-lock.json',
'''    },
    "apps/vendor": {
      "name": "@lelelolo/vendor",
      "version": "0.0.12",
      "dependencies": {
''',
'''    },
    "apps/store": {
      "name": "@lelelolo/store",
      "version": "0.0.14",
      "dependencies": {
        "@expo/vector-icons": "^14.0.4",
        "@lelelolo/i18n": "*",
        "@lelelolo/supabase": "*",
        "@lelelolo/tokens": "*",
        "@lelelolo/types": "*",
        "@lelelolo/ui": "*",
        "@react-native-async-storage/async-storage": "1.23.1",
        "expo": "~52.0.0",
        "expo-av": "~15.0.2",
        "expo-constants": "~17.0.8",
        "expo-device": "~7.0.2",
        "expo-font": "~13.0.4",
        "expo-image-picker": "~16.0.3",
        "expo-keep-awake": "~14.0.3",
        "expo-linking": "~7.0.5",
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
    },
    "apps/store/node_modules/expo-av": {
      "version": "15.0.2",
      "resolved": "https://registry.npmjs.org/expo-av/-/expo-av-15.0.2.tgz",
      "integrity": "sha512-AHIHXdqLgK1dfHZF0JzX3YSVySGMrWn9QtPzaVjw54FAzvXfMt4sIoq4qRL/9XWCP9+ICcCs/u3EcvmxQjrfcA==",
      "deprecated": "expo-av is deprecated. Use expo-audio and expo-video instead.",
      "license": "MIT",
      "peerDependencies": {
        "expo": "*",
        "react": "*",
        "react-native": "*",
        "react-native-web": "*"
      },
      "peerDependenciesMeta": {
        "react-native-web": {
          "optional": true
        }
      }
    },
    "apps/vendor": {
      "name": "@lelelolo/vendor",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''    },
    "apps/vendor/node_modules/@react-native-async-storage/async-storage": {
      "version": "1.23.1",
      "resolved": "https://registry.npmjs.org/@react-native-async-storage/async-storage/-/async-storage-1.23.1.tgz",
      "integrity": "sha512-Qd2kQ3yi6Y3+AcUlrHxSLlnBvpdCEMVGFlVBneVOjaFaPU61g1huc38g339ysXspwY1QZA2aNhrk/KlHGO+ewA==",
      "license": "MIT",
      "dependencies": {
        "merge-options": "^3.0.4"
      },
      "peerDependencies": {
        "react-native": "^0.0.0-0 || >=0.60 <1.0"
      }
    },
    "apps/vendor/node_modules/expo-status-bar": {
      "version": "2.0.1",
      "resolved": "https://registry.npmjs.org/expo-status-bar/-/expo-status-bar-2.0.1.tgz",
      "integrity": "sha512-AkIPX7jWHRPp83UBZ1iXtVvyr0g+DgBVvIXTtlmPtmUsm8Vq9Bb5IGj86PW8osuFlgoTVAg7HI/+Ok7yEYwiRg==",
      "license": "MIT",
      "peerDependencies": {
        "react": "*",
        "react-native": "*"
      }
    },
    "apps/vendor/node_modules/merge-options": {
      "version": "3.0.4",
      "resolved": "https://registry.npmjs.org/merge-options/-/merge-options-3.0.4.tgz",
      "integrity": "sha512-2Sug1+knBjkaMsMgf1ctR1Ujx+Ayku4EdJN4Z+C2+JzoeF7A3OZ9KM2GY0CpQS51NR61LTurMJrRKPhSs3ZRTQ==",
      "license": "MIT",
      "dependencies": {
        "is-plain-obj": "^2.1.0"
      },
      "engines": {
        "node": ">=10"
      }
    },
    "apps/vendor/node_modules/react-native-url-polyfill": {
      "version": "2.0.0",
      "resolved": "https://registry.npmjs.org/react-native-url-polyfill/-/react-native-url-polyfill-2.0.0.tgz",
      "integrity": "sha512-My330Do7/DvKnEvwQc0WdcBnFPploYKp9CYlefDXzIdEaA+PAhDYllkvGeEroEzvc4Kzzj2O4yVdz8v6fjRvhA==",
      "license": "MIT",
      "dependencies": {
        "whatwg-url-without-unicode": "8.0.0-3"
      },
      "peerDependencies": {
        "react-native": "*"
      }
    },
    "apps/web": {
      "name": "@lelelolo/web",
      "version": "0.0.12",
      "dependencies": {
''',
'''    },
    "apps/web": {
      "name": "@lelelolo/web",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''    },
    "node_modules/@lelelolo/supabase": {
''',
'''    },
    "node_modules/@lelelolo/store": {
      "resolved": "apps/store",
      "link": true
    },
    "node_modules/@lelelolo/supabase": {
''')

p.replace_once('package-lock.json',
'''      },
      "peerDependencies": {
        "react": "^16.8 || ^17.0 || ^18.0"
      }
    },
    "node_modules/@react-native/assets-registry": {
''',
'''      },
      "peerDependencies": {
        "react": "^16.8 || ^17.0 || ^18.0"
      }
    },
    "node_modules/@react-native-async-storage/async-storage": {
      "version": "1.23.1",
      "resolved": "https://registry.npmjs.org/@react-native-async-storage/async-storage/-/async-storage-1.23.1.tgz",
      "integrity": "sha512-Qd2kQ3yi6Y3+AcUlrHxSLlnBvpdCEMVGFlVBneVOjaFaPU61g1huc38g339ysXspwY1QZA2aNhrk/KlHGO+ewA==",
      "license": "MIT",
      "dependencies": {
        "merge-options": "^3.0.4"
      },
      "peerDependencies": {
        "react-native": "^0.0.0-0 || >=0.60 <1.0"
      }
    },
    "node_modules/@react-native/assets-registry": {
''')

p.replace_once('package-lock.json',
'''    },
    "node_modules/exponential-backoff": {
''',
'''    },
    "node_modules/expo-status-bar": {
      "version": "2.0.1",
      "resolved": "https://registry.npmjs.org/expo-status-bar/-/expo-status-bar-2.0.1.tgz",
      "integrity": "sha512-AkIPX7jWHRPp83UBZ1iXtVvyr0g+DgBVvIXTtlmPtmUsm8Vq9Bb5IGj86PW8osuFlgoTVAg7HI/+Ok7yEYwiRg==",
      "license": "MIT",
      "peerDependencies": {
        "react": "*",
        "react-native": "*"
      }
    },
    "node_modules/exponential-backoff": {
''')

p.replace_once('package-lock.json',
'''      "version": "2.1.0",
      "license": "MIT",
''',
'''      "version": "2.1.0",
      "resolved": "https://registry.npmjs.org/is-plain-obj/-/is-plain-obj-2.1.0.tgz",
      "integrity": "sha512-YWnfyRwxL/+SsrWYfOpUtz5b3YD+nyfkHvjbcanzk8zgyO4ASD67uVMRt8k5bM4lLMDnXfriRhOpemw+NfT1eA==",
      "license": "MIT",
''')

p.replace_once('package-lock.json',
'''      "integrity": "sha512-zYiwtZUcYyXKo/np96AGZAckk+FWWsUdJ3cHGGmld7+AhvcWmQyGCYUh1hc4Q/pkOhb65dQR/pqCyK0cOaHz4Q==",
      "license": "MIT"
    },
    "node_modules/merge-stream": {
''',
'''      "integrity": "sha512-zYiwtZUcYyXKo/np96AGZAckk+FWWsUdJ3cHGGmld7+AhvcWmQyGCYUh1hc4Q/pkOhb65dQR/pqCyK0cOaHz4Q==",
      "license": "MIT"
    },
    "node_modules/merge-options": {
      "version": "3.0.4",
      "resolved": "https://registry.npmjs.org/merge-options/-/merge-options-3.0.4.tgz",
      "integrity": "sha512-2Sug1+knBjkaMsMgf1ctR1Ujx+Ayku4EdJN4Z+C2+JzoeF7A3OZ9KM2GY0CpQS51NR61LTurMJrRKPhSs3ZRTQ==",
      "license": "MIT",
      "dependencies": {
        "is-plain-obj": "^2.1.0"
      },
      "engines": {
        "node": ">=10"
      }
    },
    "node_modules/merge-stream": {
''')

p.replace_once('package-lock.json',
'''        "warn-once": "^0.1.0"
      },
      "peerDependencies": {
        "react": "*",
        "react-native": "*"
      }
    },
    "node_modules/react-native/node_modules/@react-native/codegen": {
''',
'''        "warn-once": "^0.1.0"
      },
      "peerDependencies": {
        "react": "*",
        "react-native": "*"
      }
    },
    "node_modules/react-native-url-polyfill": {
      "version": "2.0.0",
      "resolved": "https://registry.npmjs.org/react-native-url-polyfill/-/react-native-url-polyfill-2.0.0.tgz",
      "integrity": "sha512-My330Do7/DvKnEvwQc0WdcBnFPploYKp9CYlefDXzIdEaA+PAhDYllkvGeEroEzvc4Kzzj2O4yVdz8v6fjRvhA==",
      "license": "MIT",
      "dependencies": {
        "whatwg-url-without-unicode": "8.0.0-3"
      },
      "peerDependencies": {
        "react-native": "*"
      }
    },
    "node_modules/react-native/node_modules/@react-native/codegen": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/db-tests",
      "version": "0.0.12",
      "devDependencies": {
''',
'''      "name": "@lelelolo/db-tests",
      "version": "0.0.14",
      "devDependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/discovery",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/discovery",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/i18n",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/i18n",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/supabase",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/supabase",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/tokens",
      "version": "0.0.12"
    },
''',
'''      "name": "@lelelolo/tokens",
      "version": "0.0.14"
    },
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/types",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/types",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/ui",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/ui",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('package-lock.json',
'''      "name": "@lelelolo/vendor-core",
      "version": "0.0.12",
      "dependencies": {
''',
'''      "name": "@lelelolo/vendor-core",
      "version": "0.0.14",
      "dependencies": {
''')

p.replace_once('packages/db-tests/src/harness.ts',
'''  await db.exec(migration('0112_delivery_and_options.sql'));
  await db.exec(`
''',
'''  await db.exec(migration('0112_delivery_and_options.sql'));
  await db.exec(migration('0113_kitchen_backstore.sql'));
  await db.exec(`
''')

p.replace_once('packages/db-tests/src/messageSeed.test.ts',
'''    const { rows } = await su(`select m.key, m.title_en, m.body_en, t.title as title_th, t.body as body_th from message_templates m left join message_template_texts t on t.key = m.key and t.language_code = 'th' order by m.key`);
    expect(rows.length).toBe(50);
    for (const r of rows) {
''',
'''    const { rows } = await su(`select m.key, m.title_en, m.body_en, t.title as title_th, t.body as body_th from message_templates m left join message_template_texts t on t.key = m.key and t.language_code = 'th' order by m.key`);
    expect(rows.length).toBe(53);
    for (const r of rows) {
''')

p.replace_once('packages/i18n/src/coverage.test.ts',
'''const SCANNED = [
  'apps/customer/app', 'apps/customer/src', 'apps/vendor/app', 'apps/vendor/src',
  'packages/ui/src', 'packages/supabase/src', 'packages/types/src', 'packages/vendor-core/src', 'packages/discovery/src',
''',
'''const SCANNED = [
  'apps/customer/app', 'apps/customer/src', 'apps/vendor/app', 'apps/vendor/src', 'apps/store/app', 'apps/store/src',
  'packages/ui/src', 'packages/supabase/src', 'packages/types/src', 'packages/vendor-core/src', 'packages/discovery/src',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'team.finished': '{{count}} jobs finished',
} as const;
''',
'''  'team.finished': '{{count}} jobs finished',
  'order.status.ready': 'Ready',
  'trust.code.helpCounter': 'Show this code at the counter when you pick up your order.',
  'err.cannotJoinShop': 'This phone number cannot join a shop. It already belongs to a shop, a Team or a customer.',
  'err.staffFull': 'This shop already has 10 shop staff. Remove someone first.',
  'staff.title': 'Shop staff',
  'staff.hint': 'Shop staff use the Kitchen / BackStore app: they accept new orders, mark them Ready and choose a driver. They do not see your earnings, prices or shop settings.',
  'staff.invite': 'Invite shop staff',
  'staff.phoneLabel': 'Phone number of the shop staff',
  'staff.phoneHelp': 'They sign in to the Kitchen / BackStore app with this number and tap Join shop.',
  'staff.none': 'No shop staff yet.',
  'staff.removeTitle': 'Remove this person?',
  'staff.removeBody': '{{name}} will no longer see the orders of your shop.',
  'staff.removed': 'Shop staff removed.',
  'store.kitchen': 'Kitchen',
  'store.backstore': 'BackStore',
  'store.titleBoth': 'Kitchen / BackStore',
  'store.new': 'New',
  'store.preparing': 'Preparing',
  'store.pickup': 'Pickup',
  'store.delivery': 'Delivery',
  'store.waiting': '{{count}} min',
  'store.collect': 'Cash to collect: {{amount}}',
  'store.empty': 'No orders here',
  'store.declineTitle': 'Decline this order?',
  'store.declineBody': 'The customer is told that the shop cannot take it. This cannot be undone.',
  'store.noDriver': 'No driver yet',
  'store.noTeam': 'This shop has no drivers yet. The vendor invites them in the vendor app, on the Team screen.',
  'store.assignHelp': 'Turn a driver on to give them this order. Leave all off if the shop delivers it.',
  'store.photoAdded': 'Photo ready. Mark the order as done to finish.',
  'store.codeHelp': 'Ask the customer for their code. You can leave it empty if they cannot show it.',
  'store.ringFailed': 'The tablet could not play the sound. Tap the screen once and check the volume.',
  'store.offline': 'Not up to date: {{reason}}',
  'store.join': 'Join shop',
  'store.joinTitle': 'Work for {{shop}}',
  'store.joinHelp': 'You will see the orders of this shop. You can leave at any time.',
  'store.noShop': 'No shop yet',
  'store.noShopHelp': 'Ask the vendor to invite this phone number: vendor app, Team, Invite shop staff. The invitation then shows here.',
  'store.leave': 'Leave shop',
  'store.leaveTitle': 'Leave this shop?',
  'store.leaveBody': 'You will no longer see the orders of {{shop}}. The vendor can invite you again.',
} as const;
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'team.finished': 'งานเสร็จแล้ว {{count}}',
};
''',
'''  'team.finished': 'งานเสร็จแล้ว {{count}}',
  'order.status.ready': 'พร้อมแล้ว',
  'trust.code.helpCounter': 'แสดงรหัสนี้ที่เคาน์เตอร์เมื่อมารับสินค้า',
  'err.cannotJoinShop': 'เบอร์นี้เข้าร่วมร้านไม่ได้ เพราะใช้กับร้าน ทีม หรือบัญชีลูกค้าอยู่แล้ว',
  'err.staffFull': 'ร้านนี้มีพนักงานครบ 10 คนแล้ว นำคนอื่นออกก่อน',
  'staff.title': 'พนักงานร้าน',
  'staff.hint': 'พนักงานร้านใช้แอปครัว / หลังร้าน เพื่อรับคำสั่งซื้อใหม่ แจ้งว่าพร้อม และเลือกคนขับ โดยไม่เห็นรายได้ ราคา หรือการตั้งค่าร้านของคุณ',
  'staff.invite': 'เชิญพนักงานร้าน',
  'staff.phoneLabel': 'เบอร์โทรของพนักงานร้าน',
  'staff.phoneHelp': 'พนักงานเข้าสู่ระบบแอปครัว / หลังร้านด้วยเบอร์นี้ แล้วแตะเข้าร่วมร้าน',
  'staff.none': 'ยังไม่มีพนักงานร้าน',
  'staff.removeTitle': 'นำคนนี้ออกหรือไม่',
  'staff.removeBody': '{{name}} จะไม่เห็นคำสั่งซื้อของร้านคุณอีก',
  'staff.removed': 'นำพนักงานร้านออกแล้ว',
  'store.kitchen': 'ครัว',
  'store.backstore': 'หลังร้าน',
  'store.titleBoth': 'ครัว / หลังร้าน',
  'store.new': 'ใหม่',
  'store.preparing': 'กำลังเตรียม',
  'store.pickup': 'ลูกค้ามารับ',
  'store.delivery': 'จัดส่ง',
  'store.waiting': '{{count}} นาที',
  'store.collect': 'เก็บเงินสด: {{amount}}',
  'store.empty': 'ไม่มีคำสั่งซื้อ',
  'store.declineTitle': 'ปฏิเสธคำสั่งซื้อนี้หรือไม่',
  'store.declineBody': 'ลูกค้าจะได้รับแจ้งว่าร้านรับไม่ได้ และย้อนกลับไม่ได้',
  'store.noDriver': 'ยังไม่มีคนขับ',
  'store.noTeam': 'ร้านนี้ยังไม่มีคนขับ เจ้าของร้านเชิญได้ในแอปผู้ให้บริการ ที่หน้าทีม',
  'store.assignHelp': 'เปิดชื่อคนขับเพื่อมอบคำสั่งซื้อนี้ หรือปิดทั้งหมดถ้าร้านจัดส่งเอง',
  'store.photoAdded': 'ถ่ายรูปแล้ว แตะทำเสร็จแล้วเพื่อจบคำสั่งซื้อ',
  'store.codeHelp': 'ขอรหัสจากลูกค้า ถ้าลูกค้าแสดงไม่ได้ให้เว้นว่างไว้',
  'store.ringFailed': 'แท็บเล็ตเล่นเสียงไม่ได้ แตะหน้าจอหนึ่งครั้งและตรวจสอบระดับเสียง',
  'store.offline': 'ข้อมูลยังไม่ล่าสุด: {{reason}}',
  'store.join': 'เข้าร่วมร้าน',
  'store.joinTitle': 'ทำงานให้ {{shop}}',
  'store.joinHelp': 'คุณจะเห็นคำสั่งซื้อของร้านนี้ และออกได้ทุกเมื่อ',
  'store.noShop': 'ยังไม่มีร้าน',
  'store.noShopHelp': 'ขอให้เจ้าของร้านเชิญเบอร์นี้ในแอปผู้ให้บริการ ที่หน้าทีม แตะเชิญพนักงานร้าน แล้วคำเชิญจะแสดงที่นี่',
  'store.leave': 'ออกจากร้าน',
  'store.leaveTitle': 'ออกจากร้านนี้หรือไม่',
  'store.leaveBody': 'คุณจะไม่เห็นคำสั่งซื้อของ {{shop}} อีก เจ้าของร้านเชิญคุณใหม่ได้',
};
''')

p.replace_once('packages/supabase/src/hooks.ts',
'''import type { SupabaseClient } from '@supabase/supabase-js';
import { emptyRatingStats, seedCategories, unreadCount, type NotificationView, type CategoryInfo, type RatingStats, MAX_CHAT_PHOTOS, noBeta, type BetaInfo, type MessageView, type OpenRequestView, type OrderView, type RequestOfferView, type RequestView, type HomeApp, type InboxItem, type WidgetSetting } from '@lelelolo/types';
import { createChatApi, type ChatApi, type ChatLive } from './chat';
''',
'''import type { SupabaseClient } from '@supabase/supabase-js';
import { emptyRatingStats, seedCategories, unreadCount, type NotificationView, type ShopInviteView, type StoreBoardView, type CategoryInfo, type RatingStats, MAX_CHAT_PHOTOS, noBeta, type BetaInfo, type MessageView, type OpenRequestView, type OrderView, type RequestOfferView, type RequestView, type HomeApp, type InboxItem, type WidgetSetting } from '@lelelolo/types';
import { createChatApi, type ChatApi, type ChatLive } from './chat';
''')

p.replace_once('packages/supabase/src/hooks.ts',
'''import { createTeamApi, type TeamApi } from './team';
import { createReviewsApi, REVIEW_PAGE_SIZE, type ReviewItem, type ReviewQuery, type ReviewsApi } from './reviews';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi; platform: PlatformApi; trust: TrustApi; shopFront: ShopFrontApi; delivery: DeliveryApi; rewards: RewardsApi; vouchers: VouchersApi; appearance: AppearanceApi; affiliate: AffiliateApi; account: AccountApi; campaigns: CampaignApi; verification: VerificationApi; earnings: EarningsApi; alerts: AlertsApi; beta: BetaApi; billing: BillingApi; translate: TranslateApi; team: TeamApi };

''',
'''import { createTeamApi, type TeamApi } from './team';
import { createStoreApi, type StoreApi } from './store';
import { createReviewsApi, REVIEW_PAGE_SIZE, type ReviewItem, type ReviewQuery, type ReviewsApi } from './reviews';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi; platform: PlatformApi; trust: TrustApi; shopFront: ShopFrontApi; delivery: DeliveryApi; rewards: RewardsApi; vouchers: VouchersApi; appearance: AppearanceApi; affiliate: AffiliateApi; account: AccountApi; campaigns: CampaignApi; verification: VerificationApi; earnings: EarningsApi; alerts: AlertsApi; beta: BetaApi; billing: BillingApi; translate: TranslateApi; team: TeamApi; store: StoreApi };

''')

p.replace_once('packages/supabase/src/hooks.ts',
'''const OPEN_REQUESTS_POLL_MS = 8000;

''',
'''const OPEN_REQUESTS_POLL_MS = 8000;
const STORE_POLL_MS = 5000;

''')

p.replace_once('packages/supabase/src/hooks.ts',
'''    userIdRef.current = getUserId();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client), reviews: createReviewsApi(client), platform: createPlatformApi(client), trust: createTrustApi(client), shopFront: createShopFrontApi(client), delivery: createDeliveryApi(client), rewards: createRewardsApi(client), vouchers: createVouchersApi(client, () => userIdRef.current), appearance: createAppearanceApi(client), affiliate: createAffiliateApi(client), account: createAccountApi(client, () => userIdRef.current), campaigns: createCampaignApi(client), verification: createVerificationApi(client), earnings: createEarningsApi(client), alerts: createAlertsApi(client), beta: createBetaApi(client, () => userIdRef.current), billing: createBillingApi(client), translate: createTranslateApi(client), team: createTeamApi(client) } : null), [client]);
  };
''',
'''    userIdRef.current = getUserId();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client), reviews: createReviewsApi(client), platform: createPlatformApi(client), trust: createTrustApi(client), shopFront: createShopFrontApi(client), delivery: createDeliveryApi(client), rewards: createRewardsApi(client), vouchers: createVouchersApi(client, () => userIdRef.current), appearance: createAppearanceApi(client), affiliate: createAffiliateApi(client), account: createAccountApi(client, () => userIdRef.current), campaigns: createCampaignApi(client), verification: createVerificationApi(client), earnings: createEarningsApi(client), alerts: createAlertsApi(client), beta: createBetaApi(client, () => userIdRef.current), billing: createBillingApi(client), translate: createTranslateApi(client), team: createTeamApi(client), store: createStoreApi(client) } : null), [client]);
  };
''')

p.replace_once('packages/supabase/src/hooks.ts',
'''
  return { useApis, useNotifications, useVendorReviews, useShopReviews, useOrders, useOrderDetail, useChat, useBetaInfo, useCategories, useRequest, useMyRequests, useOpenRequests, useVendorLocation, useOrderPhotos, useInbox, useHomeWidgets };
};
''',
'''
  /**
   * Kitchen / BackStore: the shop's order lists, asked again every few seconds (Shop staff cannot read the orders table, so there is no live channel).
   * `board` is undefined until the first answer and null when this person has no shop to work for; then `invites` holds the shops that invited them. The last good lists stay when a request fails.
   */
  const useStoreBoard = () => {
    const apis = useApis();
    const userId = getUserId();
    const [board, setBoard] = useState<StoreBoardView | null | undefined>(undefined);
    const [invites, setInvites] = useState<ShopInviteView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const latest = useRef(0);
    const reload = useCallback(async () => {
      if (!apis || !userId) return;
      const mine = ++latest.current;
      const r = await apis.store.board();
      const forMe = r.ok && r.data === null ? await apis.store.invitesForMe() : null;
      if (mine !== latest.current) return;
      if (!r.ok) { setError(r.message); return; }
      setBoard(r.data);
      setInvites(forMe?.ok ? forMe.data : []);
      setError(forMe && !forMe.ok ? forMe.message : null);
    }, [apis, userId]);
    useEffect(() => {
      latest.current += 1;
      setBoard(undefined); setInvites([]); setError(null);
      void reload();
      const timer = setInterval(() => { void reload(); }, STORE_POLL_MS);
      return () => clearInterval(timer);
    }, [reload]);
    return { board, invites, error, reload };
  };

  return { useApis, useStoreBoard, useNotifications, useVendorReviews, useShopReviews, useOrders, useOrderDetail, useChat, useBetaInfo, useCategories, useRequest, useMyRequests, useOpenRequests, useVendorLocation, useOrderPhotos, useInbox, useHomeWidgets };
};
''')

p.replace_once('packages/supabase/src/index.ts',
'''export * from './team';
export * from './earnings';
''',
'''export * from './team';
export * from './store';
export * from './earnings';
''')

p.replace_once('packages/supabase/src/phase5.test.ts',
'''  });
  it('reports a readable message when the file cannot be read', async () => {
''',
'''  });
  it('hands over a pickup with the photo and the code, and removes the photo again when the code is wrong', async () => {
    const good = bucket(); const done = fake({ data: null, error: null }, good);
    expect((await createPhotosApi(done.client, async () => new ArrayBuffer(10)).handOver(ID, 'x', ' ')).ok).toBe(true);
    expect(done.spy).toHaveBeenCalledWith('rpc', 'store_hand_over', expect.objectContaining({ p_order: ID, p_code: null, p_photo: expect.stringMatching(`^${ID}/`) }));
    const bad = bucket();
    const r = await createPhotosApi(fake({ error: { message: 'wrong code' } }, bad).client, async () => new ArrayBuffer(10)).handOver(ID, 'x', '1234');
    expect(r.ok).toBe(false);
    expect(good.remove).not.toHaveBeenCalled();
    expect(bad.remove).toHaveBeenCalledTimes(1);
  });
  it('reports a readable message when the file cannot be read', async () => {
''')

p.replace_once('packages/supabase/src/photos.ts',
'''
    async listOrderPhotos(orderId: string): Promise<ApiResult<OrderPhoto[]>> {
''',
'''
    /** Kitchen / BackStore: a pickup is handed over with a proof photo and, when the customer shows it, their code (migration 0113). */
    async handOver(orderId: string, uri: string, code: string): Promise<ApiResult<null>> {
      const up = await upload(ORDER_PHOTO_BUCKET, orderId, uri);
      if (!up.ok) return up;
      const { error } = await client.rpc('store_hand_over', { p_order: orderId, p_photo: up.data, p_code: code.trim() === '' ? null : code.trim() });
      if (error) {
        void client.storage.from(ORDER_PHOTO_BUCKET).remove([up.data]); // do not leave an unrecorded file behind
        return failed(error);
      }
      return ok(null);
    },

    async listOrderPhotos(orderId: string): Promise<ApiResult<OrderPhoto[]>> {
''')

p.replace_once('packages/supabase/src/push.ts',
'''};
export type PushApp = 'customer' | 'vendor';
/** The phone's language code. The database saves it only when the Master switched that language on, otherwise English. */
''',
'''};
export type PushApp = 'customer' | 'vendor' | 'store';
/** The phone's language code. The database saves it only when the Master switched that language on, otherwise English. */
''')

p.replace_once('packages/supabase/src/pushTap.test.ts',
'''    expect(notificationTarget('vendor', { requestId: A })).toBe('/requests');
    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();
''',
'''    expect(notificationTarget('vendor', { requestId: A })).toBe('/requests');
    expect(notificationTarget('store', { orderId: B })).toBe('/'); // Kitchen / BackStore has one screen
    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();
''')

p.replace_once('packages/supabase/src/pushTap.ts',
'''  if (typeof data !== 'object' || data === null) return null;
  const d = data as Record<string, unknown>;
''',
'''  if (typeof data !== 'object' || data === null) return null;
  if (app === 'store') return '/'; // Kitchen / BackStore has one screen: its order lists
  const d = data as Record<string, unknown>;
''')

p.replace_once('packages/types/src/domain.ts',
'''
export const roles = ['master', 'franchise', 'vendor', 'customer', 'driver', 'affiliate'] as const;
export const RoleSchema = z.enum(roles);
''',
'''
export const roles = ['master', 'franchise', 'vendor', 'customer', 'driver', 'affiliate', 'shop_staff'] as const;
export const RoleSchema = z.enum(roles);
''')

p.replace_once('packages/types/src/index.ts',
'''export * from './orderPeople';
export * from './nameCard';
''',
'''export * from './orderPeople';
export * from './store';
export * from './nameCard';
''')

p.replace_once('packages/types/src/orderView.ts',
'''import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';

''',
'''import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';
import { fulfilments, type Fulfilment } from './shopfront';

''')

p.replace_once('packages/types/src/orderView.ts',
'''  assigned_driver: z.string().uuid().nullable().optional(),
  franchises: z.object({ timezone: z.string() }).nullable().optional(), // from select('*, franchises(timezone)')
''',
'''  assigned_driver: z.string().uuid().nullable().optional(),
  // Kitchen / BackStore (migration 0113) and how the order reaches the customer. Optional so rows from an older database still read.
  ready_at: z.string().nullable().optional(),
  fulfilment: z.enum(fulfilments).optional(),
  franchises: z.object({ timezone: z.string() }).nullable().optional(), // from select('*, franchises(timezone)')
''')

p.replace_once('packages/types/src/orderView.ts',
'''  assignedDriverId: string | null;
};
''',
'''  assignedDriverId: string | null;
  /** Accepted and marked Ready in Kitchen / BackStore. */
  ready: boolean;
  fulfilment: Fulfilment | null;
};
''')

p.replace_once('packages/types/src/orderView.ts',
'''  assignedDriverId: row.assigned_driver ?? null,
});
''',
'''  assignedDriverId: row.assigned_driver ?? null,
  ready: row.status === 'accepted' && (row.ready_at ?? null) !== null, fulfilment: row.fulfilment ?? null,
});
''')

p.replace_once('packages/types/src/orderView.ts',
'''});
export const paymentLabel = labelMap({ cash: 'pay.cash', bank_transfer: 'pay.bank_transfer', promptpay: 'pay.promptpay' });
''',
'''});
/** The status people read: an accepted order that Kitchen / BackStore marked Ready says Ready. */
export const orderStatusText = (order: Pick<OrderView, 'status' | 'ready'>): string => (order.ready ? translate('order.status.ready') : statusLabel[order.status]);
export const paymentLabel = labelMap({ cash: 'pay.cash', bank_transfer: 'pay.bank_transfer', promptpay: 'pay.promptpay' });
''')

p.replace_once('packages/types/src/orderView.ts',
'''    [/this is a Pro feature/i, 'err.proFeature'],
    [/not your customer yet/i, 'err.notCustomer'],
''',
'''    [/this is a Pro feature/i, 'err.proFeature'],
    [/this account cannot join a shop|already has a shop, so it cannot join another|already work for a shop/i, 'err.cannotJoinShop'],
    [/shop staff list .*is full/i, 'err.staffFull'],
    [/invitation is not valid any more|invitation not found/i, 'err.inviteGone'],
    [/not your customer yet/i, 'err.notCustomer'],
''')

p.replace_once('packages/types/src/trust.ts',
'''export const jobStarted = (order: OrderView): boolean => order.status === 'started' || order.status === 'done';

''',
'''export const jobStarted = (order: OrderView): boolean => order.status === 'started' || order.status === 'done';

/** A pickup that is Ready: the customer shows the code at the counter, but cannot confirm the job yet. */
export const showsCodeAtCounter = (order: OrderView): boolean => order.ready && order.fulfilment === 'pickup';

''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''import { spacing, nativeText } from '@lelelolo/tokens';
import { formatMoney, formatOrderTime, paymentLabel, statusLabel, type ExtraView, type OrderItemView, type OrderView, type RequestView } from '@lelelolo/types';
import { Button } from './Button';
''',
'''import { spacing, nativeText } from '@lelelolo/tokens';
import { formatMoney, formatOrderTime, orderStatusText, paymentLabel, type ExtraView, type OrderItemView, type OrderView, type RequestView } from '@lelelolo/types';
import { Button } from './Button';
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''export const OrderListItem = ({ order, title, onPress }: { order: OrderView; title: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${statusLabel[order.status]}`} onPress={onPress}>
    <Card>
      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusLabel[order.status]} · {formatMoney(order.totalMinor, order.currency)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
''',
'''export const OrderListItem = ({ order, title, onPress }: { order: OrderView; title: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${orderStatusText(order)}`} onPress={onPress}>
    <Card>
      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{orderStatusText(order)} · {formatMoney(order.totalMinor, order.currency)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''    <Card>
      <H2>{statusLabel[order.status]}</H2>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')}</Muted>
''',
'''    <Card>
      <H2>{orderStatusText(order)}</H2>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')}</Muted>
''')

p.replace_once('packages/ui/src/TrustViews.tsx',
'''import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { isCompletionCode, jobStarted, paymentStep, type OrderView, type Reliability } from '@lelelolo/types';
import { Button } from './Button';
''',
'''import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { isCompletionCode, jobStarted, showsCodeAtCounter, paymentStep, type OrderView, type Reliability } from '@lelelolo/types';
import { Button } from './Button';
''')

p.replace_once('packages/ui/src/TrustViews.tsx',
'''  const [typed, setTyped] = useState('');
  if (!jobStarted(order) || order.status === 'cancelled') return null;
  // A finished order that was never confirmed has nothing left to confirm.
''',
'''  const [typed, setTyped] = useState('');
  const atCounter = role === 'customer' && showsCodeAtCounter(order);
  if ((!jobStarted(order) && !atCounter) || order.status === 'cancelled') return null;
  // A finished order that was never confirmed has nothing left to confirm.
''')

p.replace_once('packages/ui/src/TrustViews.tsx',
'''          {code ? <Text accessibilityLabel={t('trust.code.title')} style={{ ...nativeText.h1, letterSpacing: spacing.sm }}>{code}</Text> : null}
          <Note text={t('trust.code.help')} />
          <Button label={t('trust.done.customer')} onPress={() => { void run(() => onConfirm()); }} disabled={busy} />
        </>
''',
'''          {code ? <Text accessibilityLabel={t('trust.code.title')} style={{ ...nativeText.h1, letterSpacing: spacing.sm }}>{code}</Text> : null}
          <Note text={t(atCounter ? 'trust.code.helpCounter' : 'trust.code.help')} />
          {atCounter ? null : <Button label={t('trust.done.customer')} onPress={() => { void run(() => onConfirm()); }} disabled={busy} />}
        </>
''')

p.replace_once('readme.txt',
'''Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer + vendor apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

''',
'''Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer, vendor and Kitchen / BackStore apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

''')

p.replace_once('readme.txt',
'''  apps/vendor        Vendor app, with Driver mode for the drivers of a Team (Expo Router)
  apps/web           Website (Next.js): sign-in, franchise dashboard, Master admin (needs apps/web/.env.local)
''',
'''  apps/vendor        Vendor app, with Driver mode for the drivers of a Team (Expo Router)
  apps/store         Kitchen / BackStore app for tablets: order lists, ring, Assign, pickup (Expo Router; bash scripts/dev-store-build.sh, port 8083)
  apps/web           Website (Next.js): sign-in, franchise dashboard, Master admin (needs apps/web/.env.local)
''')

p.replace_once('readme.txt',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0112. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''',
'''  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations, 0001 to 0113. 0002 needs PostGIS (not covered by automated tests)
  supabase/functions   Edge Functions (billing-checkout, billing-refund, billing-set-price, route-eta, send-push, stripe-webhook, translate-app-wording, translate-messages, translate-text) and _shared helpers
''')

p.replace_once('readme.txt',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0112 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''',
'''TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations in number order, 0001 to 0113 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.
     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.
''')

p.replace_once('readme.txt',
'''  7. Currencies: on the website open Country settings, switch on the Currencies offered in each country and type each Exchange rate (only the US dollar has one at the start). In My franchise, Vendor rules, choose the default currency, the Delivery fee and what vendors may change.

''',
'''  7. Currencies: on the website open Country settings, switch on the Currencies offered in each country and type each Exchange rate (only the US dollar has one at the start). In My franchise, Vendor rules, choose the default currency, the Delivery fee and what vendors may change.
  8. Kitchen / BackStore: on the website open Categories and switch Restaurant on for food categories. In the vendor app open Team and press Invite shop staff with a phone number. Copy apps/vendor/.env to apps/store/.env, run npm install, build with bash scripts/dev-store-build.sh, sign in with that number and tap Join shop.

''')

p.replace_once('readme.txt',
'''CHANGELOG
  == 0.0.14 (released 2026-12-30) ==
''',
'''CHANGELOG
  == Unreleased (goes into the next major push) ==
  2026-12-30  New app Kitchen / BackStore with Manual (apps/store, migration 0113, patch 310, not yet applied to TEST): lists New, Preparing, Ready and On my way; rings until a new order is answered; Accept, Decline, Ready, Assign a Team driver; a pickup is handed over with a proof photo and the customer's code. Run npm install after this change.
  2026-12-30  Shop staff (migration 0113): the vendor invites a phone number on the Team screen (Invite shop staff, Pro); the person signs in to Kitchen / BackStore and taps Join shop. They see no prices or customer data, only the cash to collect on a pickup.
  2026-12-30  Website, Categories: new slide toggle Restaurant (on shows Kitchen, off shows BackStore).
  2026-12-30  The customer sees Ready on an order, gets a message when a pickup is ready, and sees the completion code to show at the counter; the driver gets a message when an order is ready.
  2026-12-30  An invitation that is no longer valid now says so in the apps (it showed a general error before).

  == 0.0.14 (released 2026-12-30) ==
''')

p.replace_once('scripts/names_rules.py',
'''SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "docs/STATUS.md",
]
''',
'''SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src", "apps/store/app", "apps/store/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "apps/store/app.json", "docs/STATUS.md",
]
''')

p.apply()

# The ring sound is a binary file, so it is written as bytes after every text edit has passed.
ring = ROOT / 'apps/store/assets/ring.wav'
sound = base64.b64decode("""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
Cv8L/4r/NgCbAJIAWwBDAEIAFQCm/0H/U//r/5kA2QCPABIAxv+v/5X/Xv9F/5X/QADeAAkBvQBO
AP3/uv9e//3+8/58/1wABAETAaoAOAD9/9P/fv8T//T+Y/8wANgAAQHCAHAAMwDs/37/GP8S/43/
NQCWAIYASAAsADMAFwC3/1P/Wv/n/5MA3gCeACIAy/+p/4j/Uv88/43/OQDaAAkBwwBYAAoAy/9t
/wL/5/5i/0IA+AAZAbkAQwAAANb/h/8h//z+Xv8dAMAA7gC6AHMAPgD8/4//Jf8a/47/NQCVAIEA
OQAVACAAEwDC/2T/ZP/l/44A3wCqADIA1f+o/3//Rv8v/4H/LwDVAAoByABgABYA3P9//wz/4f5L
/yUA5gAaAcYAUQAHANn/jv8t/wb/Xf8PAKsA2wCuAHAARAAKAKH/NP8g/4//NQCYAIIALwABAAkA
BwDI/3P/b//l/4kA3wC0AEIA4v+s/3v/O/8h/3H/IgDPAAsBzgBnAB8A6v+S/xz/4P43/wcA0AAV
AdEAYAARAN7/lf82/w7/Xf8FAJoAyQCgAGkARwAWALP/Q/8n/4//NQCdAIcALADy//P/+P/G/33/
ef/o/4YA3wC8AFAA8f+1/3z/NP8S/17/EgDGAAwB0wBtACUA9v+l/y//5v4o/+z/tQAKAdcAbQAd
AOb/nP8+/xT/Xv8AAI4AugCSAF4ARAAfAMX/VP8v/47/MwChAJAAMADn/9//5f+//4L/gf/r/4QA
3wDCAF0A///C/4L/Mv8G/0r//v+6AAsB2QBzACoA//+3/0P/8f4g/9P/mQD6ANcAeQAqAPH/pP9F
/xn/X//8/4YAsACEAFEAPQAkANT/Zf85/47/MACkAJoAOADj/87/0P+y/4D/hf/u/4UA3wDHAGcA
CwDP/43/Nf/9/jb/5/+qAAgB3wB6AC4ABQDF/1j/AP8e/7//fgDmANIAgAA2AP3/rv9N/x3/Xv/4
/4IAqQB5AEIAMgAjAOD/d/9E/47/LACmAKQARADm/8P/vv+i/3j/hP/v/4YA4gDNAG8AFwDd/5v/
Pf/4/iT/zf+WAAIB5ACBADMACQDR/2v/Ef8i/7D/ZgDRAMgAggBAAAoAu/9X/yH/XP/0/38ApgBy
ADUAJAAeAOj/hv9Q/5D/KACmAK4AUQDt/73/r/+S/2z/fv/t/4YA5QDTAHcAIADp/6r/Sf/5/hT/
tP9/APgA5wCIADgADQDZ/3v/I/8p/6j/UgC7ALoAfwBHABYAyv9j/yX/Wf/u/3wApgBvACsAFQAV
AOv/k/9c/5P/JACkALUAXwD4/77/pf+C/13/cv/l/4QA6gDaAH8AKADz/7n/Wf///gr/m/9mAOkA
5wCPAD4AEQDg/4j/M/8z/6X/QwCoAKoAdwBJACEA2v9x/yz/Vv/o/3kApwBwACQABwAJAOr/nf9o
/5j/IQChALoAbAAFAMT/of92/03/Yf/Z/38A7QDjAIgALwD8/8f/av8K/wT/hv9LANcA4wCVAEQA
FQDm/5P/Qf8+/6b/OgCZAJoAawBFACgA6f+B/zT/VP/g/3QAqgBzACEA/P/8/+T/ov9x/53/IACf
AL4AdwASAM7/ov9v/z7/Tv/H/3UA7gDsAJIANgACANP/e/8Y/wT/df8yAMMA2wCYAEoAGgDr/5z/
Tf9I/6n/NQCOAIwAXgA9ACoA9v+S/0D/VP/Y/24AqwB5ACIA9P/v/9z/o/94/6L/HwCdAMAAgAAf
ANr/qf9t/zP/O/+x/2YA6wD1AJ4APwAIAN3/i/8o/wn/aP8aAK0A0ACYAE8AIADx/6T/V/9Q/63/
NACIAIIAUAAxACcAAACj/03/Vv/R/2cArACAACYA7//j/9H/n/96/6X/IACdAMMAiAArAOb/s/9x
/yz/KP+Y/1EA5AD7AKoASQAPAOX/mv84/xH/Yf8GAJcAwgCUAFIAJQD4/6v/Xv9W/7H/NgCHAHwA
RAAjACAABACz/1z/W//L/18AqgCGACwA7v/a/8f/mf95/6X/IACdAMYAjwA1APL/v/96/yv/Gf9/
/zgA1wD+ALYAVAAWAO3/pv9I/xz/Xv/4/4IAsgCNAFIAKgD//7P/Zf9a/7P/OACJAHsAPAAVABQA
BAC//2v/Y//H/1cAqACLADQA8P/V/73/kf90/6L/HgCdAMoAlQA+AP3/zP+G/zD/D/9m/xwAxQD8
AMAAYAAeAPT/sf9X/yf/YP/t/3EAogCDAE8ALAAEALz/bP9c/7P/OQCNAH4AOAAJAAcAAADG/3n/
bP/H/1AApACPADwA9f/T/7b/iP9s/5z/GgCdAM4AnABFAAQA2P+U/zn/C/9R/wAArgD1AMcAawAo
APz/u/9l/zP/ZP/m/2MAkwB3AEkALAALAMX/c/9e/7H/OQCSAIUAOQAAAPr/9//J/4T/df/I/0sA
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
""")
if ring.exists() and ring.read_bytes() != sound:
    sys.exit("ABORT: " + str(ring) + " already exists with different content")
ring.parent.mkdir(parents=True, exist_ok=True)
ring.write_bytes(sound)
print("OK  ", ring.relative_to(ROOT))
