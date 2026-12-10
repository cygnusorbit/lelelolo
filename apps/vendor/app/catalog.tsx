import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { paymentMethods, serviceLocations, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { bahtToMinor, minorToBaht, OfferDraftSchema } from '@lelelolo/vendor-core';
import { useVendor } from '../src/state/VendorProvider';

const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = {
  at_customer: 'I come to you', at_vendor: 'You come to me', either: 'Either', vendor_delivers: 'I deliver', online: 'Online',
};
const PAYMENT_LABEL: Readonly<Record<PaymentMethodValue, string>> = { cash: 'Cash', bank_transfer: 'Bank transfer', promptpay: 'PromptPay QR' };

export default function Catalog() {
  const { state, dispatch } = useVendor();
  const [title, setTitle] = useState('');
  const [price, setPrice] = useState('');
  const [duration, setDuration] = useState('');
  const [isFrom, setIsFrom] = useState(false);
  const [location, setLocation] = useState<ServiceLocationValue>('at_customer');
  const [payments, setPayments] = useState<PaymentMethodValue[]>(['cash']);
  const [error, setError] = useState<string | null>(null);

  const add = () => {
    const priceMinor = bahtToMinor(price);
    if (priceMinor === null) { setError('Enter the price in baht, for example 350'); return; }
    const minutes = duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError('Enter how long it takes in whole minutes, for example 60'); return; }
    const parsed = OfferDraftSchema.safeParse({ title, priceMinor, priceIsFrom: isFrom, durationMinutes: minutes, serviceLocation: location, paymentMethods: payments });
    if (!parsed.success) { setError(parsed.error.issues[0]?.message ?? 'Check the details'); return; }
    dispatch({ type: 'add_offer', offer: parsed.data });
    setTitle(''); setPrice(''); setDuration(''); setIsFrom(false); setError(null);
  };

  return (
    <Screen title="Services and products" scroll>
      {state.offers.map((o, i) => (
        <View key={`${o.title}-${i}`} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{o.priceIsFrom ? 'from ' : ''}฿{minorToBaht(o.priceMinor)}{o.durationMinutes ? ` · ${o.durationMinutes} min` : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>
          <ToggleSwitch label={o.active ? 'Shown to customers' : 'Hidden'} value={o.active} onValueChange={() => dispatch({ type: 'toggle_offer', index: i })} />
          <Button label="Remove" variant="secondary" onPress={() => dispatch({ type: 'remove_offer', index: i })} />
        </View>
      ))}

      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', marginTop: spacing.lg }}>Add a service or product</Text>
      <TextField label="Title" value={title} onChangeText={setTitle} maxLength={120} />
      <TextField label="Price in baht" value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField label="How long it takes, in minutes (optional)" value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />
      <ToggleSwitch label="Price is a starting price (from)" value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Where it happens</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {serviceLocations.map((l) => <Button key={l} label={LOCATION_LABEL[l]} variant={l === location ? 'primary' : 'secondary'} onPress={() => setLocation(l)} />)}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>How customers can pay</Text>
      {paymentMethods.map((m) => (
        <ToggleSwitch key={m} label={PAYMENT_LABEL[m]} value={payments.includes(m)} onValueChange={(on) => setPayments((p) => (on ? [...p, m] : p.filter((x) => x !== m)))} />
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label="Add" onPress={add} />
    </Screen>
  );
}
