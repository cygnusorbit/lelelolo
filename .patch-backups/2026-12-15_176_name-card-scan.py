"""Phase 33: the vendor's Name card (a QR code a customer scans) and the customer's Scan (adds the vendor to Favourites). Plan: MASTER_PLAN line 150 (Vendor shop:
"a public web version of the shop ... with a QR code to share ...; follow the shop (favourites)") and line 171 (Favourites). Names **Name card** and **Scan** approved by the user ("go", 2026-12-15).
Phase 34 (remember the vendor through an app install) is not part of this: it needs a real domain and a development build."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _i18nlib import I18nPatch

p = I18nPatch("176_name-card-scan")

# ---- shared link rules (types)
p.create("packages/types/src/nameCard.ts", r"""const SHOP_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const withoutTrailingSlash = (text: string): string => text.replace(/\/+$/, '');

/** True when the text is a shop id (the vendor's id). */
export const isShopId = (text: string | undefined): text is string => text !== undefined && SHOP_ID.test(text);

/** The web page of a shop (the phone camera opens it). The Name card QR holds this when the website address is known. */
export const nameCardLink = (webBase: string, vendorId: string): string => `${withoutTrailingSlash(webBase)}/shop/${vendorId}`;
/** Opens the customer app on the shop when it is installed (the customer app's own address scheme). */
export const customerAppShopUrl = (vendorId: string): string => `lelelolo://shop/${vendorId}`;

