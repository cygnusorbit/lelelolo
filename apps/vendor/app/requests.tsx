import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { etaMinutes, formatBaht, formatCountdown, formatDistance, paymentLabel, requestSecondsLeft, type OpenRequestView } from '@lelelolo/types';
import { Button, Card, Screen, TextField } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useCategories, useOpenRequests } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

const OfferForm = ({ request, categoryName, nowMs, onDone }: { request: OpenRequestView; categoryName: string; nowMs: number; onDone: () => Promise<void> }) => {
  const apis = useApis();
  const [price, setPrice] = useState('');
  const [minutes, setMinutes] = useState(String(etaMinutes(request.distanceM)));
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const offered = request.myOfferStatus === 'offered';
  const withdrawn = request.myOfferStatus === 'withdrawn';

  const send = async () => {
    if (!apis || busy) return;
    const priceMinor = bahtToMinor(price);
    if (priceMinor === null) { setProblem('Enter your price in baht, for example 400'); return; }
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
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{categoryName}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        About {formatDistance(request.distanceM)} away (area only) · {paymentLabel[request.paymentMethod]}{request.budgetMinor !== null ? ` · budget ${formatBaht(request.budgetMinor)}` : ''} · {formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left
      </Text>
      {request.note ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{request.note}</Text> : null}
      {request.myOfferStatus === 'chosen' ? <Text style={{ color: colors.success, fontSize: fontSizes.body }}>The customer chose you. Open Orders.</Text> : null}
      {request.myOfferStatus === 'declined' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>The customer chose someone else.</Text> : null}
      {request.myOfferStatus === 'chosen' || request.myOfferStatus === 'declined' ? null : (
        <>
          <TextField label="Your price in baht" value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="400" />
          <TextField label="Minutes to arrive" value={minutes} onChangeText={setMinutes} keyboardType="number-pad" />
          {problem ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem}</Text> : null}
          <Button label={busy ? 'Sending…' : offered ? 'Update my offer' : withdrawn ? 'Offer again' : 'Send offer'} onPress={() => { void send(); }} disabled={busy} />
          {offered ? <Button label="Withdraw my offer" variant="secondary" onPress={() => { void withdraw(); }} disabled={busy} /> : null}
        </>
      )}
    </Card>
  );
};

/** Requests near this provider that are still open. Only the area is shown until the customer chooses. */
export default function Requests() {
  const router = useRouter();
  const { state } = useVendor();
  const { categories } = useCategories();
  const canAnswer = state.online && state.approval === 'approved';
  const { requests, error, reload } = useOpenRequests(canAnswer);
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <Screen title="Requests" scroll>
      {!canAnswer ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Go online with an approved shop to see requests near you.</Text>
          <Button label="Back to my shop" variant="secondary" onPress={() => router.replace('/')} />
        </View>
      ) : null}
      {canAnswer && requests.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No open requests near you right now. This list refreshes by itself.</Text> : null}
      {requests.map((r) => <OfferForm key={r.id} request={r} categoryName={categories.find((c) => c.id === r.categoryId)?.name ?? 'Service'} nowMs={nowMs} onDone={reload} />)}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
    </Screen>
  );
}
