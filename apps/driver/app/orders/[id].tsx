import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { driverActions, photoKinds, photoLabel, showsAddress, type OrderAction } from '@lelelolo/types';
import { AddressDetailsCard, Button, Card, CompletionCard, OrderDetailView, PhotoGrid, Screen } from '@lelelolo/ui';
import { JobCustomer } from '../../src/components/JobCustomer';
import { useApis, useOrderAddress, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { choosePhoto, currentPosition } from '../../src/state/device';
import { useLiveShare } from '../../src/state/useLiveShare';

/** One job: On my way, Arrived, Start work, photos, the customer's code and Mark done. No cancel, price change, payment or chat: those belong to the vendor (migration 0048). */
export default function Job() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { detail, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const { photos, reload: reloadPhotos } = useOrderPhotos(id);
  const withAddress = detail !== null && showsAddress(detail.order);
  const address = useOrderAddress(id, withAddress);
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
  const confirmCode = async (code?: string) => {
    if (!apis) return { ok: false, message: t('signin.notSetUp') };
    const r = await apis.trust.confirmCompletion(order.id, code ?? '');
    if (r.ok) void reload();
    return r;
  };

  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  const actions = driverActions(order.status, order.proofPhotoCount);
  return (
    <Screen scroll>
      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      <JobCustomer orderId={order.id} />
      {withAddress ? <AddressDetailsCard details={address.details} error={address.error} /> : null}
      {actions.length > 0 ? (
        <Card>
          <Text style={{ ...nativeText.h2 }}>{t('vd.nextStep')}</Text>
          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} disabled={a.blockedReason !== undefined} onPress={() => { void run(a.to); }} />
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
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      <CompletionCard role="vendor" order={order} code={null} onConfirm={confirmCode} />
      <Button label={t('safety.openFromOrder')} variant="secondary" onPress={() => router.push({ pathname: '/safety', params: { order: order.id } })} />
    </Screen>
  );
}