/** The shop id inside a scanned Name card, or null when the text is anything else. Only this app's own address and this website's shop pages count. */
export const parseNameCard = (scanned: string, webBase?: string): string | null => {
  const text = scanned.trim();
  const prefixes = ['lelelolo://shop/', ...(webBase ? [`${withoutTrailingSlash(webBase)}/shop/`] : [])];
  const prefix = prefixes.find((p) => text.toLowerCase().startsWith(p.toLowerCase()));
  if (prefix === undefined) return null;
  const id = text.slice(prefix.length).split(/[/?#]/)[0] ?? '';
  return SHOP_ID.test(id) ? id.toLowerCase() : null;
};
""")
p.create("packages/types/src/nameCard.test.ts", r"""import { describe, expect, it } from 'vitest';
import { customerAppShopUrl, isShopId, nameCardLink, parseNameCard } from './nameCard';

const ID = '3f2b8c1e-5a4d-4e6f-9a0b-1c2d3e4f5a6b';
const WEB = 'https://lelelolo.example';

describe('Name card links', () => {
  it('builds the web link and the app link', () => {
    expect(nameCardLink(`${WEB}/`, ID)).toBe(`${WEB}/shop/${ID}`);
    expect(customerAppShopUrl(ID)).toBe(`lelelolo://shop/${ID}`);
  });
  it('reads back what it built, with or without the website address', () => {
    expect(parseNameCard(nameCardLink(WEB, ID), WEB)).toBe(ID);
    expect(parseNameCard(customerAppShopUrl(ID))).toBe(ID);
    expect(parseNameCard(`  ${customerAppShopUrl(ID.toUpperCase())}?x=1  `)).toBe(ID);
  });
  it('refuses anything else: another website, another app, a Team invitation, a wrong id, plain text', () => {
    expect(parseNameCard(`https://evil.example/shop/${ID}`, WEB)).toBeNull();
    expect(parseNameCard(nameCardLink(WEB, ID))).toBeNull(); // the web address is not known to the app
    expect(parseNameCard('lelelolo-partner://team/0123456789abcdef', WEB)).toBeNull();
    expect(parseNameCard('lelelolo://shop/not-an-id')).toBeNull();
    expect(parseNameCard('hello')).toBeNull();
  });
  it('knows a shop id', () => {
    expect(isShopId(ID)).toBe(true);
    expect(isShopId('x')).toBe(false);
    expect(isShopId(undefined)).toBe(false);
  });
});
""")
p.replace_once("packages/types/src/index.ts", "export * from './orderPeople';\n", "export * from './orderPeople';\nexport * from './nameCard';\n", done_if="./nameCard")

# ---- vendor app: Name card screen
p.create("apps/vendor/app/name-card.tsx", r"""import { useEffect, useState } from 'react';
import { Share, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { customerAppShopUrl, nameCardLink } from '@lelelolo/types';
import { Button, Card, EmptyState, H2, QrCode, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;
type Info = { shopName: string; approved: boolean };

/** The vendor's Name card: a QR code a customer scans (Scan in the customer app, or the phone camera) to add the shop to their Favourites. */
export default function NameCard() {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [info, setInfo] = useState<Info | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!apis || userId === null) return undefined;
    let alive = true;
    void apis.shop.loadShop(userId).then((r) => {
      if (!alive) return;
      if (r.ok) { setInfo(r.data === null ? null : { shopName: r.data.shopName, approved: r.data.approval === 'approved' }); setError(null); } else setError(r.message);
    });
    return () => { alive = false; };
  }, [apis, userId]);
  if (error) return <Screen><Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text></Screen>;
  if (info === undefined || userId === null) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (info === null) return <Screen><EmptyState title={t('nameCard.title')} help={t('nameCard.noShop')} /></Screen>;
  const link = WEB_URL ? nameCardLink(WEB_URL, userId) : customerAppShopUrl(userId);
  const shop = info.shopName.trim() === '' ? t('team.thisShop') : info.shopName;
  return (
    <Screen scroll>
      <Card>
        <H2>{shop}</H2>
        <QrCode value={link} label={t('nameCard.qr')} />
        <Text style={{ ...nativeText.bodyMuted }}>{t('nameCard.help')}</Text>
        {info.approved ? null : <Text style={{ ...nativeText.bodyMuted }}>{t('nameCard.notApproved')}</Text>}
      </Card>
      <Button label={t('nameCard.share')} variant="secondary" onPress={() => { void Share.share({ message: t('nameCard.shareMessage', { shop, link }) }); }} />
    </Screen>
  );
}
""")
p.replace_once("apps/vendor/app/_layout.tsx",
               "          <Stack.Screen name=\"shopfront\" options={{ title: t('shop.front.title') }} />\n",
               "          <Stack.Screen name=\"shopfront\" options={{ title: t('shop.front.title') }} />\n          <Stack.Screen name=\"name-card\" options={{ title: t('nameCard.title') }} />\n", done_if="name=\"name-card\"")
p.replace_once("apps/vendor/app/(tabs)/account.tsx",
               "        <MenuRow icon=\"storefront-outline\" label={t('shop.front.title')} onPress={() => router.push('/shopfront')} />\n",
               "        <MenuRow icon=\"storefront-outline\" label={t('shop.front.title')} onPress={() => router.push('/shopfront')} />\n        <MenuRow icon=\"qr-code-outline\" label={t('nameCard.title')} onPress={() => router.push('/name-card')} />\n", done_if="'/name-card'")

# ---- customer app: follow a shop, the link route, Scan, and the pending Name card
p.create("apps/customer/src/state/nameCard.ts", r"""import AsyncStorage from '@react-native-async-storage/async-storage';
import { isShopId } from '@lelelolo/types';
import type { useApis } from './session';

const KEY = 'customer.pendingNameCard.v1';
type Apis = NonNullable<ReturnType<typeof useApis>>;

/** Remembers a shop opened from a Name card link until the person has signed in. */
export const savePendingNameCard = async (vendorId: string): Promise<boolean> => {
  if (!isShopId(vendorId)) return false;
  await AsyncStorage.setItem(KEY, vendorId);
  return true;
};
export const loadPendingNameCard = async (): Promise<string | null> => {
  const raw = await AsyncStorage.getItem(KEY);
  return isShopId(raw ?? undefined) ? raw : null;
};
export const clearPendingNameCard = async (): Promise<void> => AsyncStorage.removeItem(KEY);

export type FollowResult = { ok: true } | { ok: false; outsideArea: boolean; message: string };
/** Adds the shop to the person's Favourites. The database refuses a shop from another franchise area; that case is reported separately so the screen can say it plainly. */
export const followShop = async (apis: Apis, vendorId: string): Promise<FollowResult> => {
  const r = await apis.shopFront.setFavourite(vendorId, true);
  return r.ok ? { ok: true } : { ok: false, outsideArea: /not in your area/i.test(r.message), message: r.message };
};
""")
p.create("apps/customer/src/components/NameCardGate.tsx", r"""import { useRouter } from 'expo-router';
import { useEffect } from 'react';
import { Alert } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { clearPendingNameCard, followShop, loadPendingNameCard } from '../state/nameCard';
import { useApis, useAuth } from '../state/session';

/** A Name card opened before sign-in is added to Favourites as soon as the person has signed in, and its shop opens. Renders nothing. */
export const NameCardGate = () => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  useEffect(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void (async () => {
      const id = await loadPendingNameCard();
      if (id === null || !alive) return;
      await clearPendingNameCard();
      const r = await followShop(apis, id);
      if (!alive) return;
      if (r.ok) router.push({ pathname: '/order/[vendorId]', params: { vendorId: id } });
      else Alert.alert(t('scan.title'), r.outsideArea ? t('scan.notInArea') : r.message);
    })();
    return () => { alive = false; };
  }, [apis, status, router, t]);
  return null;
};
""")
p.create("apps/customer/app/shop/[id].tsx", r"""import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { isShopId } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { followShop, savePendingNameCard } from '../../src/state/nameCard';
import { useApis, useAuth } from '../../src/state/session';

