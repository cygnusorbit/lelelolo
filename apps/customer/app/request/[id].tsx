import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import {
  DEFAULT_DISPATCH, formatMoney, formatCountdown, formatDistance, isRequestOpen, requestSecondsLeft, searchRadiusMeters, type DispatchSettings,
} from '@lelelolo/types';
import { Button, Card, confirmAction, Screen, TranslatedText } from '@lelelolo/ui';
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

  if (!request) return <Screen><Text style={{ ...nativeText.body, color: error ? colors.danger : colors.textMuted }}>{error ?? t('common.loading')}</Text></Screen>;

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
        <Text style={{ ...nativeText.h2 }}>
          {open ? t('c.req.lookingLeft', { time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) }) : request.status === 'cancelled' ? t('c.req.cancelled') : t('c.req.ended')}
        </Text>
        {open ? <Text style={{ ...nativeText.bodyMuted }}>{t('c.req.searching', { distance: formatDistance(searchRadiusMeters(request.createdAtMs, nowMs, search)) })}</Text> : null}
        {request.note ? <Text style={{ ...nativeText.body }}>{request.note}</Text> : null}
      </Card>
      <Text style={{ ...nativeText.h2 }}>{t('c.req.offers', { n: offers.length })}</Text>
      {offers.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{open ? t('c.req.waiting') : t('c.req.noOffers')}</Text> : null}
      {offers.map((o) => (
        <Card key={o.id}>
          <TranslatedText style={{ ...nativeText.h2 }} text={o.shopName} />
          <Text style={{ ...nativeText.body }}>{t('c.req.offerLine', { price: formatMoney(o.priceMinor, o.currency), minutes: o.etaMinutes })}{o.distanceM !== null ? t('c.req.away', { distance: formatDistance(o.distanceM) }) : ''}</Text>
          {open ? <Button label={busy ? t('c.req.choosing') : t('c.req.choose')} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
        </Card>
      ))}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem ?? error}</Text> : null}
      {open ? <View style={{ gap: spacing.sm }}><Button label={t('common.cancelRequest')} variant="secondary" onPress={() => { void cancel(); }} /></View> : <Button label={t('c.req.backToLook')} variant="secondary" onPress={() => router.replace('/look-around')} />}
    </Screen>
  );
}
