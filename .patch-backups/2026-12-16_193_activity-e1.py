"""Grab parity E1: Activity tab like Grab (IMG_5770, 5773).
Followed: MASTER_PLAN Interface rule (Layout follows Grab; tabs Home, Activity, Messages, Rewards, Account). Names approved 2026-12-16 ("Go" after the proposal): History, Recent, Rebook.
Reused: Chip, tokens, categoryIcon, sortOrdersForInbox, apis.rewards.progress; OrderListItem stays for the vendor app."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("193_activity-e1")

p.create("packages/ui/src/ActivityViews.tsx", r"""import { Pressable, Text, View } from 'react-native';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, type IconName } from './AppIcon';

/** A soft pill button with an icon (Grab: "History" at the right of the Activity title). */
export const PillButton = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    onPress={onPress}
    style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea, paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: colors.surface, opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name={icon} color={colors.primaryInk} />
    <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{label}</Text>
  </Pressable>
);

/**
 * One order in Activity (Grab IMG_5770): service picture, bold two-line title, grey date and status, price at the right and, for a finished order, a Rebook link.
 * The row opens the order; the link is its own button under the text, so both stay at least 44 points tall.
 */
export const ActivityRow = ({ icon, title, amount, when, status, onPress, rebookLabel, onRebook }: { icon: IconName; title: string; amount: string; when: string; status: string; onPress: () => void; rebookLabel?: string; onRebook?: () => void }) => (
  <View style={{ paddingVertical: spacing.sm }}>
    <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${status}, ${amount}`} onPress={onPress} style={{ flexDirection: 'row', gap: spacing.md, minHeight: minHitArea }}>
      <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.md, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
        <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
      </View>
      <View style={{ flex: 1, gap: spacing.xs }}>
        <Text numberOfLines={2} style={{ ...nativeText.h3 }}>{title}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{when} · {status}</Text>
      </View>
      <Text style={{ ...nativeText.h3 }}>{amount}</Text>
    </Pressable>
    {rebookLabel && onRebook ? (
      <Pressable accessibilityRole="button" accessibilityLabel={rebookLabel} onPress={onRebook} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, minHeight: minHitArea, marginLeft: sizes.tile + spacing.md }}>
        <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{rebookLabel}</Text>
        <AppIcon name="arrow-forward" color={colors.primaryInk} />
      </Pressable>
    ) : null}
  </View>
);
""")
p.replace_once("packages/ui/src/index.ts", "export * from './BottomSheet';\n", "export * from './ActivityViews';\nexport * from './BottomSheet';\n", done_if="export * from './ActivityViews';")

# ---------- the rows, shared by Activity and Activity History ----------
p.create("apps/customer/src/state/useActivityRows.ts", r"""import { useFocusEffect } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { formatBaht, formatLocalDateTime, formatOrderTime, sortOrdersForInbox, utcOffsetMinutes, type OrderView } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import type { IconName } from '@lelelolo/ui';
import { useCatalog } from '../data/useCatalog';
import { categoryIcon } from '../home/categoryIcon';
import { useAuth, useOrders } from './session';

export type ActivityRowData = { order: OrderView; title: string; categoryId: string | null; icon: IconName; when: string; amount: string; finished: boolean };

/** The customer's orders as Activity rows (open first, then newest), named by shop. Reloads when the screen comes into view. */
export const useActivityRows = () => {
  const t = useT();
  const { status } = useAuth();
  const { orders, error, reload, configured } = useOrders();
  const { vendors, categories } = useCatalog();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const rows = useMemo<ActivityRowData[]>(() => {
    const shops = new Map(vendors.map((v) => [v.id, v]));
    const cats = new Map(categories.map((c) => [c.id, c]));
    return sortOrdersForInbox(orders ?? []).map((order) => {
      const shop = shops.get(order.vendorId);
      const cat = shop ? cats.get(shop.categoryId) : undefined;
      return {
        order,
        title: shop?.name ?? t('orders.itemTitle'),
        categoryId: shop?.categoryId ?? null,
        icon: categoryIcon(cat?.name ?? '', cat?.icon),
        when: formatOrderTime(order) ?? formatLocalDateTime(order.createdAtMs, utcOffsetMinutes(order.timeZone, order.createdAtMs)),
        amount: formatBaht(order.totalMinor),
        finished: order.status === 'done' || order.status === 'cancelled',
      };
    });
  }, [orders, vendors, categories, t]);
  return { rows, orders, error, reload, configured, status, categories };
};
""")

# ---------- Activity tab ----------
A = "apps/customer/app/(tabs)/activity.tsx"
p.rewrite(A, r"""import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { sizes, spacing, nativeText } from '@lelelolo/tokens';
import { statusLabel, type Progress } from '@lelelolo/types';
import { ActivityRow, EmptyState, PillButton, Screen, ShortcutCard } from '@lelelolo/ui';
import { useActivityRows } from '../../src/state/useActivityRows';
import { useApis } from '../../src/state/session';

/** How many orders Activity shows under Recent; the rest are on the History page. */
const RECENT_COUNT = 5;

/** Activity tab (Grab IMG_5770): the title with a History button, a sideways row of cards (Coins, My requests), then Recent orders with Rebook. */
export default function Activity() {
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { rows, orders, error, configured, status } = useActivityRows();
  const [progress, setProgress] = useState<Progress | null>(null);
  const signedIn = configured && status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!apis || !signedIn) return undefined;
    let alive = true;
    void apis.rewards.progress().then((r) => { if (alive && r.ok) setProgress(r.data); });
    return () => { alive = false; };
  }, [apis, signedIn]));

  return (
    <Screen safeTop scroll>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
        <Text accessibilityRole="header" style={{ ...nativeText.h1 }}>{t('tab.activity')}</Text>
        {signedIn ? <PillButton icon="time-outline" label={t('activity.history')} onPress={() => router.push('/activity-history')} /> : null}
      </View>
      {!configured ? <EmptyState title={t('orders.notConnected')} /> : null}
      {configured && status === 'signed_out' ? <EmptyState title={t('orders.signInToSee')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
      {signedIn ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }}>
          {progress ? <View style={{ width: sizes.railCard }}><ShortcutCard line={t('activity.coinsHelp')} title={t('activity.coinsNow', { n: progress.coins })} icon="gift-outline" onPress={() => router.push('/rewards')} /></View> : null}
          <View style={{ width: sizes.railCard }}><ShortcutCard line={t('activity.requestsHelp')} title={t('orders.myRequests')} icon="flash-outline" onPress={() => router.push('/requests')} /></View>
        </ScrollView>
      ) : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {signedIn && orders && orders.length === 0 ? <EmptyState title={t('orders.empty')} help={t('activity.emptyHelp')} actionLabel={t('activity.find')} onAction={() => router.push('/look-around')} /> : null}
      {signedIn && orders === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {signedIn && rows.length > 0 ? (
        <View>
          <Text accessibilityRole="header" style={{ ...nativeText.h2, paddingBottom: spacing.sm }}>{t('activity.recent')}</Text>
          {rows.slice(0, RECENT_COUNT).map((r) => (
            <ActivityRow
              key={r.order.id}
              icon={r.icon}
              title={r.title}
              amount={r.amount}
              when={r.when}
              status={statusLabel[r.order.status]}
              onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
              rebookLabel={r.finished ? t('activity.rebook') : undefined}
              onRebook={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: r.order.vendorId, name: r.title } })}
            />
          ))}
        </View>
      ) : null}
    </Screen>
  );
}
""", "a1ec4b46b627444c81716825adaa947f04ac7948", "useActivityRows")

# ---------- Activity History page ----------
p.create("apps/customer/app/activity-history.tsx", r"""import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { statusLabel } from '@lelelolo/types';
import { ActivityRow, Chip, EmptyState, Screen } from '@lelelolo/ui';
import { useActivityRows } from '../src/state/useActivityRows';

/** Activity History (Grab IMG_5773): every order, with Chips to show one service at a time. */
export default function ActivityHistory() {
  const router = useRouter();
  const t = useT();
  const { rows, orders, error, categories } = useActivityRows();
  const [categoryId, setCategoryId] = useState<string | null>(null);
  // Only services the person has ordered from get a Chip.
  const used = useMemo(() => categories.filter((c) => rows.some((r) => r.categoryId === c.id)), [categories, rows]);
  const shown = categoryId === null ? rows : rows.filter((r) => r.categoryId === categoryId);
  return (
    <Screen scroll>
      {used.length > 1 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
          <Chip label={t('activity.all')} selected={categoryId === null} onPress={() => setCategoryId(null)} />
          {used.map((c) => <Chip key={c.id} label={c.name} selected={categoryId === c.id} onPress={() => setCategoryId(c.id)} />)}
        </ScrollView>
      ) : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <EmptyState title={t('orders.empty')} help={t('activity.emptyHelp')} /> : null}
      <View>
        {shown.map((r) => (
          <ActivityRow
            key={r.order.id}
            icon={r.icon}
            title={r.title}
            amount={r.amount}
            when={r.when}
            status={statusLabel[r.order.status]}
            onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
            rebookLabel={r.finished ? t('activity.rebook') : undefined}
            onRebook={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: r.order.vendorId, name: r.title } })}
          />
        ))}
      </View>
    </Screen>
  );
}
""")
p.replace_once("apps/customer/app/_layout.tsx", "        <Stack.Screen name=\"search\" options={{ headerShown: false }} />\n",
               "        <Stack.Screen name=\"search\" options={{ headerShown: false }} />\n        <Stack.Screen name=\"activity-history\" options={{ title: t('activity.historyTitle') }} />\n", done_if="name=\"activity-history\"")
p.replace_once("apps/customer/app/(tabs)/_layout.tsx", "<Tabs.Screen name=\"activity\" options={{ title: t('tab.activity'), tabBarIcon",
               "<Tabs.Screen name=\"activity\" options={{ title: t('tab.activity'), headerShown: false, tabBarIcon", done_if="headerShown: false, tabBarIcon: tabIcon('receipt'")

EN = "packages/i18n/src/messages/en.ts"
TH = "packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'activity.find': 'Find a vendor',\n", "  'activity.find': 'Find a vendor',\n  'activity.history': 'History',\n  'activity.historyTitle': 'Activity History',\n  'activity.recent': 'Recent',\n  'activity.rebook': 'Rebook',\n  'activity.all': 'All',\n  'activity.coinsNow': 'You have {{n}} coins now',\n  'activity.coinsHelp': 'Use them for rewards',\n  'activity.requestsHelp': 'Request now',\n", done_if="'activity.history'")
p.replace_once(TH, "  'activity.find': 'หาผู้ให้บริการ',\n", "  'activity.find': 'หาผู้ให้บริการ',\n  'activity.history': 'ประวัติ',\n  'activity.historyTitle': 'ประวัติกิจกรรม',\n  'activity.recent': 'ล่าสุด',\n  'activity.rebook': 'จองอีกครั้ง',\n  'activity.all': 'ทั้งหมด',\n  'activity.coinsNow': 'คุณมี {{n}} เหรียญ',\n  'activity.coinsHelp': 'ใช้แลกรางวัลได้',\n  'activity.requestsHelp': 'ขอบริการทันที',\n", done_if="'activity.history'")
p.apply()