/** Opened from a Name card link (lelelolo://shop/<id>) by the phone camera. Signed in: the shop is added to Favourites and opens. Not signed in: it is remembered and added after sign-in. */
export default function ShopLink() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { id } = useLocalSearchParams<{ id?: string }>();
  const [message, setMessage] = useState<string | null>(null);
  const valid = isShopId(id);
  useEffect(() => {
    if (!valid || !apis || status === 'loading') return;
    if (status !== 'signed_in') { void savePendingNameCard(id); return; }
    let alive = true;
    void followShop(apis, id).then((r) => {
      if (!alive) return;
      if (r.ok) router.replace({ pathname: '/order/[vendorId]', params: { vendorId: id } });
      else setMessage(r.outsideArea ? t('scan.notInArea') : r.message);
    });
    return () => { alive = false; };
  }, [valid, id, apis, status, router, t]);
  if (!valid) return <Screen><EmptyState title={t('scan.badTitle')} help={t('scan.badHelp')} actionLabel={t('scan.home')} onAction={() => router.replace('/')} /></Screen>;
  if (message !== null) return <Screen><EmptyState title={t('scan.title')} help={message} actionLabel={t('scan.home')} onAction={() => router.replace('/')} /></Screen>;
  if (status === 'signed_in' || status === 'loading') return <Screen><EmptyState title={t('scan.working')} help="" /></Screen>;
  return <Screen><EmptyState title={t('scan.linkTitle')} help={t('scan.linkSignIn')} actionLabel={t('common.signIn')} onAction={() => router.replace('/sign-in')} /></Screen>;
}
""")
p.create("apps/customer/app/scan.tsx", r"""import { CameraView, useCameraPermissions } from 'expo-camera';
import { useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, radius, spacing } from '@lelelolo/tokens';
import { parseNameCard } from '@lelelolo/types';
import { Button, EmptyState, Screen } from '@lelelolo/ui';
import { followShop } from '../src/state/nameCard';
import { useApis, useAuth } from '../src/state/session';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;

