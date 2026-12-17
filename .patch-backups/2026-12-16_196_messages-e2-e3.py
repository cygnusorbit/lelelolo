"""Grab parity E2 + E3: Messages tab like Grab (IMG_5773, 5774, 5775).
Followed: MASTER_PLAN Interface rule (Layout follows Grab) and the planned "Notification centre". Names approved 2026-12-16: Latest updates, Offers, New chat.
No migration: Latest updates = the person's existing notifications; Offers = the Home promos the Master and Franchise already send (website: Promos)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("196_messages-e2-e3")
H = "packages/ui/src/HomeViews.tsx"

# ThreadRow: a pinned system thread in the Messages list
p.replace_once(H, "/** A small round count (unread messages, notifications).",
"""/** A pinned system thread at the top of Messages (Grab: Latest updates, Super deals): round picture, bold title, one grey line, time and an unread count. */
export const ThreadRow = ({ icon, title, line, time, unread, onPress }: { icon: IconName; title: string; line: string; time?: string; unread: number; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={unread > 0 ? `${title}, ${unread}, ${line}` : `${title}, ${line}`}
    onPress={onPress}
    style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.lg, backgroundColor: pressed ? colors.surface : colors.background })}
  >
    <View style={{ width: sizes.rowIcon + spacing.sm, height: sizes.rowIcon + spacing.sm, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} color={colors.primaryInk} />
    </View>
    <View style={{ flex: 1, gap: spacing.xs }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <Text numberOfLines={1} style={{ flex: 1, ...nativeText.h3 }}>{title}</Text>
        {time ? <Text style={{ ...nativeText.caption }}>{time}</Text> : null}
      </View>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <Text numberOfLines={1} style={{ ...nativeText.body, color: unread > 0 ? colors.text : colors.textMuted, flex: 1 }}>{line}</Text>
        {unread > 0 ? <CountBadge n={unread} /> : null}
      </View>
    </View>
  </Pressable>
);

/** A small round count (unread messages, notifications).""", done_if="export const ThreadRow")

# shared promo action
p.create("apps/customer/src/state/usePromoOpen.ts", r"""import { useRouter } from 'expo-router';
import { useCallback } from 'react';
import type { PromoView } from '@lelelolo/types';

/** What happens when a promo is opened (Home carousel and the Offers page share this). Some actions need a signed-in person. */
export const usePromoOpen = (signedIn: boolean) => {
  const router = useRouter();
  return useCallback((p: PromoView) => {
    switch (p.action) {
      case 'look_around': router.push('/look-around'); return;
      case 'request_now': router.push(signedIn ? '/request/new' : '/sign-in'); return;
      case 'rewards': case 'invite': router.push('/rewards'); return;
      case 'affiliate': router.push(signedIn ? '/affiliate' : '/sign-in'); return;
      case 'category': router.push(p.categoryId ? { pathname: '/look-around', params: { category: p.categoryId } } : '/look-around'); return;
      default: {
        const unknown: never = p.action;
        return unknown;
      }
    }
  }, [router, signedIn]);
};
""")
C = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(C, """  const open = (p: PromoView) => {
    switch (p.action) {
      case 'look_around': router.push('/look-around'); return;
      case 'request_now': router.push(data.signedIn ? '/request/new' : '/sign-in'); return;
      case 'rewards': case 'invite': router.push('/rewards'); return;
      case 'affiliate': router.push(data.signedIn ? '/affiliate' : '/sign-in'); return;
      case 'category': router.push(p.categoryId ? { pathname: '/look-around', params: { category: p.categoryId } } : '/look-around'); return;
      default: {
        const unknown: never = p.action;
        return unknown;
      }
    }
  };
  return <PromoCarousel promos={promos} onOpen={open} />;""", """  const open = usePromoOpen(data.signedIn);
  return <PromoCarousel promos={promos} onOpen={open} />;""", done_if="const open = usePromoOpen(data.signedIn);")
p.replace_once(C, "const Promos = ({ data }: { data: HomeData }) => {\n  const router = useRouter();\n  const apis", "const Promos = ({ data }: { data: HomeData }) => {\n  const apis", done_if="const Promos = ({ data }: { data: HomeData }) => {\n  const apis")
p.replace_once(C, "import { AppIcon, Banner,", "import { usePromoOpen } from '../state/usePromoOpen';\nimport { AppIcon, Banner,", done_if="import { usePromoOpen }")

# Offers page
p.create("apps/customer/app/offers.tsx", r"""import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import type { PromoView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/session';
import { usePromoOpen } from '../src/state/usePromoOpen';

/** Offers (Grab IMG_5774, "Super deals"): the Master's and the Franchise's promos as cards with a button; the footer says only the platform can send here. */
export default function Offers() {
  const t = useT();
  const apis = useApis();
  const { status } = useAuth();
  const open = usePromoOpen(status === 'signed_in');
  const [promos, setPromos] = useState<PromoView[] | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos().then((r) => { if (alive) setPromos(r.ok ? r.data : []); });
    return () => { alive = false; };
  }, [apis]));
  return (
    <Screen scroll>
      {promos === null ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {promos && promos.length === 0 ? <EmptyState title={t('offers.empty')} /> : null}
      {promos?.map((p) => (
        <Card key={p.id}>
          <Text style={{ ...nativeText.h2 }}>{p.title}</Text>
          {p.body !== '' ? <Text style={{ ...nativeText.body }}>{p.body}</Text> : null}
          <Button label={t('promo.open')} onPress={() => open(p)} />
        </Card>
      ))}
      <View style={{ paddingVertical: spacing.lg }}>
        <Text style={{ ...nativeText.bodyMuted, textAlign: 'center', color: colors.textMuted }}>{t('offers.footer')}</Text>
      </View>
    </Screen>
  );
}
""")
p.replace_once("apps/customer/app/_layout.tsx", "        <Stack.Screen name=\"notifications\" options={{ title: t('plat.notifications') }} />\n",
 "        <Stack.Screen name=\"notifications\" options={{ title: t('msg.latestUpdates') }} />\n        <Stack.Screen name=\"offers\" options={{ title: t('msg.offers') }} />\n", done_if="name=\"offers\"")

# Messages tab
M = "apps/customer/app/(tabs)/messages.tsx"
p.rewrite(M, r"""import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { notificationTimeText } from '@lelelolo/types';
import { EmptyState, FloatingButton, InboxList, MenuGroup, Screen, ThreadRow } from '@lelelolo/ui';
import { useApis, useAuth, useInbox, useNotifications } from '../../src/state/session';

