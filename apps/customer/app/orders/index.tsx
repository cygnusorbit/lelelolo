import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, OrderListItem, Screen } from '@lelelolo/ui';
import { useAuth, useOrders } from '../../src/state/session';

export default function MyOrders() {
  const router = useRouter();
  const { status } = useAuth();
  const { orders, error, reload, configured } = useOrders();

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.</Text> : null}
      {configured && status === 'signed_out' ? <Button label="Sign in to see your orders" onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>You have no orders yet.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title="Order" onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured && status === 'signed_in' ? <Button label="My requests" variant="secondary" onPress={() => router.push('/requests')} /> : null}
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
