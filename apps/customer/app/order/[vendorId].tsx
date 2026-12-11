import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { z } from 'zod';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  bookableStarts, bookingDurationMinutes, formatBaht, formatDay, formatLocalTime, paymentLabel, paymentMethods, upcomingDays, utcOffsetMinutes,
  localMidnightMs, fulfilLabel, fulfilments, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange, type PaymentMethodValue,
} from '@lelelolo/types';
import { Button, Card, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import type { BookingInfo } from '@lelelolo/supabase';
import { useApis, useAuth } from '../../src/state/session';
import { useSearchCenter } from '../../src/state/useSearchCenter';
import { VendorReviews } from '../../src/components/VendorReviews';

const DAYS_AHEAD = 7;
const isUuid = (v: string | undefined): v is string => z.string().uuid().safeParse(v).success;

export default function OrderScreen() {
  const { vendorId, name } = useLocalSearchParams<{ vendorId: string; name?: string }>();
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const apis = useApis();
  const { center, source } = useSearchCenter();

  const [offers, setOffers] = useState<OfferFront[] | null>(null);
  const [sections, setSections] = useState<SectionView[]>([]);
  const [fulfilment, setFulfilment] = useState<Fulfilment>('at_my_place');
  const [coupon, setCoupon] = useState('');
  const [following, setFollowing] = useState(false);
  const [notifyOpen, setNotifyOpen] = useState(false);
  const [info, setInfo] = useState<BookingInfo | null>(null);
  const [busy, setBusy] = useState<TimeRange[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [qty, setQty] = useState<Record<string, number>>({});
  const [scheduled, setScheduled] = useState(true);
  const [dayIndex, setDayIndex] = useState(0);
  const [startMs, setStartMs] = useState<number | null>(null);
  const [payment, setPayment] = useState<PaymentMethodValue>('cash');
  const [shareLocation, setShareLocation] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nowMs] = useState(() => Date.now());

  const live = apis !== null && isUuid(vendorId);

  useEffect(() => {
    if (!apis || !isUuid(vendorId)) return;
    let alive = true;
    (async () => {
      const [o, b, s, f] = await Promise.all([apis.shopFront.listOffers(vendorId), apis.orders.getBookingInfo(vendorId), apis.shopFront.listSections(vendorId), apis.shopFront.listFavourites()]);
      if (!alive) return;
      if (s.ok) setSections(s.data);
      if (f.ok) { const mine = f.data.find((x) => x.vendorId === vendorId); setFollowing(!!mine); setNotifyOpen(mine?.notify ?? false); }
      if (!o.ok) { setLoadError(o.message); return; }
      if (!b.ok) { setLoadError(b.message); return; }
      setOffers(o.data); setInfo(b.data);
      const days = upcomingDays(nowMs, utcOffsetMinutes(b.data.timeZone, nowMs), DAYS_AHEAD);
      const first = days[0];
      if (!first) return;
      const offset = utcOffsetMinutes(b.data.timeZone, nowMs);
      const from = localMidnightMs(first, offset);
      const busyResult = await apis.orders.busySlots(vendorId, from, from + DAYS_AHEAD * 86_400_000);
      if (alive && busyResult.ok) setBusy(busyResult.data);
    })().catch(() => { if (alive) setLoadError(t('err.generic')); });
    return () => { alive = false; };
  }, [apis, vendorId, nowMs, t]);

  const offset = info ? utcOffsetMinutes(info.timeZone, nowMs) : 0;
  const days = useMemo(() => upcomingDays(nowMs, offset, DAYS_AHEAD), [nowMs, offset]);
  const shown = useMemo(() => sortBySection(offers ?? [], sections), [offers, sections]);
  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);
  const durationMinutes = bookingDurationMinutes(chosen.map((o) => ({ durationMinutes: o.durationMinutes, quantity: qty[o.id] ?? 0 })));
  const total = chosen.reduce((sum, o) => sum + o.priceMinor * (qty[o.id] ?? 0), 0);
  const day = days[dayIndex];
  const starts = useMemo(
    () => (info && day && durationMinutes > 0 ? bookableStarts({ schedule: info.schedule, day, utcOffsetMinutes: offset, durationMinutes, busy, nowMs }) : []),
    [info, day, durationMinutes, busy, nowMs, offset],
  );
  const startStillValid = startMs !== null && starts.includes(startMs);

  const setQuantity = (id: string, next: number) => { setQty((q) => ({ ...q, [id]: Math.max(0, Math.min(99, next)) })); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!scheduled || startStillValid) && !placing;

  const follow = async (on: boolean, notify: boolean) => {
    if (!apis || !isUuid(vendorId)) return;
    const r = await apis.shopFront.setFavourite(vendorId, on, notify);
    if (r.ok) { setFollowing(on); setNotifyOpen(on && notify); } else setError(r.message);
  };

  const place = async () => {
    if (!apis || !isUuid(vendorId)) return;
    setPlacing(true); setError(null);
    const r = await apis.orders.placeOrder({
      vendorId,
      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: scheduled ? startMs : null,
      paymentMethod: payment,
      fulfilment,
      coupon: coupon.trim() === '' ? null : coupon.trim(),
      location: shareLocation && source === 'gps' ? center : null,
    });
    setPlacing(false);
    if (r.ok) router.replace({ pathname: '/orders/[id]', params: { id: r.data } });
    else setError(r.message);
  };

  if (!isUuid(vendorId)) {
    return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.sample')}</Text></Screen>;
  }
  if (status === 'unconfigured') {
    return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.unconfigured')}</Text></Screen>;
  }
  if (status === 'signed_out') {
    return <Screen><Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('c.place.signInToOrder')}</Text><Button label={t('common.signIn')} onPress={() => router.push('/sign-in')} /></Screen>;
  }

  const heading = (t: string) => <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', marginTop: spacing.md }}>{t}</Text>;

  return (
    <Screen title={t('c.place.title', { name: info?.shopName ?? name ?? t('c.place.providerFallback') })} scroll>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{loadError}</Text> : null}
      {offers === null && !loadError ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      {offers && offers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.noServices')}</Text> : null}

      {offers && status === 'signed_in' ? (
        <>
          <ToggleSwitch label={t('shop.favourite')} value={following} onValueChange={(v) => { void follow(v, false); }} />
          {following ? <ToggleSwitch label={t('shop.favourite.notify')} value={notifyOpen} onValueChange={(v) => { void follow(true, v); }} /> : null}
        </>
      ) : null}

      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}
      {shown.map((o, i) => (
        <Card key={o.id}>
          {sections.find((s) => s.id === o.sectionId) && (i === 0 || shown[i - 1]?.sectionId !== o.sectionId) ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{sections.find((s) => s.id === o.sectionId)?.title}</Text> : null}
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          {o.soldOut ? <Text style={{ color: colors.danger, fontSize: fontSizes.body }}>{t('shop.soldOut')}</Text> : o.stock !== null && o.stock <= 5 ? <Text style={{ color: colors.warning, fontSize: fontSizes.caption }}>{t('shop.left', { n: o.stock })}</Text> : null}
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.priceDuration', { price: formatBaht(o.priceMinor), minutes: o.durationMinutes ?? 60 })}</Text>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
            <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
            <Text accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })} style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
            <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" disabled={o.soldOut} onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} /></View>
          </View>
        </Card>
      ))}

      {chosen.length > 0 ? (
        <>
          {heading(t('c.place.when'))}
          <ToggleSwitch label={t('c.place.bookSlot')} value={scheduled} onValueChange={(v) => { setScheduled(v); setStartMs(null); }} />
          {scheduled ? (
            <>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {days.map((d, i) => <Button key={`${d.year}-${d.month}-${d.day}`} label={formatDay(d)} variant={i === dayIndex ? 'primary' : 'secondary'} onPress={() => { setDayIndex(i); setStartMs(null); }} />)}
              </View>
              <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('c.place.takesAbout', { minutes: durationMinutes })}</Text>
              {starts.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.noFreeTimes')}</Text> : null}
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {starts.map((s) => <Button key={s} label={formatLocalTime(s, offset)} variant={s === startMs ? 'primary' : 'secondary'} onPress={() => setStartMs(s)} />)}
              </View>
            </>
          ) : <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.place.noTimeBooked')}</Text>}

          {heading(t('shop.fulfil.title'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {fulfilments.map((f) => <Button key={f} label={fulfilLabel[f]} variant={f === fulfilment ? 'primary' : 'secondary'} onPress={() => setFulfilment(f)} />)}
          </View>
          <TextField label={t('shop.coupon')} value={coupon} onChangeText={setCoupon} maxLength={16} />

          {heading(t('c.place.payment'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {paymentMethods.map((m) => <Button key={m} label={paymentLabel[m]} variant={m === payment ? 'primary' : 'secondary'} onPress={() => setPayment(m)} />)}
          </View>

          {heading(t('c.place.location'))}
          <ToggleSwitch label={t('c.place.shareLocation')} value={shareLocation && source === 'gps'} onValueChange={setShareLocation} disabled={source !== 'gps'} />
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
            {source === 'gps' ? t('c.place.roughArea') : t('c.place.locationOff')}
          </Text>

          <Card>
            <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{t('order.total', { amount: formatBaht(total) })}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('c.place.priceLocked')}</Text>
          </Card>
        </>
      ) : null}

      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label={placing ? t('c.place.placing') : t('c.place.placeOrder')} onPress={place} disabled={!canPlace} />
      <VendorReviews vendorId={vendorId} />
    </Screen>
  );
}
