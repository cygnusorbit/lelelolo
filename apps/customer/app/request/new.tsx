import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { bahtToMinor, paymentLabel, paymentMethods, REQUEST_EXPIRY_MINUTES, type SavedPlace } from '@lelelolo/types';
import { Button, PlacePicker, Screen, TextField } from '@lelelolo/ui';
import { analytics } from '../../src/state/analytics';
import { currentPosition } from '../../src/state/device';
import { useApis, useAuth, useCategories } from '../../src/state/session';
import { usePreferredPayment } from '../../src/state/usePreferredPayment';

/** Request now: say what you need, nearby providers answer with a price and a time, you choose one. */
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
    return <Screen><Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('c.new.signInToSend')}</Text><Button label={t('common.signIn')} onPress={() => router.replace('/sign-in')} /></Screen>;
  }

  const submit = async () => {
    if (!apis || busy) return;
    setError(null);
    if (!categoryId) { setError(t('c.new.chooseService')); return; }
    const budgetMinor = budget.trim() === '' ? null : bahtToMinor(budget);
    if (budget.trim() !== '' && budgetMinor === null) { setError(t('c.new.budgetFormat')); return; }
    setBusy(true);
    const saved = places.find((p) => p.id === placeId);
    const here = saved ? saved.location : await currentPosition().catch(() => null);
    if (!here) { setBusy(false); setError(t('c.new.turnOnLocation')); return; }
    const r = await apis.requests.createRequest({ categoryId, note, budgetMinor, paymentMethod: payment, location: here });
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    analytics.track('request_now', { app: 'customer' });
    router.replace({ pathname: '/request/[id]', params: { id: r.data } });
  };

  return (
    <Screen scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        {t('c.new.intro', { minutes: REQUEST_EXPIRY_MINUTES })}
      </Text>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('c.new.whatNeed')}</Text>
      {instant.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.new.noService')}</Text> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {instant.map((c) => <Button key={c.id} label={c.name} variant={c.id === categoryId ? 'primary' : 'secondary'} onPress={() => setCategoryId(c.id)} />)}
      </View>
      <TextField label={t('c.new.details')} value={note} onChangeText={setNote} maxLength={500} placeholder={t('c.new.detailsHint')} />
      {places.length > 0 ? (
        <>
          <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('place.where')}</Text>
          <PlacePicker places={places} chosen={placeId} onChoose={setPlaceId} />
        </>
      ) : null}
      <TextField label={t('c.new.budget')} value={budget} onChangeText={setBudget} keyboardType="decimal-pad" placeholder="500" />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('c.new.payWith')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {paymentMethods.map((m) => <Button key={m} label={paymentLabel[m]} variant={m === payment ? 'primary' : 'secondary'} onPress={() => setPayment(m)} />)}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label={busy ? t('common.sending') : t('c.new.send')} onPress={() => { void submit(); }} disabled={busy || instant.length === 0} />
    </Screen>
  );
}
