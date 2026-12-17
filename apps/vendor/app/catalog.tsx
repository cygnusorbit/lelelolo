import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { labelMap, useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { discountProblem, isCalendarDay, offerPrice, paymentLabel, paymentMethods, serviceLocations, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Card, Chip, PriceTag, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { currencyLabel, formatMoney, parseMoney, minorToMajor, OfferDraftSchema } from '@lelelolo/vendor-core';
import { useApis, useAuth } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';
import { useEnabledPaymentMethods } from '../src/state/useEnabledPaymentMethods';

const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = labelMap({
  at_customer: 'vc.loc.at_customer', at_vendor: 'vc.loc.at_vendor', either: 'vc.loc.either', vendor_delivers: 'vc.loc.vendor_delivers', online: 'vc.loc.online',
});

export default function Catalog() {
  const t = useT();
  const { state, dispatch } = useVendor();
  const enabledPayments = useEnabledPaymentMethods();
  const apis = useApis();
  const { userId } = useAuth();
  const [photoOverride, setPhotoOverride] = useState<Readonly<Record<string, string | null>>>({});
  const [photoError, setPhotoError] = useState<string | null>(null);
  const photoOf = (id: string | undefined, saved: string | null | undefined): string | null => (id && id in photoOverride ? photoOverride[id] ?? null : saved ?? null);

  const changePhoto = async (offerId: string) => {
    if (!apis || !userId) return;
    setPhotoError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setPhotoError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [4, 3], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    const r = await apis.shopFront.uploadOfferPhoto(userId, offerId, uri);
    if (r.ok) setPhotoOverride((m) => ({ ...m, [offerId]: r.data })); else setPhotoError(r.message);
  };
  const removePhoto = async (offerId: string) => {
    if (!apis) return;
    setPhotoError(null);
    const r = await apis.shopFront.clearOfferPhoto(offerId);
    if (r.ok) setPhotoOverride((m) => ({ ...m, [offerId]: null })); else setPhotoError(r.message);
  };
  const [title, setTitle] = useState('');
  const [price, setPrice] = useState('');
  const [discount, setDiscount] = useState('');
  const [discountEnds, setDiscountEnds] = useState('');
  const [duration, setDuration] = useState('');
  const [isFrom, setIsFrom] = useState(false);
  const [location, setLocation] = useState<ServiceLocationValue>('at_customer');
  const [payments, setPayments] = useState<PaymentMethodValue[]>(['cash']);
  const [error, setError] = useState<string | null>(null);

  const add = () => {
    const priceMinor = parseMoney(price);
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const discountMinor = discount.trim() === '' ? null : parseMoney(discount);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
    const belowProblem = discountProblem(priceMinor, discountMinor);
    if (belowProblem) { setError(belowProblem); return; }
    if (discountEnds.trim() !== '' && (discountMinor === null || !isCalendarDay(discountEnds.trim()))) { setError(t('vc.discountEnds.bad')); return; }
    const minutes = duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError(t('vc.minutesFormat')); return; }
    const parsed = OfferDraftSchema.safeParse({ title, priceMinor, discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom, durationMinutes: minutes, serviceLocation: location, paymentMethods: payments.filter((m) => enabledPayments.includes(m)) });
    if (!parsed.success) { setError(parsed.error.issues[0]?.message ?? t('vc.checkDetails')); return; }
    dispatch({ type: 'add_offer', offer: parsed.data });
    setTitle(''); setPrice(''); setDiscount(''); setDiscountEnds(''); setDuration(''); setIsFrom(false); setError(null);
  };

  return (
    <Screen scroll>
      {photoError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{photoError}</Text> : null}
      {state.offers.map((o, i) => (
        <Card key={`${o.title}-${i}`}>
          {apis && photoOf(o.id, o.photoPath) ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(photoOf(o.id, o.photoPath) ?? '') }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
          <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
          {offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).discounted ? <PriceTag pay={formatMoney(o.discountPriceMinor ?? 0)} normal={formatMoney(o.priceMinor)} percent={offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).percent} /> : null}
          <Text style={{ ...nativeText.bodyMuted }}>{o.priceIsFrom ? t('vc.from') : ''}{offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).discounted ? '' : formatMoney(o.priceMinor)}{o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>
          <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} onValueChange={() => dispatch({ type: 'toggle_offer', index: i })} />
          {o.id ? (
            <>
              <Button label={photoOf(o.id, o.photoPath) ? t('vc.photo.change') : t('vc.photo.add')} variant="secondary" onPress={() => { void changePhoto(o.id ?? ''); }} />
              {photoOf(o.id, o.photoPath) ? <Button label={t('vc.photo.remove')} variant="secondary" onPress={() => { void removePhoto(o.id ?? ''); }} /> : null}
            </>
          ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
          <Button label={t('vc.remove')} variant="secondary" onPress={() => dispatch({ type: 'remove_offer', index: i })} />
        </Card>
      ))}

      <Text style={{ ...nativeText.h2, marginTop: spacing.lg }}>{t('vc.addTitle')}</Text>
      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      <TextField kind="money" label={t('vc.price', { currency: currencyLabel() })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField kind="money" label={t('vc.discount', { currency: currencyLabel() })} value={discount} onChangeText={setDiscount} keyboardType="decimal-pad" />
      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType="numbers-and-punctuation" placeholder="2026-12-31" maxLength={10} />
      <TextField kind="integer" label={t('vc.duration')} value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />
      <ToggleSwitch label={t('vc.isFrom')} value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ ...nativeText.h3 }}>{t('vc.where')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {serviceLocations.map((l) => <Chip key={l} label={LOCATION_LABEL[l]} selected={l === location} onPress={() => setLocation(l)} />)}
      </View>
      <Text style={{ ...nativeText.h3 }}>{t('vc.howPay')}</Text>
      {paymentMethods.filter((m) => enabledPayments.includes(m)).map((m) => (
        <ToggleSwitch key={m} label={paymentLabel[m]} value={payments.includes(m)} onValueChange={(on) => setPayments((p) => (on ? [...p, m] : p.filter((x) => x !== m)))} />
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={t('vc.add')} onPress={add} />
    </Screen>
  );
}
