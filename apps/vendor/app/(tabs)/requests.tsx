import { useRouter } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { Text, Vibration, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { currencyLabel, etaMinutes, formatMoney, formatCountdown, formatDistance, freshRequestIds, paymentLabel, requestSecondsLeft, type OpenRequestView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen, TextField } from '@lelelolo/ui';
import { parseMoney } from '@lelelolo/vendor-core';
import { useApis, useCategories, useOpenRequests } from '../../src/state/AuthProvider';
import { useVendor } from '../../src/state/VendorProvider';

/** The buzz when a new request arrives while this screen is open (the push sound covers the app being closed). Android plays the pattern; iPhone buzzes once. */
const RING_VIBRATION = [0, 400, 250, 400];

const OfferForm = ({ request, categoryName, nowMs, onDone }: { request: OpenRequestView; categoryName: string; nowMs: number; onDone: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const currency = useVendor().sync.shopCurrency?.currency ?? null;
  const [price, setPrice] = useState('');
  const [minutes, setMinutes] = useState(String(etaMinutes(request.distanceM)));
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const offered = request.myOfferStatus === 'offered';
  const withdrawn = request.myOfferStatus === 'withdrawn';

  const send = async () => {
    if (!apis || busy) return;
    const priceMinor = parseMoney(price, currency);
    if (priceMinor === null) { setProblem(t('vr.priceFormat')); return; }
    setBusy(true); setProblem(null);
    const r = await apis.requests.respond(request.id, priceMinor, Number(minutes));
    setBusy(false);
    if (!r.ok) setProblem(r.message);
    await onDone();
  };
  const withdraw = async () => {
    if (!apis || busy || !request.myOfferId) return;
    setBusy(true); setProblem(null);
    const r = await apis.requests.withdraw(request.myOfferId);
    setBusy(false);
    if (!r.ok) setProblem(r.message);
    await onDone();
  };

  return (
    <Card>
      <Text style={{ ...nativeText.h2 }}>{categoryName}</Text>
      <Text style={{ ...nativeText.bodyMuted }}>
        {t('vr.line', { distance: formatDistance(request.distanceM), method: paymentLabel[request.paymentMethod], budget: request.budgetMinor !== null ? t('vr.budget', { amount: formatMoney(request.budgetMinor, request.currency) }) : '', time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) })}
      </Text>
      {request.note ? <Text style={{ ...nativeText.body }}>{request.note}</Text> : null}
      {request.myOfferStatus === 'chosen' ? <Text style={{ ...nativeText.success }}>{t('vr.chosen')}</Text> : null}
      {request.myOfferStatus === 'declined' ? <Text style={{ ...nativeText.bodyMuted }}>{t('vr.declined')}</Text> : null}
      {request.myOfferStatus === 'chosen' || request.myOfferStatus === 'declined' ? null : (
        <>
          <TextField kind="money" currency={currency ?? undefined} label={t('vr.yourPrice', { currency: currencyLabel(currency) })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="400" />
          <TextField kind="integer" label={t('vr.minutes')} value={minutes} onChangeText={setMinutes} keyboardType="number-pad" />
          {problem ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem}</Text> : null}
          <Button label={busy ? t('common.sending') : offered ? t('vr.update') : withdrawn ? t('vr.again') : t('vr.send')} onPress={() => { void send(); }} disabled={busy} />
          {offered ? <Button label={t('vr.withdraw')} variant="secondary" onPress={() => { void withdraw(); }} disabled={busy} /> : null}
        </>
      )}
    </Card>
  );
};

/** Requests near this vendor that are still open. Only the area is shown until the customer chooses. */
export default function Requests() {
  const router = useRouter();
  const t = useT();
  const { state } = useVendor();
  const { categories } = useCategories();
  const canAnswer = state.online && state.approval === 'approved';
  const { requests, error, reload } = useOpenRequests(canAnswer);
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const knownRequests = useRef<Set<string>>(new Set());
  useEffect(() => {
    const fresh = freshRequestIds(knownRequests.current, requests.filter((r) => r.myOfferStatus === null));
    requests.forEach((r) => knownRequests.current.add(r.id));
    if (fresh.length > 0) Vibration.vibrate(RING_VIBRATION);
  }, [requests]);

  return (
    <Screen scroll>
      {!canAnswer ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ ...nativeText.bodyMuted }}>{t('vr.goOnline')}</Text>
          <Button label={t('vr.backToShop')} variant="secondary" onPress={() => router.replace('/')} />
        </View>
      ) : null}
      {canAnswer && requests.length === 0 ? <EmptyState title={t('vr.none')} /> : null}
      {requests.map((r) => <OfferForm key={r.id} request={r} categoryName={categories.find((c) => c.id === r.categoryId)?.name ?? t('vr.service')} nowMs={nowMs} onDone={reload} />)}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </Screen>
  );
}
