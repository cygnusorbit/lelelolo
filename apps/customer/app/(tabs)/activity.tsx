import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { sizes, spacing, nativeText } from '@lelelolo/tokens';
import { orderStatusText, type Progress } from '@lelelolo/types';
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
              status={orderStatusText(r.order)}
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
