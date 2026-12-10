import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { choosePhoto, currentPosition } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');
  const [uploading, setUploading] = useState(false);
  const { photos, reload: reloadPhotos } = useOrderPhotos(id);
  // Location is shared only between "On my way" and "Arrived".
  const share = useLiveShare(id, detail?.order.status === 'on_the_way');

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

  const addPhoto = async (kind: (typeof photoKinds)[number]) => {
    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    try {
      const uri = await choosePhoto();
      if (!uri) { setProblem('No photo was added'); return; }
      const here = await currentPosition();
      const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
      setProblem(r.ok ? null : r.message);
    } catch {
      setProblem('The photo could not be added. Try again.');
    } finally {
      setUploading(false);
    }
    await Promise.all([reload(), reloadPhotos()]);
  };

  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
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
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason}</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {order.status === 'on_the_way' ? (
        <Text accessibilityLiveRegion="polite" style={{ color: share === 'sharing' ? colors.success : colors.textMuted, fontSize: fontSizes.caption }}>
          {share === 'denied' ? 'Allow location so the customer can see you coming' : share === 'failed' ? 'Could not share your location. Keep the app open and check your connection' : share === 'sharing' ? 'Sharing your location with the customer until you arrive' : 'Starting location sharing…'}
        </Text>
      ) : null}
      {canAddPhotos || photos.length > 0 ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Photos</Text>
          {photos.length > 0 ? <PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /> : <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>A proof photo is needed before you can mark the order as done.</Text>}
          {canAddPhotos ? (
            <View style={{ gap: spacing.sm }}>
              {photoKinds.map((k) => <Button key={k} label={uploading ? 'Uploading…' : `Add ${photoLabel[k].toLowerCase()} photo`} variant={k === 'proof' ? 'primary' : 'secondary'} disabled={uploading} onPress={() => { void addPhoto(k); }} />)}
            </View>
          ) : null}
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
