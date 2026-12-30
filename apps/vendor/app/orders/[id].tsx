import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { canProposeExtra, driverActions, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { currencyLabel, parseMoney } from '@lelelolo/vendor-core';
import { choosePhoto, currentPosition } from '../../src/state/device';
import { useApis, useAuth, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';
import { AssignOrder } from '../../src/components/AssignOrder';
import { JobCustomer } from '../../src/components/JobCustomer';
import { OrderTrust } from '../../src/components/OrderTrust';
import { RateCustomer } from '../../src/components/RateCustomer';
import { Safety } from '../../src/components/Safety';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');
  const [uploading, setUploading] = useState(false);
  const { photos, reload: reloadPhotos } = useOrderPhotos(id);
  // Location is shared only between "On my way" and "Arrived".
  const share = useLiveShare(id, detail?.order.status === 'on_the_way');

  if (!detail) return <Screen><Text style={{ ...nativeText.body, color: error ? colors.danger : colors.textMuted }}>{error ?? t('common.loading')}</Text></Screen>;
  const { order } = detail;

  const run = async (to: OrderAction['to']) => {
    if (!apis) return;
    const r = await apis.orders.setStatus(order.id, to);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const press = async (a: OrderAction) => {
    if (a.to === 'cancelled' && !(await confirmAction(`${a.label}?`, t('c.order.cannotUndo'), a.label))) return;
    await run(a.to);
  };
  const propose = async () => {
    if (!apis) return;
    const amount = parseMoney(extraPrice, order.currency);
    if (amount === null) { setProblem(t('vd.amountFormat')); return; }
    const r = await apis.orders.proposeExtra(order.id, extraText, amount);
    setProblem(r.ok ? null : r.message);
    if (r.ok) { setExtraText(''); setExtraPrice(''); }
    await reload();
  };

  const addPhoto = async (kind: (typeof photoKinds)[number]) => {
    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    try {
      const uri = await choosePhoto();
      if (!uri) { setProblem(t('vd.noPhoto')); return; }
      const here = await currentPosition();
      const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
      setProblem(r.ok ? null : r.message);
    } catch {
      setProblem(t('vd.photoFailed'));
    } finally {
      setUploading(false);
    }
    await Promise.all([reload(), reloadPhotos()]);
  };

  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  // Someone who is not the order's vendor but can open it is the Team driver it was assigned to (Driver mode).
  const isDriver = userId !== null && order.vendorId !== userId;
  const actions = (isDriver ? driverActions : vendorActions)(order.status, order.proofPhotoCount);
  return (
    <Screen scroll>
      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      {isDriver ? <JobCustomer orderId={order.id} /> : <AssignOrder order={order} onChanged={() => { void reload(); }} />}
      {actions.length > 0 ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('vd.nextStep')}</Text>
          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => { void press(a); }} />
              {a.blockedReason ? <Text style={{ ...nativeText.caption }}>{a.blockedReason}</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {order.status === 'on_the_way' ? (
        <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption, color: share === 'sharing' ? colors.success : colors.textMuted }}>
          {share === 'denied' ? t('vd.shareDenied') : share === 'failed' ? t('vd.shareFailed') : share === 'sharing' ? t('vd.sharing') : t('vd.shareStarting')}
        </Text>
      ) : null}
      {canAddPhotos || photos.length > 0 ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('common.photos')}</Text>
          {photos.length > 0 ? <PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /> : <Text style={{ ...nativeText.caption }}>{t('vd.proofNeeded')}</Text>}
          {canAddPhotos ? (
            <View style={{ gap: spacing.sm }}>
              {photoKinds.map((k) => <Button key={k} label={uploading ? t('vd.uploading') : t('vd.addPhoto', { kind: photoLabel[k].toLowerCase() })} variant={k === 'proof' ? 'primary' : 'secondary'} disabled={uploading} onPress={() => { void addPhoto(k); }} />)}
            </View>
          ) : null}
        </Card>
      ) : null}
      {!isDriver && canProposeExtra(order.status) ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('vd.extraTitle')}</Text>
          <Text style={{ ...nativeText.caption }}>{t('vd.extraNote')}</Text>
          <TextField label={t('vd.whatFor')} value={extraText} onChangeText={setExtraText} maxLength={200} />
          <TextField kind="money" currency={order.currency ?? undefined} label={t('vd.amount', { currency: currencyLabel(order.currency) })} value={extraPrice} onChangeText={setExtraPrice} keyboardType="decimal-pad" placeholder="200" />
          <Button label={t('vd.sendToCustomer')} variant="secondary" onPress={() => { void propose(); }} />
        </Card>
      ) : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      <OrderTrust order={order} driver={isDriver} onChanged={() => { void reload(); }} />
      {!isDriver && order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}
      {isDriver
        ? <Button label={t('safety.openFromOrder')} variant="secondary" onPress={() => router.push({ pathname: '/safety', params: { order: order.id } })} />
        : <Safety otherUserId={order.customerId} orderId={order.id} />}
      {!isDriver && conversationId ? <Button label={t('vd.chatCustomer')} variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
    </Screen>
  );
}
