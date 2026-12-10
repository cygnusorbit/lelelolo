import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { bahtToMinor, paymentLabel, paymentMethods, REQUEST_EXPIRY_MINUTES, type PaymentMethodValue } from '@lelelolo/types';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { currentPosition } from '../../src/state/device';
import { useApis, useAuth, useCategories } from '../../src/state/session';

/** Request now: say what you need, nearby providers answer with a price and a time, you choose one. */
export default function NewRequest() {
  const router = useRouter();
  const { status } = useAuth();
  const apis = useApis();
  const { categories } = useCategories();
  const instant = categories.filter((c) => c.instant === true);
  const [categoryId, setCategoryId] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [budget, setBudget] = useState('');
  const [payment, setPayment] = useState<PaymentMethodValue>('cash');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (status !== 'signed_in') {
    return <Screen title="Request now"><Text style={{ color: colors.text, fontSize: fontSizes.body }}>Sign in to send a request.</Text><Button label="Sign in" onPress={() => router.replace('/sign-in')} /></Screen>;
  }

  const submit = async () => {
    if (!apis || busy) return;
    setError(null);
    if (!categoryId) { setError('Choose a service'); return; }
    const budgetMinor = budget.trim() === '' ? null : bahtToMinor(budget);
    if (budget.trim() !== '' && budgetMinor === null) { setError('Enter the budget in baht, for example 500'); return; }
    setBusy(true);
    const here = await currentPosition().catch(() => null);
    if (!here) { setBusy(false); setError('Turn on location so providers know which area you are in'); return; }
    const r = await apis.requests.createRequest({ categoryId, note, budgetMinor, paymentMethod: payment, location: here });
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    router.replace({ pathname: '/request/[id]', params: { id: r.data } });
  };

  return (
    <Screen title="Request now" scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        Nearby providers can answer for {REQUEST_EXPIRY_MINUTES} minutes. They only see the area you are in, not your exact spot, until you choose one.
      </Text>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>What do you need?</Text>
      {instant.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No service can be requested right now.</Text> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {instant.map((c) => <Button key={c.id} label={c.name} variant={c.id === categoryId ? 'primary' : 'secondary'} onPress={() => setCategoryId(c.id)} />)}
      </View>
      <TextField label="Details" value={note} onChangeText={setNote} maxLength={500} placeholder="For example: the kitchen tap is leaking" />
      <TextField label="Budget in baht (optional)" value={budget} onChangeText={setBudget} keyboardType="decimal-pad" placeholder="500" />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Pay with</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {paymentMethods.map((m) => <Button key={m} label={paymentLabel[m]} variant={m === payment ? 'primary' : 'secondary'} onPress={() => setPayment(m)} />)}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label={busy ? 'Sending…' : 'Send request'} onPress={() => { void submit(); }} disabled={busy || instant.length === 0} />
    </Screen>
  );
}
