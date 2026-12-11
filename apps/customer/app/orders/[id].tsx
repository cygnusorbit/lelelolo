import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel, distanceMeters, photoLabel } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TrackingCard, confirmAction } from '@lelelolo/ui';
import { OrderReview } from '../../src/components/OrderReview';
import { OrderTrust } from '../../src/components/OrderTrust';
import { Safety } from '../../src/components/Safety';
import { currentPosition } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos, useVendorLocation } from '../../src/state/session';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const onTheWay = detail?.order.status === 'on_the_way';
  const vendorLocation = useVendorLocation(id, onTheWay);
  const { photos } = useOrderPhotos(id);
  const [mine, setMine] = useState<{ lat: number; lng: number } | null>(null);
  const [nowMs, setNowMs] = useState(() => Date.now());
  // My own position is read once while the provider is on the way, only to work out the distance. It is never sent or stored.
  useEffect(() => {
    if (!onTheWay) return undefined;
    let alive = true;
    void currentPosition().then((p) => { if (alive) setMine(p); }).catch(() => undefined);
    const t = setInterval(() => setNowMs(Date.now()), 5000);
    return () => { alive = false; clearInterval(t); };
  }, [onTheWay]);

  if (!detail) return <Screen><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? t('common.loading')}</Text></Screen>;
  const { order } = detail;

  const decide = async (extraId: string, decision: 'approved' | 'declined') => {
    if (!apis) return;
    const r = await apis.orders.decideExtra(extraId, decision);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const cancel = async () => {
    if (!apis || !(await confirmAction(t('c.order.cancelTitle'), t('c.order.cannotUndo'), t('action.cancelOrder')))) return;
    const r = await apis.orders.setStatus(order.id, 'cancelled');
    setProblem(r.ok ? null : r.message);
    await reload();
  };

  return (
    <Screen scroll>
      <OrderDetailView
        order={order} items={detail.items} extras={detail.extras}
        extraActions={(x) => (
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <View style={{ flex: 1 }}><Button label={t('common.approve')} onPress={() => { void decide(x.id, 'approved'); }} /></View>
            <View style={{ flex: 1 }}><Button label={t('common.decline')} variant="secondary" onPress={() => { void decide(x.id, 'declined'); }} /></View>
          </View>
        )}
      />
      {onTheWay ? <TrackingCard distanceM={vendorLocation && mine ? distanceMeters(vendorLocation, mine) : null} updatedAtMs={vendorLocation?.updatedAtMs ?? null} nowMs={nowMs} /> : null}
      {photos.length > 0 ? <Card><Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('common.photos')}</Text><PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /></Card> : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      <OrderTrust order={order} onChanged={() => { void reload(); }} />
      {order.status === 'done' ? <OrderReview orderId={order.id} /> : null}
      {conversationId ? <Button label={t('c.order.chat')} variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
      <Safety otherUserId={order.vendorId} orderId={order.id} />
      {customerCanCancel(order.status) ? <Button label={t('action.cancelOrder')} variant="secondary" onPress={() => { void cancel(); }} /> : null}
    </Screen>
  );
}