/** Scan: the camera reads a vendor's Name card, adds that shop to Favourites and opens it. */
export default function Scan() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const [permission, requestPermission] = useCameraPermissions();
  const [message, setMessage] = useState<string | null>(null);
  const busy = useRef(false); // the camera reports the same code many times a second; only the first is handled
  if (status !== 'signed_in') return <Screen><EmptyState title={t('scan.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /></Screen>;
  if (permission === null) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (!permission.granted) return <Screen><EmptyState title={t('scan.title')} help={t('scan.permission')} actionLabel={t('scan.allow')} onAction={() => { void requestPermission(); }} /></Screen>;
  const handle = async (scanned: string) => {
    if (busy.current || !apis) return;
    busy.current = true;
    const id = parseNameCard(scanned, WEB_URL);
    if (id === null) { setMessage(t('scan.notCard')); return; }
    const r = await followShop(apis, id);
    if (r.ok) { router.replace({ pathname: '/order/[vendorId]', params: { vendorId: id } }); return; }
    setMessage(r.outsideArea ? t('scan.notInArea') : r.message);
  };
  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>{t('scan.help')}</Text>
      <View style={{ aspectRatio: 1, borderRadius: radius.md, overflow: 'hidden' }}>
        <CameraView style={{ flex: 1 }} facing="back" barcodeScannerSettings={{ barcodeTypes: ['qr'] }} onBarcodeScanned={message === null ? ({ data }) => { void handle(data); } : undefined} />
      </View>
      {message !== null ? (
        <View style={{ gap: spacing.sm }}>
          <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{message}</Text>
          <Button label={t('scan.again')} variant="secondary" onPress={() => { busy.current = false; setMessage(null); }} />
        </View>
      ) : null}
    </Screen>
  );
}
""")
L = "apps/customer/app/_layout.tsx"
p.replace_once(L, "        <Stack.Screen name=\"favourites\" options={{ title: t('fav.title') }} />\n",
               "        <Stack.Screen name=\"favourites\" options={{ title: t('fav.title') }} />\n        <Stack.Screen name=\"scan\" options={{ title: t('scan.title') }} />\n        <Stack.Screen name=\"shop/[id]\" options={{ title: t('c.title.order') }} />\n", done_if="name=\"scan\"")
p.replace_once(L, "import { OnboardingGate } from '../src/components/OnboardingGate';\n",
               "import { OnboardingGate } from '../src/components/OnboardingGate';\nimport { NameCardGate } from '../src/components/NameCardGate';\n", done_if="NameCardGate }")
p.replace_once(L, "            <OnboardingGate />\n", "            <OnboardingGate />\n            <NameCardGate />\n", done_if="<NameCardGate />")
p.replace_once("apps/customer/app/(tabs)/account.tsx",
               "        <MenuRow icon=\"heart-outline\" label={t('fav.title')} onPress={() => router.push('/favourites')} />\n",
               "        <MenuRow icon=\"heart-outline\" label={t('fav.title')} onPress={() => router.push('/favourites')} />\n        <MenuRow icon=\"scan-outline\" label={t('scan.title')} detail={t('scan.detail')} onPress={() => router.push('/scan')} />\n", done_if="'/scan'")
p.replace_once("apps/customer/package.json", "    \"expo-constants\": \"~17.0.8\",\n", "    \"expo-camera\": \"~16.0.0\",\n    \"expo-constants\": \"~17.0.8\",\n", done_if="expo-camera")
CAM = "Lelelolo needs the camera so you can scan a vendor's Name card and send a picture in chat."
p.replace_once("apps/customer/app.json", "\"cameraPermission\": \"Lelelolo needs the camera so you can send a picture in chat.\"", f"\"cameraPermission\": \"{CAM}\"", done_if="Name card and send")
p.replace_once("apps/customer/app.json", "      [\n        \"expo-image-picker\",", f"      [\n        \"expo-camera\",\n        {{\n          \"cameraPermission\": \"{CAM}\"\n        }}\n      ],\n      [\n        \"expo-image-picker\",", done_if="\"expo-camera\"")

# ---- words (English, Thai)
p.add('nameCard.title', 'Name card', 'นามบัตร')
p.add('nameCard.qr', 'QR code of your Name card', 'คิวอาร์โค้ดของนามบัตรของคุณ')
p.add('nameCard.help', 'Show this code. A customer scans it with Scan in the Lelelolo app, or with the phone camera, to add your shop to their Favourites.', 'แสดงรหัสนี้ ลูกค้าสแกนด้วยปุ่มสแกนในแอป Lelelolo หรือกล้องมือถือ เพื่อเพิ่มร้านของคุณในรายการโปรด')
p.add('nameCard.notApproved', 'Customers can find your shop once it is approved. The code works from then on.', 'ลูกค้าจะเห็นร้านของคุณเมื่อได้รับการอนุมัติ รหัสนี้จะใช้ได้ตั้งแต่นั้นเป็นต้นไป')
p.add('nameCard.noShop', 'Set up your shop first (Account → Shop profile). Then your Name card appears here.', 'ตั้งค่าร้านของคุณก่อน (บัญชี → โปรไฟล์ร้าน) แล้วนามบัตรจะปรากฏที่นี่')
p.add('nameCard.share', 'Share link', 'แชร์ลิงก์')
p.add('nameCard.shareMessage', 'Add {{shop}} to your Favourites on Lelelolo: {{link}}', 'เพิ่ม {{shop}} ในรายการโปรดของคุณบน Lelelolo: {{link}}')
p.add('scan.title', 'Scan', 'สแกน')
p.add('scan.detail', "Add a vendor from their Name card", 'เพิ่มผู้ให้บริการจากนามบัตร')
p.add('scan.help', "Point the camera at a vendor's Name card. The shop is added to your Favourites.", 'ส่องกล้องไปที่นามบัตรของผู้ให้บริการ ร้านจะถูกเพิ่มในรายการโปรดของคุณ')
p.add('scan.permission', "Allow the camera so you can scan a vendor's Name card.", 'อนุญาตให้ใช้กล้องเพื่อสแกนนามบัตรของผู้ให้บริการ')
p.add('scan.allow', 'Allow camera', 'อนุญาตกล้อง')
p.add('scan.notCard', "This is not a vendor's Name card.", 'นี่ไม่ใช่นามบัตรของผู้ให้บริการ')
p.add('scan.notInArea', 'This shop is not in your area, so it cannot be added.', 'ร้านนี้ไม่อยู่ในพื้นที่ของคุณ จึงเพิ่มไม่ได้')
p.add('scan.again', 'Scan again', 'สแกนอีกครั้ง')
p.add('scan.working', 'Adding to your Favourites…', 'กำลังเพิ่มในรายการโปรด…')
p.add('scan.linkTitle', 'Add this shop to your Favourites', 'เพิ่มร้านนี้ในรายการโปรด')
p.add('scan.linkSignIn', 'Sign in and we will add this shop to your Favourites.', 'เข้าสู่ระบบแล้วเราจะเพิ่มร้านนี้ในรายการโปรดให้')
p.add('scan.badTitle', "This is not a vendor's Name card", 'นี่ไม่ใช่นามบัตรของผู้ให้บริการ')
p.add('scan.badHelp', 'The link is wrong or incomplete. Ask the vendor to show their Name card again.', 'ลิงก์ไม่ถูกต้องหรือไม่ครบ ขอให้ผู้ให้บริการแสดงนามบัตรอีกครั้ง')
p.add('scan.home', 'Go to Home', 'ไปที่หน้าหลัก')
p.finish()

# ---- docs
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | PROPOSED 2026-12-15 (35B), waiting for the user's yes |",
               "| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | Approved 2026-12-15 (\"go\") |\n| **Name card**, **Scan** | Vendor app: the QR code a customer scans (Account tab entry and screen). Customer app: the camera screen that reads it (Account tab entry) and adds the vendor to Favourites | Vendor shop (line 150): \"a QR code to share ... follow the shop (favourites)\"; approved 2026-12-15 (\"go\") |", done_if="**Name card**, **Scan**")
p.replace_once("docs/STATUS.md", "- Phase 37 (2026-12-15):",
               "- Phase 33 (2026-12-15): the vendor **Name card** (vendor app Account, QR code of the shop link, Share link) and the customer **Scan** (customer app Account, camera screen; adds the shop to Favourites and opens it). A Name card link opened by the phone camera (`lelelolo://shop/<id>`, or the website address when `EXPO_PUBLIC_WEB_URL` is set) is added after sign-in. New dependency `expo-camera`: run `npm install`, and rebuild the customer app (a development build, not Expo Go) for the camera. Not done: Phase 34 (remember a Name card through an app install: needs a real domain and a development build). The shop's website page does not yet have an Open in app button.\n- Phase 37 (2026-12-15):", done_if="Phase 33 (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 33: vendor Name card (a QR code of the shop, with Share link) and customer Scan (reads it, adds the shop to Favourites, opens the shop). A link opened before sign-in is added after sign-in. New dependency expo-camera.\n", done_if="Phase 33: vendor Name card")
p.apply()
