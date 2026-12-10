import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { z } from 'zod';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  bookableStarts, bookingDurationMinutes, formatBaht, formatDay, formatLocalTime, paymentLabel, paymentMethods, upcomingDays, utcOffsetMinutes,
  localMidnightMs, type TimeRange, type PaymentMethodValue,
} from '@lelelolo/types';
import { Button, Card, Screen, ToggleSwitch } from '@lelelolo/ui';
import type { BookingInfo, OfferView } from '@lelelolo/supabase';
import { useApis, useAuth } from '../../src/state/session';
import { useSearchCenter } from '../../src/state/useSearchCenter';

const DAYS_AHEAD = 7;
const isUuid = (v: string | undefined): v is string => z.string().uuid().safeParse(v).success;

export default function OrderScreen() {
  const { vendorId, name } = useLocalSearchParams<{ vendorId: string; name?: string }>();
  const router = useRouter();
  const { status } = useAuth();
  const apis = useApis();
  const { center, source } = useSearchCenter();

  const [offers, setOffers] = useState<OfferView[] | null>(null);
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
      const [o, b] = await Promise.all([apis.orders.listOffers(vendorId), apis.orders.getBookingInfo(vendorId)]);
      if (!alive) return;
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
    })().catch(() => { if (alive) setLoadError('Something went wrong. Please try again'); });
    return () => { alive = false; };
  }, [apis, vendorId, nowMs]);

  const offset = info ? utcOffsetMinutes(info.timeZone, nowMs) : 0;
  const days = useMemo(() => upcomingDays(nowMs, offset, DAYS_AHEAD), [nowMs, offset]);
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

  const place = async () => {
    if (!apis || !isUuid(vendorId)) return;
    setPlacing(true); setError(null);
    const r = await apis.orders.placeOrder({
      vendorId,
      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: scheduled ? startMs : null,
      paymentMethod: payment,
      location: shareLocation && source === 'gps' ? center : null,
    });
    setPlacing(false);
    if (r.ok) router.replace({ pathname: '/orders/[id]', params: { id: r.data } });
    else setError(r.message);
  };

  if (!isUuid(vendorId)) {
    return <Screen title="Order"><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>This is a sample provider, so it cannot take orders. Real providers appear once the app is connected to Supabase (see readme.txt).</Text></Screen>;
  }
  if (status === 'unconfigured') {
    return <Screen title="Order"><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so orders cannot be placed. See readme.txt to connect.</Text></Screen>;
  }
  if (status === 'signed_out') {
    return <Screen title="Order"><Text style={{ color: colors.text, fontSize: fontSizes.body }}>Sign in to place an order.</Text><Button label="Sign in" onPress={() => router.push('/sign-in')} /></Screen>;
  }

  const heading = (t: string) => <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', marginTop: spacing.md }}>{t}</Text>;

  return (
    <Screen title={`Order from ${info?.shopName ?? name ?? 'provider'}`} scroll>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{loadError}</Text> : null}
      {offers === null && !loadError ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Loading…</Text> : null}
      {offers && offers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>This provider has not listed any services yet.</Text> : null}

      {offers && offers.length > 0 ? heading('Choose services') : null}
      {(offers ?? []).map((o) => (
        <Card key={o.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{formatBaht(o.priceMinor)} · {o.durationMinutes ?? 60} min</Text>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
            <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
            <Text accessibilityLabel={`Quantity ${qty[o.id] ?? 0}`} style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700', minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
            <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} /></View>
          </View>
        </Card>
      ))}

      {chosen.length > 0 ? (
        <>
          {heading('When')}
          <ToggleSwitch label="Book a time slot" value={scheduled} onValueChange={(v) => { setScheduled(v); setStartMs(null); }} />
          {scheduled ? (
            <>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {days.map((d, i) => <Button key={`${d.year}-${d.month}-${d.day}`} label={formatDay(d)} variant={i === dayIndex ? 'primary' : 'secondary'} onPress={() => { setDayIndex(i); setStartMs(null); }} />)}
              </View>
              <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>This job takes about {durationMinutes} minutes</Text>
              {starts.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No free times on this day. Try another day.</Text> : null}
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {starts.map((s) => <Button key={s} label={formatLocalTime(s, offset)} variant={s === startMs ? 'primary' : 'secondary'} onPress={() => setStartMs(s)} />)}
              </View>
            </>
          ) : <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No time is booked. Agree a time with the provider in chat.</Text>}

          {heading('Payment')}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {paymentMethods.map((m) => <Button key={m} label={paymentLabel[m]} variant={m === payment ? 'primary' : 'secondary'} onPress={() => setPayment(m)} />)}
          </View>

          {heading('Location')}
          <ToggleSwitch label="Share my location with this order" value={shareLocation && source === 'gps'} onValueChange={setShareLocation} disabled={source !== 'gps'} />
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
            {source === 'gps' ? 'The provider sees only your rough area until they accept.' : 'Location is off. You can agree an address in chat.'}
          </Text>

          <Card>
            <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>Total {formatBaht(total)}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>The price is locked when you order. Extra charges need your approval.</Text>
          </Card>
        </>
      ) : null}

      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <Button label={placing ? 'Placing order…' : 'Place order'} onPress={place} disabled={!canPlace} />
    </Screen>
  );
}
