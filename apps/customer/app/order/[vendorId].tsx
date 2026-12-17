import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Image, Modal, Share, Text, View } from 'react-native';
import { useLocale, useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import {
  bookableStarts, bookingDurationMinutes, formatMoney, formatDay, formatLocalTime, paymentLabel, upcomingDays, utcOffsetMinutes,
  localMidnightMs, fulfilLabel, fulfilments, isUuid, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange,
  customerAppShopUrl, pickDisclaimer, readableOn, noFavouriteAlerts, type FavouriteAlerts, type ShopPublicInfo,
} from '@lelelolo/types';
import { BottomSheet, Button, Card, Chip, PictureCard, PriceTag, Screen, TextField, ToggleSwitch, TranslatedText } from '@lelelolo/ui';
import type { BookingInfo } from '@lelelolo/supabase';
import { analytics } from '../../src/state/analytics';
import { useApis, useAuth } from '../../src/state/session';
import { usePreferredPayment } from '../../src/state/usePreferredPayment';
import { useEnabledPaymentMethods } from '../../src/state/useEnabledPaymentMethods';
import { useSearchCenter } from '../../src/state/useSearchCenter';
import { VendorReviews } from '../../src/components/VendorReviews';

const DAYS_AHEAD = 7;

/** Shops whose visit was already counted since the app was opened, so reopening the screen does not count again. */
const countedThisSession = new Set<string>();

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
  const [optionsOpen, setOptionsOpen] = useState(false);
  const [popular, setPopular] = useState<ReadonlySet<string>>(new Set());
  /** Picture cards only for popular services that have a picture; without pictures the plain tag on the list is enough. */
  const popularCards = useMemo(() => (offers ?? []).filter((o) => popular.has(o.id) && o.photoPath !== null).slice(0, 4), [offers, popular]);
  const [alerts, setAlerts] = useState<FavouriteAlerts>(noFavouriteAlerts);
  const [info, setInfo] = useState<BookingInfo | null>(null);
  const [busy, setBusy] = useState<TimeRange[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [qty, setQty] = useState<Record<string, number>>({});
  const [scheduled, setScheduled] = useState(true);
  const [dayIndex, setDayIndex] = useState(0);
  const [startMs, setStartMs] = useState<number | null>(null);
  const { locale } = useLocale();
  const [publicInfo, setPublicInfo] = useState<ShopPublicInfo | null>(null);
  const [themeColor, setThemeColor] = useState<string | null>(null);
  const [payment, setPayment] = usePreferredPayment();
  const enabledPayments = useEnabledPaymentMethods();
  const paymentChoice = enabledPayments.includes(payment) ? payment : enabledPayments[0] ?? payment;
  const [shareLocation, setShareLocation] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nowMs] = useState(() => Date.now());

  const live = apis !== null && isUuid(vendorId);

  useEffect(() => {
    if (!apis || !isUuid(vendorId)) return;
    let alive = true;
    (async () => {
      const [o, b, s, f, pi] = await Promise.all([apis.shopFront.listOffers(vendorId), apis.orders.getBookingInfo(vendorId), apis.shopFront.listSections(vendorId), apis.shopFront.listFavourites(), apis.shopFront.publicInfo(vendorId)]);
      if (!alive) return;
      if (pi.ok) setPublicInfo(pi.data);
      void apis.earnings.shopTheme(vendorId).then((c) => { if (alive) setThemeColor(c); });
      if (!countedThisSession.has(vendorId)) { countedThisSession.add(vendorId); void apis.earnings.recordVisit(vendorId); }
      if (s.ok) setSections(s.data);
      void apis.shopFront.popularOffers(vendorId).then((r) => { if (alive && r.ok) setPopular(new Set(r.data)); });
      if (f.ok) { const mine = f.data.find((x) => x.vendorId === vendorId); setFollowing(!!mine); setAlerts(mine?.alerts ?? noFavouriteAlerts); }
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
  const total = chosen.reduce((sum, o) => sum + o.payMinor * (qty[o.id] ?? 0), 0);
  const day = days[dayIndex];
  const starts = useMemo(
    () => (info && day && durationMinutes > 0 ? bookableStarts({ schedule: info.schedule, day, utcOffsetMinutes: offset, durationMinutes, busy, nowMs }) : []),
    [info, day, durationMinutes, busy, nowMs, offset],
  );
  const startStillValid = startMs !== null && starts.includes(startMs);

  const setQuantity = (id: string, next: number) => { setQty((q) => ({ ...q, [id]: Math.max(0, Math.min(99, next)) })); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!scheduled || startStillValid) && !placing;

  const follow = async (on: boolean) => {
    if (!apis || !isUuid(vendorId)) return;
    const r = await apis.shopFront.setFavourite(vendorId, on, false);
    if (r.ok) { setFollowing(on); setAlerts(noFavouriteAlerts); } else setError(r.message);
  };
  const changeAlerts = async (next: FavouriteAlerts) => {
    if (!apis || !isUuid(vendorId)) return;
    const r = await apis.shopFront.setFavouriteAlerts(vendorId, next);
    if (r.ok) setAlerts(next); else setError(r.message);
  };

  const shareShop = async () => {
    if (!isUuid(vendorId)) return;
    try { await Share.share({ message: customerAppShopUrl(vendorId) }); } catch { setError(t('err.generic')); }
  };

  const place = async () => {
    if (!apis || !isUuid(vendorId)) return;
    setPlacing(true); setError(null);
    const r = await apis.orders.placeOrder({
      vendorId,
      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: scheduled ? startMs : null,
      paymentMethod: paymentChoice,
      fulfilment,
      coupon: coupon.trim() === '' ? null : coupon.trim(),
      location: shareLocation && source === 'gps' ? center : null,
    });
    setPlacing(false);
    if (r.ok) { analytics.track('order_placed', { app: 'customer' }); router.replace({ pathname: '/orders/[id]', params: { id: r.data } }); }
    else setError(r.message);
  };

  if (!isUuid(vendorId)) {
    return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('c.place.sample')}</Text></Screen>;
  }
  if (status === 'unconfigured') {
    return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('c.place.unconfigured')}</Text></Screen>;
  }
  if (status === 'signed_out') {
    return <Screen><Text style={{ ...nativeText.body }}>{t('c.place.signInToOrder')}</Text><Button label={t('common.signIn')} onPress={() => router.push('/sign-in')} /></Screen>;
  }

  const heading = (t: string) => <Text style={{ ...nativeText.h2, marginTop: spacing.md }}>{t}</Text>;

  return (
    <Screen title={t('c.place.title', { name: info?.shopName ?? name ?? t('c.place.providerFallback') })} scroll>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{loadError}</Text> : null}
      {themeColor ? (
        <View accessibilityRole="header" style={{ backgroundColor: themeColor, padding: spacing.md, borderRadius: radius.md }}>
          <TranslatedText style={{ ...nativeText.h2, color: readableOn(themeColor) }} text={info?.shopName ?? name ?? ''} />
        </View>
      ) : null}
      {apis && publicInfo?.bannerPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(publicInfo.bannerPath) }} style={{ width: '100%', height: sizes.promoCard, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
      {apis && publicInfo && (publicInfo.logoPath || publicInfo.verified || publicInfo.founding) ? (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
          {publicInfo.logoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(publicInfo.logoPath) }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} /> : null}
          {publicInfo.verified ? <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{t('shop.verifiedBadge')}</Text> : null}
          {publicInfo.founding ? <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{t('shop.foundingBadge')}</Text> : null}
        </View>
      ) : null}
      {publicInfo && pickDisclaimer(locale, publicInfo.disclaimerEn, publicInfo.disclaimerTh) ? (
        <Card><Text style={{ ...nativeText.caption }}>{pickDisclaimer(locale, publicInfo.disclaimerEn, publicInfo.disclaimerTh)}</Text></Card>
      ) : null}
      {offers === null && !loadError ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {offers && offers.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.noServices')}</Text> : null}

      {offers && status === 'signed_in' ? (
        <>
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <Chip label={t('shop.share')} selected={false} onPress={() => { void shareShop(); }} />
            <Chip label={t('shop.more')} selected={optionsOpen} onPress={() => setOptionsOpen(true)} />
          </View>
          {following ? <ToggleSwitch label={t('shop.favourite.notify')} value={alerts.online} onValueChange={(v) => { void changeAlerts({ ...alerts, online: v }); }} /> : null}
          {following ? <ToggleSwitch label={t('shop.favourite.offer')} value={alerts.offer} onValueChange={(v) => { void changeAlerts({ ...alerts, offer: v }); }} /> : null}
          {following ? <ToggleSwitch label={t('shop.favourite.coupon')} value={alerts.coupon} onValueChange={(v) => { void changeAlerts({ ...alerts, coupon: v }); }} /> : null}
        </>
      ) : null}

      {apis && popularCards.length > 0 ? (
        <>
          {heading(t('shop.mostPopular'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />
            ))}
          </View>
        </>
      ) : null}

      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}
      {shown.map((o, i) => (
        <Card key={o.id}>
          {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
          {sections.find((s) => s.id === o.sectionId) && (i === 0 || shown[i - 1]?.sectionId !== o.sectionId) ? <Text style={{ ...nativeText.caption }}>{sections.find((s) => s.id === o.sectionId)?.title}</Text> : null}
          {popular.has(o.id) ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t('shop.mostPopular')}</Text> : null}
          <TranslatedText style={{ ...nativeText.h2 }} text={o.title} />
          {o.soldOut ? <Text style={{ ...nativeText.error }}>{t('shop.soldOut')}</Text> : o.stock !== null && o.stock <= 5 ? <Text style={{ ...nativeText.caption, color: colors.warning }}>{t('shop.left', { n: o.stock })}</Text> : null}
          <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })}</Text>
          {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor)} percent={o.discountPercent} /> : null}
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
            <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
            <Text accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })} style={{ ...nativeText.h2, minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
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
                {days.map((d, i) => <Chip key={`${d.year}-${d.month}-${d.day}`} label={formatDay(d)} selected={i === dayIndex} onPress={() => { setDayIndex(i); setStartMs(null); }} />)}
              </View>
              <Text style={{ ...nativeText.caption }}>{t('c.place.takesAbout', { minutes: durationMinutes })}</Text>
              {starts.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.noFreeTimes')}</Text> : null}
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {starts.map((s) => <Chip key={s} label={formatLocalTime(s, offset)} selected={s === startMs} onPress={() => setStartMs(s)} />)}
              </View>
            </>
          ) : <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.noTimeBooked')}</Text>}

          {heading(t('shop.fulfil.title'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {fulfilments.map((f) => <Chip key={f} label={fulfilLabel[f]} selected={f === fulfilment} onPress={() => setFulfilment(f)} />)}
          </View>
          <TextField label={t('shop.coupon')} value={coupon} onChangeText={setCoupon} maxLength={16} />

          {heading(t('c.place.payment'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {enabledPayments.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === paymentChoice} onPress={() => setPayment(m)} />)}
          </View>

          {heading(t('c.place.location'))}
          <ToggleSwitch label={t('c.place.shareLocation')} value={shareLocation && source === 'gps'} onValueChange={setShareLocation} disabled={source !== 'gps'} />
          <Text style={{ ...nativeText.caption }}>
            {source === 'gps' ? t('c.place.roughArea') : t('c.place.locationOff')}
          </Text>

          <Card>
            <Text style={{ ...nativeText.h1 }}>{t('order.total', { amount: formatMoney(total) })}</Text>
            <Text style={{ ...nativeText.caption }}>{t('c.place.priceLocked')}</Text>
          </Card>
        </>
      ) : null}

      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={placing ? t('c.place.placing') : t('c.place.placeOrder')} onPress={place} disabled={!canPlace} />
      <VendorReviews vendorId={vendorId} />
      <Modal visible={optionsOpen} transparent animationType="slide" onRequestClose={() => setOptionsOpen(false)}>
        <BottomSheet title={t('shop.options')} closeLabel={t('common.cancel')} onClose={() => setOptionsOpen(false)}>
          <View style={{ padding: spacing.lg, gap: spacing.md }}>
            <Button label={t('shop.shareOthers')} variant="secondary" onPress={() => { void shareShop(); }} />
            {status === 'signed_in' ? <ToggleSwitch label={t('shop.favourite')} value={following} onValueChange={(v) => { void follow(v); }} /> : null}
          </View>
        </BottomSheet>
      </Modal>
    </Screen>
  );
}
