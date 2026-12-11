import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { EmptyState, OrderListItem, Screen } from '@lelelolo/ui';
import { useOrders } from '../../src/state/AuthProvider';

/** Orders tab: new orders waiting for an answer first, then the rest. Reloads each time the tab comes into view. */
export default function Orders() {
  const router = useRouter();
  const t = useT();
  const { orders, error, reload, configured } = useOrders();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const waiting = orders?.filter((o) => o.status === 'requested').length ?? 0;

  return (
    <Screen scroll>
      {!configured ? <EmptyState title={t('vo.notConnected')} /> : null}
      {waiting > 0 ? <Text style={{ color: colors.warning, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{t('vo.waiting', { n: waiting })}</Text> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <EmptyState title={t('vo.empty')} help={t('vhome.ordersHelp')} /> : null}
      {configured && orders === null && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
    </Screen>
  );
}
