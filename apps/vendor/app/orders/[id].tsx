import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useOrderDetail } from '../../src/state/AuthProvider';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
  const { order } = detail;

  const run = async (to: OrderAction['to']) => {
    if (!apis) return;
    const r = await apis.orders.setStatus(order.id, to);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const press = async (a: OrderAction) => {
    if (a.to === 'cancelled' && !(await confirmAction(`${a.label}?`, 'This cannot be undone.', a.label))) return;
    await run(a.to);
  };
  const propose = async () => {
    if (!apis) return;
    const amount = bahtToMinor(extraPrice);
    if (amount === null) { setProblem('Enter the amount in baht, for example 200'); return; }
    const r = await apis.orders.proposeExtra(order.id, extraText, amount);
    setProblem(r.ok ? null : r.message);
    if (r.ok) { setExtraText(''); setExtraPrice(''); }
    await reload();
  };

  const actions = vendorActions(order.status, order.proofPhotoCount);
  return (
    <Screen title="Order" scroll>
      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      {actions.length > 0 ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Next step</Text>
          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => { void press(a); }} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason} (photo upload arrives in the next phase)</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {canProposeExtra(order.status) ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Ask for an extra charge</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>The customer must approve it before the total changes.</Text>
          <TextField label="What for" value={extraText} onChangeText={setExtraText} maxLength={200} />
          <TextField label="Amount in baht" value={extraPrice} onChangeText={setExtraPrice} keyboardType="decimal-pad" placeholder="200" />
          <Button label="Send to customer" variant="secondary" onPress={() => { void propose(); }} />
        </Card>
      ) : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the customer" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
    </Screen>
  );
}
