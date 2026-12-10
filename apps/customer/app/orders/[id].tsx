import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel } from '@lelelolo/types';
import { Button, OrderDetailView, Screen, confirmAction } from '@lelelolo/ui';
import { useApis, useOrderDetail } from '../../src/state/session';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
  const { order } = detail;

  const decide = async (extraId: string, decision: 'approved' | 'declined') => {
    if (!apis) return;
    const r = await apis.orders.decideExtra(extraId, decision);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const cancel = async () => {
    if (!apis || !(await confirmAction('Cancel this order?', 'This cannot be undone.', 'Cancel order'))) return;
    const r = await apis.orders.setStatus(order.id, 'cancelled');
    setProblem(r.ok ? null : r.message);
    await reload();
  };

  return (
    <Screen title="Order" scroll>
      <OrderDetailView
        order={order} items={detail.items} extras={detail.extras}
        extraActions={(x) => (
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <View style={{ flex: 1 }}><Button label="Approve" onPress={() => { void decide(x.id, 'approved'); }} /></View>
            <View style={{ flex: 1 }}><Button label="Decline" variant="secondary" onPress={() => { void decide(x.id, 'declined'); }} /></View>
          </View>
        )}
      />
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
      {customerCanCancel(order.status) ? <Button label="Cancel order" variant="secondary" onPress={() => { void cancel(); }} /> : null}
    </Screen>
  );
}
