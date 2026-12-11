import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, OrderListItem, Screen } from '@lelelolo/ui';
import { useOrders } from '../../src/state/AuthProvider';

export default function Orders() {
  const router = useRouter();
  const t = useT();
  const { orders, error, reload, configured } = useOrders();
  const waiting = orders?.filter((o) => o.status === 'requested').length ?? 0;

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('vo.notConnected')}</Text> : null}
      {waiting > 0 ? <Text style={{ color: colors.warning, fontSize: fontSizes.body, fontWeight: '700' }}>{t('vo.waiting', { n: waiting })}</Text> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('vo.empty')}</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured ? <Button label={t('common.refresh')} variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
