import { useState } from 'react';
import { Text, View } from 'react-native';
import { labelMap, useT } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { paymentLabel, paymentMethods, serviceLocations, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { bahtToMinor, minorToBaht, OfferDraftSchema } from '@lelelolo/vendor-core';
import { useVendor } from '../src/state/VendorProvider';

const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = labelMap({
  at_customer: 'vc.loc.at_customer', at_vendor: 'vc.loc.at_vendor', either: 'vc.loc.either', vendor_delivers: 'vc.loc.vendor_delivers', online: 'vc.loc.online',
});

export default function Catalog() {
  const t = useT();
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
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const minutes = duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError(t('vc.minutesFormat')); return; }
    const parsed = OfferDraftSchema.safeParse({ title, priceMinor, priceIsFrom: isFrom, durationMinutes: minutes, serviceLocation: location, paymentMethods: payments });
    if (!parsed.success) { setError(parsed.error.issues[0]?.message ?? t('vc.checkDetails')); return; }
    dispatch({ type: 'add_offer', offer: parsed.data });
    setTitle(''); setPrice(''); setDuration(''); setIsFrom(false); setError(null);
  };

  return (
    <Screen scroll>
      {state.offers.map((o, i) => (
        <View key={`${o.title}-${i}`} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{o.priceIsFrom ? t('vc.from') : ''}฿{minorToBaht(o.priceMinor)}{o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>
          <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} onValueChange={() => dispatch({ type: 'toggle_offer', index: i })} />
          <Button label={t('vc.remove')} variant="secondary" onPress={() => dispatch({ type: 'remove_offer', index: i })} />
        </View>
      ))}

      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', marginTop: spacing.lg }}>{t('vc.addTitle')}</Text>
      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      <TextField label={t('vc.priceBaht')} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField label={t('vc.duration')} value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />
      <ToggleSwitch label={t('vc.isFrom')} value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('vc.where')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {serviceLocations.map((l) => <Button key={l} label={LOCATION_LABEL[l]} variant={l === location ? 'primary' : 'secondary'} onPress={() => setLocation(l)} />)}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('vc.howPay')}</Text>
      {paymentMethods.map((m) => (
        <ToggleSwitch key={m} label={paymentLabel[m]} value={payments.includes(m)} onValueChange={(on) => setPayments((p) => (on ? [...p, m] : p.filter((x) => x !== m)))} />
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label={t('vc.add')} onPress={add} />
    </Screen>
  );
}
