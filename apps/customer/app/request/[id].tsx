import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  formatBaht, formatCountdown, formatDistance, isRequestOpen, requestRadiusMeters, requestSecondsLeft,
} from '@lelelolo/types';
import { Button, Card, Screen, confirmAction } from '@lelelolo/ui';
import { useRequest } from '../../src/state/session';

/** One request: the countdown, how wide the search is, and the offers coming in (cheapest first). */
export default function RequestScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { request, offers, error, reload, apis } = useRequest(id);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (request?.status === 'matched' && request.orderId) router.replace({ pathname: '/orders/[id]', params: { id: request.orderId } });
  }, [request, router]);

  if (!request) return <Screen title="Request"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;

  const open = isRequestOpen(request, nowMs);
  const choose = async (offerId: string) => {
    if (!apis || busy) return;
    setBusy(true); setProblem(null);
    const r = await apis.requests.chooseOffer(offerId);
    setBusy(false);
    if (!r.ok) { setProblem(r.message); await reload(); return; }
    router.replace({ pathname: '/orders/[id]', params: { id: r.data } });
  };
  const cancel = async () => {
    if (!apis || !(await confirmAction('Cancel this request?', 'Providers will stop seeing it.', 'Cancel request'))) return;
    const r = await apis.requests.cancelRequest(request.id);
    setProblem(r.ok ? null : r.message);
    await reload();
  };

  return (
    <Screen title="Request" scroll>
      <Card>
        <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>
          {open ? `Looking nearby · ${formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left` : request.status === 'cancelled' ? 'Cancelled' : 'This request has ended'}
        </Text>
        {open ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Searching within {formatDistance(requestRadiusMeters(request.createdAtMs, nowMs))}. The search widens while you wait.</Text> : null}
        {request.note ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{request.note}</Text> : null}
      </Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Offers ({offers.length})</Text>
      {offers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{open ? 'Waiting for providers to answer…' : 'No offers came in.'}</Text> : null}
      {offers.map((o) => (
        <Card key={o.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.shopName}</Text>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{formatBaht(o.priceMinor)} · arrives in about {o.etaMinutes} min{o.distanceM !== null ? ` · ${formatDistance(o.distanceM)} away` : ''}</Text>
          {open ? <Button label={busy ? 'Choosing…' : 'Choose this provider'} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
        </Card>
      ))}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {open ? <View style={{ gap: spacing.sm }}><Button label="Cancel request" variant="secondary" onPress={() => { void cancel(); }} /></View> : <Button label="Back to Look Around" variant="secondary" onPress={() => router.replace('/')} />}
    </Screen>
  );
}
