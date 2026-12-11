import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  DEFAULT_DISPATCH, formatBaht, formatCountdown, formatDistance, isRequestOpen, requestSecondsLeft, searchRadiusMeters, type DispatchSettings,
} from '@lelelolo/types';
import { Button, Card, Screen, confirmAction } from '@lelelolo/ui';
import { useRequest } from '../../src/state/session';

/** One request: the countdown, how wide the search is, and the offers coming in (cheapest first). */
export default function RequestScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const t = useT();
  const { request, offers, error, reload, apis } = useRequest(id);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [search, setSearch] = useState<DispatchSettings>(DEFAULT_DISPATCH);

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.requests.searchSettings().then((r) => { if (alive && r.ok) setSearch(r.data); });
    return () => { alive = false; };
  }, [apis]);
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (request?.status === 'matched' && request.orderId) router.replace({ pathname: '/orders/[id]', params: { id: request.orderId } });
  }, [request, router]);

  if (!request) return <Screen><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? t('common.loading')}</Text></Screen>;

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
    if (!apis || !(await confirmAction(t('c.req.cancelTitle'), t('c.req.stopSeeing'), t('common.cancelRequest')))) return;
    const r = await apis.requests.cancelRequest(request.id);
    setProblem(r.ok ? null : r.message);
    await reload();
  };

  return (
    <Screen scroll>
      <Card>
        <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>
          {open ? t('c.req.lookingLeft', { time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) }) : request.status === 'cancelled' ? t('c.req.cancelled') : t('c.req.ended')}
        </Text>
        {open ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.req.searching', { distance: formatDistance(searchRadiusMeters(request.createdAtMs, nowMs, search)) })}</Text> : null}
        {request.note ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{request.note}</Text> : null}
      </Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('c.req.offers', { n: offers.length })}</Text>
      {offers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{open ? t('c.req.waiting') : t('c.req.noOffers')}</Text> : null}
      {offers.map((o) => (
        <Card key={o.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.shopName}</Text>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('c.req.offerLine', { price: formatBaht(o.priceMinor), minutes: o.etaMinutes })}{o.distanceM !== null ? t('c.req.away', { distance: formatDistance(o.distanceM) }) : ''}</Text>
          {open ? <Button label={busy ? t('c.req.choosing') : t('c.req.choose')} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
        </Card>
      ))}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {open ? <View style={{ gap: spacing.sm }}><Button label={t('common.cancelRequest')} variant="secondary" onPress={() => { void cancel(); }} /></View> : <Button label={t('c.req.backToLook')} variant="secondary" onPress={() => router.replace('/look-around')} />}
    </Screen>
  );
}
