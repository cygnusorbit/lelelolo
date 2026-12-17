import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { currencyLabel, parseMoney, paymentLabel, REQUEST_EXPIRY_MINUTES, type SavedPlace } from '@lelelolo/types';
import { Button, Chip, PlacePicker, Screen, TextField } from '@lelelolo/ui';
import { analytics } from '../../src/state/analytics';
import { currentPosition } from '../../src/state/device';
import { useApis, useAuth, useCategories } from '../../src/state/session';
import { usePreferredPayment } from '../../src/state/usePreferredPayment';
import { useEnabledPaymentMethods } from '../../src/state/useEnabledPaymentMethods';

/** Request now: say what you need, nearby vendors answer with a price and a time, you choose one. */
export default function NewRequest() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const apis = useApis();
  const { categories } = useCategories();
  const instant = categories.filter((c) => c.instant === true);
  const [categoryId, setCategoryId] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [budget, setBudget] = useState('');
  const [payment, setPayment] = usePreferredPayment();
  const enabledPayments = useEnabledPaymentMethods();
  const paymentChoice = enabledPayments.includes(payment) ? payment : enabledPayments[0] ?? payment;
  const [places, setPlaces] = useState<SavedPlace[]>([]);
  const [placeId, setPlaceId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Saved places (Account -> Saved places) can be chosen instead of where the phone is now.
  useEffect(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.account.places().then((r) => { if (alive && r.ok) setPlaces(r.data); });
    return () => { alive = false; };
  }, [apis, status]);

  if (status !== 'signed_in') {
    return <Screen><Text style={{ ...nativeText.body }}>{t('c.new.signInToSend')}</Text><Button label={t('common.signIn')} onPress={() => router.replace('/sign-in')} /></Screen>;
  }

  const submit = async () => {
    if (!apis || busy) return;
    setError(null);
    if (!categoryId) { setError(t('c.new.chooseService')); return; }
    const budgetMinor = budget.trim() === '' ? null : parseMoney(budget);
    if (budget.trim() !== '' && budgetMinor === null) { setError(t('c.new.budgetFormat')); return; }
    setBusy(true);
    const saved = places.find((p) => p.id === placeId);
    const here = saved ? saved.location : await currentPosition().catch(() => null);
    if (!here) { setBusy(false); setError(t('c.new.turnOnLocation')); return; }
    const r = await apis.requests.createRequest({ categoryId, note, budgetMinor, paymentMethod: paymentChoice, location: here });
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    analytics.track('request_now', { app: 'customer' });
    router.replace({ pathname: '/request/[id]', params: { id: r.data } });
  };

  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>
        {t('c.new.intro', { minutes: REQUEST_EXPIRY_MINUTES })}
      </Text>
      <Text style={{ ...nativeText.h3 }}>{t('c.new.whatNeed')}</Text>
      {instant.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('c.new.noService')}</Text> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {instant.map((c) => <Chip key={c.id} label={c.name} selected={c.id === categoryId} onPress={() => setCategoryId(c.id)} />)}
      </View>
      <TextField label={t('c.new.details')} value={note} onChangeText={setNote} maxLength={500} placeholder={t('c.new.detailsHint')} />
      {places.length > 0 ? (
        <>
          <Text style={{ ...nativeText.h3 }}>{t('place.where')}</Text>
          <PlacePicker places={places} chosen={placeId} onChoose={setPlaceId} />
        </>
      ) : null}
      <TextField kind="money" label={t('c.new.budget', { currency: currencyLabel() })} value={budget} onChangeText={setBudget} keyboardType="decimal-pad" placeholder="500" />
      <Text style={{ ...nativeText.h3 }}>{t('c.new.payWith')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {enabledPayments.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === paymentChoice} onPress={() => setPayment(m)} />)}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={busy ? t('common.sending') : t('c.new.send')} onPress={() => { void submit(); }} disabled={busy || instant.length === 0} />
    </Screen>
  );
}
