import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, OrderListItem, Screen } from '@lelelolo/ui';
import { useOrders } from '../../src/state/AuthProvider';

export default function Orders() {
  const router = useRouter();
  const { orders, error, reload, configured } = useOrders();
  const waiting = orders?.filter((o) => o.status === 'requested').length ?? 0;

  return (
    <Screen title="Orders" scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.</Text> : null}
      {waiting > 0 ? <Text style={{ color: colors.warning, fontSize: fontSizes.body, fontWeight: '700' }}>{waiting} waiting for your answer</Text> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No orders yet. Go online so customers can find you.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title="Customer order" onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