/** Messages tab (Grab IMG_5773): a big title, the pinned system threads (Latest updates, Offers), then every chat with a vendor, newest first, and a New chat button. */
export default function Messages() {
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { status } = useAuth();
  const { items, error, reload, configured } = useInbox();
  const notifications = useNotifications();
  const [offerCount, setOfferCount] = useState<number | null>(null);
  const [firstOffer, setFirstOffer] = useState<string | null>(null);
  useFocusEffect(useCallback(() => {
    void reload();
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos().then((r) => { if (alive && r.ok) { setOfferCount(r.data.length); setFirstOffer(r.data[0]?.title ?? null); } });
    return () => { alive = false; };
  }, [reload, apis]));
  const signedIn = configured && status === 'signed_in';
  const latest = notifications.items?.[0] ?? null;
  const unreadUpdates = notifications.items?.filter((n) => !n.read).length ?? 0;
  return (
    <View style={{ flex: 1 }}>
      <Screen safeTop scroll title={t('tab.messages')}>
        {!configured ? <EmptyState title={t('orders.notConnected')} /> : null}
        {configured ? (
          <MenuGroup indent={false}>
            {signedIn ? <ThreadRow icon="notifications-outline" title={t('msg.latestUpdates')} line={latest ? latest.title : t('plat.notif.empty')} time={latest ? notificationTimeText(latest.createdAtMs) : undefined} unread={unreadUpdates} onPress={() => router.push('/notifications')} /> : null}
            <ThreadRow icon="pricetag-outline" title={t('msg.offers')} line={firstOffer ?? t('offers.empty')} unread={0} onPress={() => router.push('/offers')} />
          </MenuGroup>
        ) : null}
        {configured && status === 'signed_out' ? <EmptyState title={t('msg.signIn')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
        {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        {signedIn ? (
          <InboxList items={items} emptyTitle={t('msg.empty')} emptyHelp={t('msg.emptyHelpCustomer')} onOpen={(id) => router.push({ pathname: '/chat/[id]', params: { id } })} />
        ) : null}
      </Screen>
      {configured ? <FloatingButton icon="chatbubble-ellipses-outline" label={t('msg.newChat')} onPress={() => router.push('/look-around')} /> : null}
    </View>
  );
}
""", "16ba143ccdace4f9200976567196d5264bf0735d", "msg.newChat")
p.replace_once("apps/customer/app/(tabs)/_layout.tsx", "<Tabs.Screen name=\"messages\" options={{ title: t('tab.messages'), tabBarIcon", "<Tabs.Screen name=\"messages\" options={{ title: t('tab.messages'), headerShown: false, tabBarIcon", done_if="name=\"messages\" options={{ title: t('tab.messages'), headerShown: false")
EN = "packages/i18n/src/messages/en.ts"
TH = "packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'msg.someone': 'Chat',\n", "  'msg.someone': 'Chat',\n  'msg.latestUpdates': 'Latest updates',\n  'msg.offers': 'Offers',\n  'msg.newChat': 'New chat',\n  'offers.empty': 'No offers right now',\n  'offers.footer': 'Only the platform can send offers here.',\n", done_if="'msg.latestUpdates'")
p.replace_once(TH, "  'msg.someone': ", "  'msg.latestUpdates': 'อัปเดตล่าสุด',\n  'msg.offers': 'ข้อเสนอ',\n  'msg.newChat': 'แชทใหม่',\n  'offers.empty': 'ตอนนี้ยังไม่มีข้อเสนอ',\n  'offers.footer': 'มีเพียงแพลตฟอร์มเท่านั้นที่ส่งข้อเสนอที่นี่ได้',\n  'msg.someone': ", done_if="'msg.latestUpdates'")
p.apply()
