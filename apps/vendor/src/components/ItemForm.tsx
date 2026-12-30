import { useState } from 'react';
import { Text, View } from 'react-native';
import { labelMap, messageText, useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { discountProblem, isCalendarDay, minorToPlain, paymentLabel, paymentMethods, readGroupDrafts, toGroupDrafts, type GroupDraft, type ItemType, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';
import { currencyLabel, formatMoney, locationsFor, needsNewPrice, OfferDraftSchema, parseMoney, type OfferDraft } from '@lelelolo/vendor-core';
import { useEnabledPaymentMethods } from '../state/useEnabledPaymentMethods';
import { OptionsEditor } from './OptionsEditor';

export const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = labelMap({
  at_customer: 'vc.loc.at_customer', at_vendor: 'vc.loc.at_vendor', either: 'vc.loc.either', vendor_delivers: 'vc.loc.vendor_delivers', online: 'vc.loc.online',
});

type Props = {
  type: ItemType;
  /** The item being edited; without it the form adds a new one. */
  item?: OfferDraft;
  /** The shop's currency; null while it is not known (then the Country's). */
  currency: string | null;
  busy: boolean;
  /** Resolves to an error message, or null when it was saved. */
  onSave: (draft: OfferDraft) => Promise<string | null>;
  onCancel?: () => void;
};

/** Add or edit one service or product. A service has a duration, a product has stock. */
export const ItemForm = ({ type, item, currency, busy, onSave, onCancel }: Props) => {
  const t = useT();
  const enabledPayments = useEnabledPaymentMethods();
  const isProduct = type === 'product';
  const [title, setTitle] = useState(item?.title ?? '');
  const stale = item !== undefined && needsNewPrice(item, currency); // typed in another currency: never offered as the new price
  const [price, setPrice] = useState(item && !stale ? minorToPlain(item.priceMinor, currency) : '');
  const [discount, setDiscount] = useState(!stale && item?.discountPriceMinor != null ? minorToPlain(item.discountPriceMinor, currency) : '');
  const [discountEnds, setDiscountEnds] = useState(item?.discountEndsOn ?? '');
  const [duration, setDuration] = useState(item?.durationMinutes ? String(item.durationMinutes) : '');
  const [stock, setStock] = useState(item?.stock != null ? String(item.stock) : '');
  const [isFrom, setIsFrom] = useState(item?.priceIsFrom ?? false);
  const [location, setLocation] = useState<ServiceLocationValue>(item?.serviceLocation ?? locationsFor[type][0] ?? 'either');
  const [payments, setPayments] = useState<PaymentMethodValue[]>(item?.paymentMethods ?? ['cash']);
  const [options, setOptions] = useState<GroupDraft[]>(() => toGroupDrafts(item?.options ?? [], currency, !stale));
  const [error, setError] = useState<string | null>(null);

  // An older service may still use a place that new services no longer offer, or have a stock count: keep both editable.
  const places = locationsFor[type].includes(location) ? locationsFor[type] : [...locationsFor[type], location];
  const showStock = isProduct || item?.stock != null;

  const save = async () => {
    const priceMinor = parseMoney(price, currency);
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const discountMinor = discount.trim() === '' ? null : parseMoney(discount, currency);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
    const belowProblem = discountProblem(priceMinor, discountMinor);
    if (belowProblem) { setError(belowProblem); return; }
    if (discountEnds.trim() !== '' && (discountMinor === null || !isCalendarDay(discountEnds.trim()))) { setError(t('vc.discountEnds.bad')); return; }
    const minutes = isProduct || duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError(t('vc.minutesFormat')); return; }
    const count = stock.trim() === '' ? null : Number(stock);
    if (count !== null && (!Number.isInteger(count) || count < 0)) { setError(t('shop.stock.hint')); return; }
    const groups = readGroupDrafts(options, currency);
    if (!groups.ok) { setError(t(groups.problem)); return; }
    const parsed = OfferDraftSchema.safeParse({
      ...item, type, title, priceMinor, currency: currency ?? item?.currency ?? (currencyLabel() || null), discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom,
      ...(stale ? { active: true } : {}), // typing the new price puts the item back on sale
      options: groups.groups, durationMinutes: minutes, stock: count, serviceLocation: location, paymentMethods: payments.filter((m) => enabledPayments.includes(m)),
    });
    if (!parsed.success) { setError(messageText(parsed.error.issues[0]?.message, 'vc.checkDetails')); return; }
    setError(await onSave(parsed.data));
  };

  return (
    <View style={{ gap: spacing.md }}>
      <Text style={{ ...nativeText.h2 }}>{t(item ? (isProduct ? 'vc.editProduct' : 'vc.editService') : isProduct ? 'vc.addProduct' : 'vc.addService')}</Text>
      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      {stale && item ? <Text style={{ ...nativeText.caption }}>{t('vc.needsPrice', { currency: currencyLabel(currency), amount: formatMoney(item.priceMinor, item.currency) })}</Text> : null}
      <TextField kind="money" currency={currency ?? undefined} label={t('vc.price', { currency: currencyLabel(currency) })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField kind="money" currency={currency ?? undefined} label={t('vc.discount', { currency: currencyLabel(currency) })} value={discount} onChangeText={setDiscount} keyboardType="decimal-pad" />
      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType="numbers-and-punctuation" placeholder="2026-12-31" maxLength={10} />
      {isProduct ? null : <TextField kind="integer" label={t('vc.duration')} value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />}
      {showStock ? <TextField kind="integer" label={t('shop.stock')} value={stock} onChangeText={setStock} keyboardType="number-pad" placeholder={t('shop.stock.hint')} maxLength={5} /> : null}
      <ToggleSwitch label={t('vc.isFrom')} value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ ...nativeText.h3 }}>{t(isProduct ? 'vc.howGet' : 'vc.where')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {places.map((l) => <Chip key={l} label={LOCATION_LABEL[l]} selected={l === location} onPress={() => setLocation(l)} />)}
      </View>
      <OptionsEditor groups={options} currency={currency} disabled={busy} onChange={setOptions} />
      <Text style={{ ...nativeText.h3 }}>{t('vc.howPay')}</Text>
      {paymentMethods.filter((m) => enabledPayments.includes(m)).map((m) => (
        <ToggleSwitch key={m} label={paymentLabel[m]} value={payments.includes(m)} onValueChange={(on) => setPayments((p) => (on ? [...p, m] : p.filter((x) => x !== m)))} />
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={item ? t('common.save') : t('vc.add')} disabled={busy} onPress={() => { void save(); }} />
      {onCancel ? <Button label={t('common.cancel')} variant="secondary" disabled={busy} onPress={onCancel} /> : null}
    </View>
  );
};
