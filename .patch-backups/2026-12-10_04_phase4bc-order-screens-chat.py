#!/usr/bin/env python3
"""
Patch 2026-12-10_04_phase4bc-order-screens-chat
Phase 4b + 4c: migration 0004 (profile created on sign-up), Supabase API layer for orders/booking/chat, shared sign-in/chat/order UI, customer ordering + provider order handling screens, Look Around loading real providers, provider offer duration field.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_04_phase4bc-order-screens-chat.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_04_phase4bc-order-screens-chat")

p.replace_once("apps/customer/app/_layout.tsx", r'''import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

export default function RootLayout() {
  return (
    <>
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerShown: false }} />
    </>
  );
}
''', r'''import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '../src/state/session';

export default function RootLayout() {
  return (
    <AuthProvider>
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerShown: true }}>
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="sign-in" options={{ title: 'Sign in' }} />
        <Stack.Screen name="order/[vendorId]" options={{ title: 'Order' }} />
        <Stack.Screen name="orders/index" options={{ title: 'My orders' }} />
        <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
        <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
      </Stack>
    </AuthProvider>
  );
}
''')

p.create("apps/customer/app/chat/[id].tsx", r'''import { useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { useChat } from '../../src/state/session';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { messages, send, error, userId } = useChat(id);
  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} />
    </View>
  );
}
''')

p.replace_once("apps/customer/app/index.tsx", r'''import { useState } from 'react';
import { Modal, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Screen } from '@lelelolo/ui';
import { categories, seedVendors } from '../src/data/seed';
import { useLookAround } from '../src/state/useLookAround';
import { useRememberedView } from '../src/state/useRememberedView';
''', r'''import { useState } from 'react';
import { useRouter } from 'expo-router';
import { Modal, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button, Screen } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { useApis, useAuth } from '../src/state/session';
import { useLookAround } from '../src/state/useLookAround';
import { useRememberedView } from '../src/state/useRememberedView';
''')
p.replace_once("apps/customer/app/index.tsx", r'''  const [mode, setMode] = useRememberedView();
  const { center, source } = useSearchCenter();
  const la = useLookAround(seedVendors, center);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const selected = la.results.find((r) => r.id === selectedId) ?? null;
  const noop = () => { /* Order and Chat arrive in Phase 4 */ };

  return (
    <Screen title="Look Around">
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
        Beta · sample providers{source === 'denied' ? ' · location off, showing central Bangkok' : ''} · {la.results.length} nearby
      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <View style={{ flex: 1, marginHorizontal: -spacing.lg }}>
        {mode === 'map' ? (
          <VendorMap center={center} results={la.results} categories={categories} selectedId={selectedId} onSelect={setSelectedId} onBoundsChange={la.setBounds} />
        ) : (
          <VendorGrid results={la.results} categories={categories} onOrder={noop} onChat={noop} />
        )}
        {mode === 'map' && selected ? (
          <View style={{ position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg }}>
            <VendorCard vendor={selected} categoryName={categories.find((c) => c.id === selected.categoryId)?.name ?? ''} onOrder={noop} onChat={noop} />
          </View>
        ) : null}
''', r'''  const [mode, setMode] = useRememberedView();
  const { center, source } = useSearchCenter();
  const { vendors, categories, source: catalogSource } = useCatalog();
  const la = useLookAround(vendors, center);
  const router = useRouter();
  const { status } = useAuth();
  const apis = useApis();
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const selected = la.results.find((r) => r.id === selectedId) ?? null;
  const [chatError, setChatError] = useState<string | null>(null);
  const goOrder = (id: string) => {
    if (status !== 'signed_in') { router.push('/sign-in'); return; }
    const name = la.results.find((r) => r.id === id)?.name;
    router.push({ pathname: '/order/[vendorId]', params: { vendorId: id, ...(name ? { name } : {}) } });
  };
  const goChat = async (id: string) => {
    setChatError(null);
    if (status !== 'signed_in' || !apis) { router.push('/sign-in'); return; }
    const r = await apis.chat.openConversation(id);
    if (r.ok) router.push({ pathname: '/chat/[id]', params: { id: r.data } });
    else setChatError(r.message);
  };

  return (
    <Screen title="Look Around">
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
        Beta · {catalogSource === 'live' ? 'live providers' : 'sample providers'}{source === 'denied' ? ' · location off, showing central Bangkok' : ''} · {la.results.length} nearby
      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <Button label={status === 'signed_in' ? 'My orders' : 'Sign in'} variant="secondary" onPress={() => router.push(status === 'signed_in' ? '/orders' : '/sign-in')} />
      {chatError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{chatError}</Text> : null}
      <View style={{ flex: 1, marginHorizontal: -spacing.lg }}>
        {mode === 'map' ? (
          <VendorMap center={center} results={la.results} categories={categories} selectedId={selectedId} onSelect={setSelectedId} onBoundsChange={la.setBounds} />
        ) : (
          <VendorGrid results={la.results} categories={categories} onOrder={goOrder} onChat={(id) => { void goChat(id); }} />
        )}
        {mode === 'map' && selected ? (
          <View style={{ position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg }}>
            <VendorCard vendor={selected} categoryName={categories.find((c) => c.id === selected.categoryId)?.name ?? ''} onOrder={() => goOrder(selected.id)} onChat={() => { void goChat(selected.id); }} />
          </View>
        ) : null}
''')

p.create("apps/customer/app/order/[vendorId].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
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
''')

p.create("apps/customer/app/orders/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel } from '@lelelolo/types';
import { Button, OrderDetailView, Screen } from '@lelelolo/ui';
import { useApis, useOrderDetail } from '../../src/state/session';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
  const { order } = detail;

  const decide = async (extraId: string, decision: 'approved' | 'declined') => {
    if (!apis) return;
    const r = await apis.orders.decideExtra(extraId, decision);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const cancel = () => {
    Alert.alert('Cancel this order?', 'This cannot be undone.', [
      { text: 'Keep order', style: 'cancel' },
      { text: 'Cancel order', style: 'destructive', onPress: async () => {
        if (!apis) return;
        const r = await apis.orders.setStatus(order.id, 'cancelled');
        setProblem(r.ok ? null : r.message);
        await reload();
      } },
    ]);
  };

  return (
    <Screen title="Order" scroll>
      <OrderDetailView
        order={order} items={detail.items} extras={detail.extras}
        extraActions={(x) => (
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <View style={{ flex: 1 }}><Button label="Approve" onPress={() => { void decide(x.id, 'approved'); }} /></View>
            <View style={{ flex: 1 }}><Button label="Decline" variant="secondary" onPress={() => { void decide(x.id, 'declined'); }} /></View>
          </View>
        )}
      />
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
      {customerCanCancel(order.status) ? <Button label="Cancel order" variant="secondary" onPress={cancel} /> : null}
    </Screen>
  );
}
''')

p.create("apps/customer/app/orders/index.tsx", r'''import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, OrderListItem, Screen } from '@lelelolo/ui';
import { useAuth, useOrders } from '../../src/state/session';

export default function MyOrders() {
  const router = useRouter();
  const { status } = useAuth();
  const { orders, error, reload, configured } = useOrders();

  return (
    <Screen title="My orders" scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.</Text> : null}
      {configured && status === 'signed_out' ? <Button label="Sign in to see your orders" onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>You have no orders yet.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title="Order" onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
''')

p.create("apps/customer/app/sign-in.tsx", r'''import { useRouter } from 'expo-router';
import { useEffect } from 'react';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/session';

export default function SignIn() {
  const router = useRouter();
  const { status, phoneAuth } = useAuth();
  useEffect(() => {
    if (status === 'signed_in') router.canGoBack() ? router.back() : router.replace('/');
  }, [status, router]);
  return (
    <Screen title="Sign in">
      <PhoneSignIn phoneAuth={phoneAuth} role="customer" />
    </Screen>
  );
}
''')

p.replace_once("apps/customer/package.json", r'''  "dependencies": {
    "@lelelolo/discovery": "*",
    "@lelelolo/tokens": "*",
    "@lelelolo/types": "*",
''', r'''  "dependencies": {
    "@lelelolo/discovery": "*",
    "@lelelolo/supabase": "*",
    "@lelelolo/tokens": "*",
    "@lelelolo/types": "*",
''')
p.replace_once("apps/customer/package.json", r'''    "react": "18.3.1",
    "react-native": "0.76.5",
    "react-native-maps": "1.18.0"
  },
  "devDependencies": {
''', r'''    "react": "18.3.1",
    "react-native": "0.76.5",
    "react-native-maps": "1.18.0",
    "react-native-url-polyfill": "^2.0.0"
  },
  "devDependencies": {
''')

p.create("apps/customer/src/data/useCatalog.ts", r'''import { useEffect, useState } from 'react';
import { z } from 'zod';
import { CategoryRowSchema, OfferPriceRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
import { useAuth } from '../state/session';
import { categories as seedCategories, seedVendors, type CategoryInfo } from './seed';

export type Catalog = { vendors: readonly VendorListing[]; categories: readonly CategoryInfo[]; source: 'live' | 'sample' };

/** Real providers and categories from Supabase when it is configured; the built-in sample list otherwise (or if loading fails). */
export const useCatalog = (): Catalog => {
  const { client } = useAuth();
  const [live, setLive] = useState<{ vendors: VendorListing[]; categories: CategoryInfo[] } | null>(null);

  useEffect(() => {
    if (!client) return;
    let alive = true;
    (async () => {
      const [v, o, c] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, schedule'),
        client.from('offers').select('vendor_id, price_minor').eq('active', true),
        client.from('categories').select('id, name').order('name'),
      ]);
      if (v.error || o.error || c.error) return; // keep the sample list rather than showing an empty map by mistake
      const vendors = z.array(VendorRowSchema).safeParse(v.data);
      const offers = z.array(OfferPriceRowSchema).safeParse(o.data);
      const cats = z.array(CategoryRowSchema).safeParse(c.data);
      if (!alive || !vendors.success || !offers.success || !cats.success) return;
      setLive({ vendors: listingsFromRows(vendors.data, offers.data), categories: cats.data });
    })().catch(() => { /* offline: the sample list stays */ });
    return () => { alive = false; };
  }, [client]);

  return live ? { ...live, source: 'live' } : { vendors: seedVendors, categories: seedCategories, source: 'sample' };
};
''')

p.create("apps/customer/src/state/session.ts", r'''import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createSessionKit } from '@lelelolo/supabase';

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const kit = createSessionKit(
  { EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL, EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY },
  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat } = kit;
''')

p.replace_once("apps/vendor/app/_layout.tsx", r'''          <Stack.Screen name="catalog" options={{ title: 'Services and products' }} />
          <Stack.Screen name="schedule" options={{ title: 'Weekly hours' }} />
        </Stack>
      </VendorProvider>
''', r'''          <Stack.Screen name="catalog" options={{ title: 'Services and products' }} />
          <Stack.Screen name="schedule" options={{ title: 'Weekly hours' }} />
          <Stack.Screen name="orders/index" options={{ title: 'Orders' }} />
          <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
          <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
        </Stack>
      </VendorProvider>
''')

p.replace_once("apps/vendor/app/catalog.tsx", r'''  const [title, setTitle] = useState('');
  const [price, setPrice] = useState('');
  const [isFrom, setIsFrom] = useState(false);
  const [location, setLocation] = useState<ServiceLocationValue>('at_customer');
''', r'''  const [title, setTitle] = useState('');
  const [price, setPrice] = useState('');
  const [duration, setDuration] = useState('');
  const [isFrom, setIsFrom] = useState(false);
  const [location, setLocation] = useState<ServiceLocationValue>('at_customer');
''')
p.replace_once("apps/vendor/app/catalog.tsx", r'''    const priceMinor = bahtToMinor(price);
    if (priceMinor === null) { setError('Enter the price in baht, for example 350'); return; }
    const parsed = OfferDraftSchema.safeParse({ title, priceMinor, priceIsFrom: isFrom, serviceLocation: location, paymentMethods: payments });
    if (!parsed.success) { setError(parsed.error.issues[0]?.message ?? 'Check the details'); return; }
    dispatch({ type: 'add_offer', offer: parsed.data });
    setTitle(''); setPrice(''); setIsFrom(false); setError(null);
  };

''', r'''    const priceMinor = bahtToMinor(price);
    if (priceMinor === null) { setError('Enter the price in baht, for example 350'); return; }
    const minutes = duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError('Enter how long it takes in whole minutes, for example 60'); return; }
    const parsed = OfferDraftSchema.safeParse({ title, priceMinor, priceIsFrom: isFrom, durationMinutes: minutes, serviceLocation: location, paymentMethods: payments });
    if (!parsed.success) { setError(parsed.error.issues[0]?.message ?? 'Check the details'); return; }
    dispatch({ type: 'add_offer', offer: parsed.data });
    setTitle(''); setPrice(''); setDuration(''); setIsFrom(false); setError(null);
  };

''')
p.replace_once("apps/vendor/app/catalog.tsx", r'''        <View key={`${o.title}-${i}`} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{o.priceIsFrom ? 'from ' : ''}฿{minorToBaht(o.priceMinor)} · {LOCATION_LABEL[o.serviceLocation]}</Text>
          <ToggleSwitch label={o.active ? 'Shown to customers' : 'Hidden'} value={o.active} onValueChange={() => dispatch({ type: 'toggle_offer', index: i })} />
          <Button label="Remove" variant="secondary" onPress={() => dispatch({ type: 'remove_offer', index: i })} />
''', r'''        <View key={`${o.title}-${i}`} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{o.priceIsFrom ? 'from ' : ''}฿{minorToBaht(o.priceMinor)}{o.durationMinutes ? ` · ${o.durationMinutes} min` : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>
          <ToggleSwitch label={o.active ? 'Shown to customers' : 'Hidden'} value={o.active} onValueChange={() => dispatch({ type: 'toggle_offer', index: i })} />
          <Button label="Remove" variant="secondary" onPress={() => dispatch({ type: 'remove_offer', index: i })} />
''')
p.replace_once("apps/vendor/app/catalog.tsx", r'''      <TextField label="Title" value={title} onChangeText={setTitle} maxLength={120} />
      <TextField label="Price in baht" value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <ToggleSwitch label="Price is a starting price (from)" value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Where it happens</Text>
''', r'''      <TextField label="Title" value={title} onChangeText={setTitle} maxLength={120} />
      <TextField label="Price in baht" value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField label="How long it takes, in minutes (optional)" value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />
      <ToggleSwitch label="Price is a starting price (from)" value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Where it happens</Text>
''')

p.create("apps/vendor/app/chat/[id].tsx", r'''import { useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { useChat } from '../../src/state/AuthProvider';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { messages, send, error, userId } = useChat(id);
  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} />
    </View>
  );
}
''')

p.replace_once("apps/vendor/app/index.tsx", r'''
      <View style={{ gap: spacing.sm }}>
        <Button label="Shop profile" variant="secondary" onPress={() => router.push('/profile')} />
        <Button label="Services and products" variant="secondary" onPress={() => router.push('/catalog')} />
''', r'''
      <View style={{ gap: spacing.sm }}>
        <Button label="Orders" onPress={() => router.push('/orders')} />
        <Button label="Shop profile" variant="secondary" onPress={() => router.push('/profile')} />
        <Button label="Services and products" variant="secondary" onPress={() => router.push('/catalog')} />
''')

p.create("apps/vendor/app/orders/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, Screen, TextField } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useOrderDetail } from '../../src/state/AuthProvider';

export default function OrderDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const apis = useApis();
  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
  const { order } = detail;

  const run = async (to: OrderAction['to']) => {
    if (!apis) return;
    const r = await apis.orders.setStatus(order.id, to);
    setProblem(r.ok ? null : r.message);
    await reload();
  };
  const press = (a: OrderAction) => {
    if (a.to !== 'cancelled') { void run(a.to); return; }
    Alert.alert(`${a.label}?`, 'This cannot be undone.', [
      { text: 'Go back', style: 'cancel' },
      { text: a.label, style: 'destructive', onPress: () => { void run('cancelled'); } },
    ]);
  };
  const propose = async () => {
    if (!apis) return;
    const amount = bahtToMinor(extraPrice);
    if (amount === null) { setProblem('Enter the amount in baht, for example 200'); return; }
    const r = await apis.orders.proposeExtra(order.id, extraText, amount);
    setProblem(r.ok ? null : r.message);
    if (r.ok) { setExtraText(''); setExtraPrice(''); }
    await reload();
  };

  const actions = vendorActions(order.status, order.proofPhotoCount);
  return (
    <Screen title="Order" scroll>
      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />
      {actions.length > 0 ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Next step</Text>
          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => press(a)} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason} (photo upload arrives in the next phase)</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {canProposeExtra(order.status) ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Ask for an extra charge</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>The customer must approve it before the total changes.</Text>
          <TextField label="What for" value={extraText} onChangeText={setExtraText} maxLength={200} />
          <TextField label="Amount in baht" value={extraPrice} onChangeText={setExtraPrice} keyboardType="decimal-pad" placeholder="200" />
          <Button label="Send to customer" variant="secondary" onPress={() => { void propose(); }} />
        </Card>
      ) : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the customer" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
    </Screen>
  );
}
''')

p.create("apps/vendor/app/orders/index.tsx", r'''import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, OrderListItem, Screen } from '@lelelolo/ui';
import { useOrders } from '../../src/state/AuthProvider';

export default function Orders() {
  const router = useRouter();
  const { orders, error, reload, configured } = useOrders();
  const waiting = orders?.filter((o) => o.status === 'requested').length ?? 0;

  return (
    <Screen title="Orders" scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.</Text> : null}
      {waiting > 0 ? <Text style={{ color: colors.warning, fontSize: fontSizes.body, fontWeight: '700' }}>{waiting} waiting for your answer</Text> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No orders yet. Go online so customers can find you.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title="Customer order" onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
''')

p.replace_once("apps/vendor/app/sign-in.tsx", r'''import { Redirect } from 'expo-router';
import { useState } from 'react';
import { Text } from 'react-native';
import { colors, fontSizes } from '@lelelolo/tokens';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { isValidOtp, toE164 } from '@lelelolo/vendor-core';
import { useAuth } from '../src/state/AuthProvider';

export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;

  const send = async () => {
    const e164 = toE164(phone);
    if (!e164) { setError('Enter a valid phone number'); return; }
    if (!phoneAuth) return;
    setBusy(true); setError(null);
    const r = await phoneAuth.sendCode(e164);
    setBusy(false);
    if (r.ok) setSentTo(e164); else setError(r.message);
  };
  const verify = async () => {
    if (!sentTo || !phoneAuth) return;
    if (!isValidOtp(code)) { setError('Enter the 6-digit code'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.verifyCode(sentTo, code);
    setBusy(false);
    if (!r.ok) setError(r.message); // on success the auth listener moves us on
  };

  return (
    <Screen title="Sign in">
      {sentTo === null ? (
        <>
          <TextField label="Phone number" value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="081 234 5678" error={error} />
          <Button label={busy ? 'Sending…' : 'Send code'} onPress={send} disabled={busy} />
        </>
      ) : (
        <>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>We sent a code to {sentTo}</Text>
          <TextField label="6-digit code" value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={6} error={error} />
          <Button label={busy ? 'Checking…' : 'Verify and continue'} onPress={verify} disabled={busy} />
          <Button label="Use a different number" variant="secondary" onPress={() => { setSentTo(null); setCode(''); setError(null); }} />
        </>
      )}
    </Screen>
  );
''', r'''import { Redirect } from 'expo-router';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/AuthProvider';

export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;
  return (
    <Screen title="Sign in">
      <PhoneSignIn phoneAuth={phoneAuth} role="vendor" />
    </Screen>
  );
''')

p.replace_once("apps/vendor/src/state/AuthProvider.tsx", r'''import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { createPhoneAuth, createSupabase, readSupabaseConfig, type PhoneAuth } from '@lelelolo/supabase';

export type AuthStatus = 'loading' | 'unconfigured' | 'signed_out' | 'signed_in';
type AuthValue = { status: AuthStatus; phoneAuth: PhoneAuth | null };

const AuthContext = createContext<AuthValue>({ status: 'loading', phoneAuth: null });
export const useAuth = (): AuthValue => useContext(AuthContext);

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const config = readSupabaseConfig({
  EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL,
  EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY,
});
const client = config ? createSupabase(config, AsyncStorage) : null;

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [status, setStatus] = useState<AuthStatus>(client ? 'loading' : 'unconfigured');

  useEffect(() => {
    if (!client) return;
    client.auth.getSession().then(({ data }) => setStatus(data.session ? 'signed_in' : 'signed_out')).catch(() => setStatus('signed_out'));
    const { data } = client.auth.onAuthStateChange((_event, session) => setStatus(session ? 'signed_in' : 'signed_out'));
    return () => data.subscription.unsubscribe();
  }, []);

  const value = useMemo<AuthValue>(() => ({ status, phoneAuth: client ? createPhoneAuth(client.auth) : null }), [status]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
''', r'''import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createSessionKit } from '@lelelolo/supabase';

export type { AuthStatus } from '@lelelolo/supabase';

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const kit = createSessionKit(
  { EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL, EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY },
  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat } = kit;
''')

p.replace_once("packages/db-tests/src/harness.ts", r'''      $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema auth to anon, authenticated;
  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''', r'''      $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema auth to anon, authenticated;
    create table auth.users (id uuid primary key default gen_random_uuid(), phone text, raw_user_meta_data jsonb not null default '{}'::jsonb);
  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''')

p.create("packages/db-tests/src/signup.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const signUp = async (meta: string): Promise<{ role: string; franchise_id: string | null; phone: string | null }> => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('+66800000001', '${meta}'::jsonb) returning id`);
  const p = await db.query<{ role: string; franchise_id: string | null; phone: string | null }>(`select role, franchise_id, phone from profiles where id = '${u.rows[0]?.id}'`);
  return p.rows[0] ?? { role: 'missing', franchise_id: null, phone: null };
};

describe('automatic profile on sign-up', () => {
  it('creates a customer profile in the launch franchise with the phone number', async () => {
    const p = await signUp('{}');
    expect(p).toEqual({ role: 'customer', franchise_id: ID.fA, phone: '+66800000001' });
  });
  it('lets a person sign up as a vendor', async () => {
    expect((await signUp('{"role":"vendor"}')).role).toBe('vendor');
  });
  it('never lets sign-up data create a master, franchise or driver account', async () => {
    for (const role of ['master', 'franchise', 'driver', 'affiliate', '']) {
      expect((await signUp(`{"role":"${role}"}`)).role, role).toBe('customer');
    }
  });
  it('still creates the profile when no franchise exists yet', async () => {
    await db.exec('update franchises set is_master = true');
    expect((await signUp('{}')).franchise_id).toBeNull();
  });
});
''')

p.replace_once("packages/discovery/package.json", r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": { "typecheck": "tsc -p tsconfig.json", "test": "vitest run" },
  "dependencies": { "@lelelolo/types": "*" }
}
''', r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": {
    "typecheck": "tsc -p tsconfig.json",
    "test": "vitest run"
  },
  "dependencies": {
    "@lelelolo/types": "*",
    "zod": "^3.23.8"
  }
}
''')

p.replace_once("packages/discovery/src/index.ts", r'''export * from './search';
export * from './cluster';
''', r'''export * from './search';
export * from './cluster';
export * from './rows';
''')

p.create("packages/discovery/src/rows.test.ts", r'''import { describe, expect, it } from 'vitest';
import { listingsFromRows } from './rows';

const id = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const row = (n: number, over: Record<string, unknown> = {}) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [], ...over });

describe('listingsFromRows', () => {
  it('uses the lowest offer price and leaves ratings empty', () => {
    const [l] = listingsFromRows([row(1)], [{ vendor_id: id(1), price_minor: 50000 }, { vendor_id: id(1), price_minor: 30000 }, { vendor_id: id(2), price_minor: 1 }]);
    expect(l).toMatchObject({ name: 'Shop 1', minPriceMinor: 30000, ratingAverage: null, reviewCount: 0, verified: false, location: { lat: 13.75, lng: 100.5 } });
  });
  it('has no price when the provider has no offers', () => {
    expect(listingsFromRows([row(1)], [])[0]?.minPriceMinor).toBeNull();
  });
  it('skips providers that have no category or no location', () => {
    expect(listingsFromRows([row(1, { category_id: null }), row(2, { lat: null }), row(3, { lng: null }), row(4)], []).map((l) => l.id)).toEqual([id(4)]);
  });
});
''')

p.create("packages/discovery/src/rows.ts", r'''import { z } from 'zod';
import { ScheduleSlotSchema } from '@lelelolo/types';
import type { VendorListing } from './search';

export const VendorRowSchema = z.object({
  id: z.string().uuid(),
  shop_name: z.string(),
  category_id: z.string().uuid().nullable(),
  lat: z.number().nullable(),
  lng: z.number().nullable(),
  online: z.boolean(),
  published: z.boolean(),
  approved: z.boolean(),
  schedule: z.array(ScheduleSlotSchema),
});
export const OfferPriceRowSchema = z.object({ vendor_id: z.string().uuid(), price_minor: z.number().int() });
export const CategoryRowSchema = z.object({ id: z.string().uuid(), name: z.string() });

/**
 * Turns database rows into the listings Look Around searches.
 * Providers with no category or no location cannot be shown on a map, so they are left out.
 * Ratings and the verified badge arrive with the reviews and verification phases; until then they are empty.
 */
export const listingsFromRows = (vendors: readonly z.infer<typeof VendorRowSchema>[], offers: readonly z.infer<typeof OfferPriceRowSchema>[]): VendorListing[] => {
  const minPrice = new Map<string, number>();
  for (const o of offers) {
    const cur = minPrice.get(o.vendor_id);
    if (cur === undefined || o.price_minor < cur) minPrice.set(o.vendor_id, o.price_minor);
  }
  const out: VendorListing[] = [];
  for (const v of vendors) {
    if (v.category_id === null || v.lat === null || v.lng === null) continue;
    out.push({
      id: v.id, name: v.shop_name, categoryId: v.category_id, location: { lat: v.lat, lng: v.lng },
      online: v.online, published: v.published, approved: v.approved, verified: false,
      ratingAverage: null, reviewCount: 0, minPriceMinor: minPrice.get(v.id) ?? null, kinds: ['service'], schedule: v.schedule,
    });
  }
  return out;
};
''')

p.replace_once("packages/supabase/package.json", r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": { "typecheck": "tsc -p tsconfig.json", "test": "vitest run" },
  "dependencies": { "@supabase/supabase-js": "^2.46.0" }
}
''', r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": {
    "typecheck": "tsc -p tsconfig.json",
    "test": "vitest run"
  },
  "dependencies": {
    "@supabase/supabase-js": "^2.46.0",
    "@lelelolo/types": "*",
    "zod": "^3.23.8"
  },
  "peerDependencies": {
    "react": "*"
  },
  "devDependencies": {
    "@types/react": "~18.3.12",
    "react": "18.3.1",
    "typescript": "^5.6.0"
  }
}
''')

p.create("packages/supabase/src/api.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createChatApi } from './chat';
import { createOrdersApi } from './orders';
import { createPhoneAuth, type AuthClient } from './auth';

const uuid = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;

/** A stand-in for supabase-js: every query-builder call returns itself and awaiting it gives `result`. */
const fakeClient = (result: { data?: unknown; error?: { message: string } | null }, spy = vi.fn()) => {
  const chain: Record<string, unknown> = {};
  const handler = {
    get: (_t: unknown, prop: string) => {
      if (prop === 'then') return (res: (v: unknown) => void) => res({ data: result.data ?? null, error: result.error ?? null });
      return (...args: unknown[]) => { spy(prop, ...args); return new Proxy(chain, handler); };
    },
  };
  return { client: new Proxy(chain, handler) as unknown as SupabaseClient, spy };
};

const orderRow = { id: uuid(1), vendor_id: uuid(2), customer_id: uuid(3), status: 'requested', locked_price_minor: 30000, approved_extras_minor: 0, payment_method: 'cash', booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-12-10T10:00:00Z' };

describe('orders api', () => {
  it('places an order through the server function and never sends a price', async () => {
    const { client, spy } = fakeClient({ data: uuid(1) });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [{ offerId: uuid(4), quantity: 1 }], startMs: null, paymentMethod: 'cash', location: null });
    expect(r).toEqual({ ok: true, data: uuid(1) });
    expect(spy).toHaveBeenCalledWith('rpc', 'place_order', expect.objectContaining({ p_vendor: uuid(2), p_payment: 'cash' }));
    expect(JSON.stringify(spy.mock.calls)).not.toMatch(/price/i);
  });
  it('shows plain words when the slot was taken, never the raw database text', async () => {
    const { client } = fakeClient({ error: { message: 'that time slot is already booked' } });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [{ offerId: uuid(4), quantity: 1 }], startMs: Date.now() + 1e6, paymentMethod: 'cash', location: null });
    expect(r).toEqual({ ok: false, message: 'That time was just taken. Please pick another time' });
    const odd = fakeClient({ error: { message: 'FATAL: password authentication failed for user postgres' } });
    expect(await createOrdersApi(odd.client).listOrders()).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
  it('rejects an empty cart before calling the server', async () => {
    const { client, spy } = fakeClient({ data: uuid(1) });
    const r = await createOrdersApi(client).placeOrder({ vendorId: uuid(2), items: [], startMs: null, paymentMethod: 'cash', location: null });
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('lists orders with the locked price plus approved extras', async () => {
    const { client } = fakeClient({ data: [{ ...orderRow, approved_extras_minor: 5000 }] });
    const r = await createOrdersApi(client).listOrders();
    expect(r.ok && r.data[0]?.totalMinor).toBe(35000);
  });
  it('treats an unexpected row shape as an error instead of showing garbage', async () => {
    const { client } = fakeClient({ data: [{ id: 'nope' }] });
    expect((await createOrdersApi(client).listOrders()).ok).toBe(false);
  });
  it('reports a status change that touched no rows (not allowed) instead of pretending it worked', async () => {
    const { client } = fakeClient({ data: [] });
    expect(await createOrdersApi(client).setStatus(uuid(1), 'accepted')).toEqual({ ok: false, message: 'You cannot change this order' });
  });
  it('validates extra charges before sending', async () => {
    const { client, spy } = fakeClient({});
    const api = createOrdersApi(client);
    expect((await api.proposeExtra(uuid(1), '   ', 100)).ok).toBe(false);
    expect((await api.proposeExtra(uuid(1), 'Pipe', 0)).ok).toBe(false);
    expect((await api.proposeExtra(uuid(1), 'Pipe', 12.5)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    expect((await api.proposeExtra(uuid(1), ' Pipe ', 2000)).ok).toBe(true);
    expect(spy).toHaveBeenCalledWith('insert', { order_id: uuid(1), description: 'Pipe', amount_minor: 2000 });
  });
  it('reads the provider hours and falls back to the default time zone', async () => {
    const { client } = fakeClient({ data: { shop_name: 'Shop', schedule: [{ weekday: 1, start: '08:00', end: '17:00' }], franchises: null } });
    const r = await createOrdersApi(client).getBookingInfo(uuid(2));
    expect(r.ok && r.data.timeZone).toBe('Asia/Bangkok');
  });
  it('turns busy rows into time ranges', async () => {
    const { client } = fakeClient({ data: [{ start_at: '2026-12-11T03:00:00+00:00', end_at: '2026-12-11T04:00:00+00:00' }] });
    const r = await createOrdersApi(client).busySlots(uuid(2), 0, 1);
    expect(r.ok && r.data).toEqual([{ startMs: Date.UTC(2026, 11, 11, 3), endMs: Date.UTC(2026, 11, 11, 4) }]);
  });
});

describe('chat api', () => {
  it('trims, limits and sends a message as the signed-in user', async () => {
    const row = { id: uuid(5), conversation_id: uuid(6), sender_id: uuid(3), body: 'hello', created_at: '2026-12-10T10:00:00Z' };
    const { client, spy } = fakeClient({ data: row });
    const api = createChatApi(client);
    expect((await api.send(uuid(6), uuid(3), '   ')).ok).toBe(false);
    expect((await api.send(uuid(6), uuid(3), 'x'.repeat(2001))).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    const r = await api.send(uuid(6), uuid(3), '  hello  ');
    expect(r.ok && r.data.body).toBe('hello');
    expect(spy).toHaveBeenCalledWith('insert', { conversation_id: uuid(6), sender_id: uuid(3), body: 'hello' });
  });
  it('opens a conversation through the server function', async () => {
    const { client, spy } = fakeClient({ data: uuid(6) });
    expect(await createChatApi(client).openConversation(uuid(2))).toEqual({ ok: true, data: uuid(6) });
    expect(spy).toHaveBeenCalledWith('rpc', 'open_conversation', { p_vendor: uuid(2) });
  });
});

describe('sign-up role', () => {
  it('sends the role only when asked, so existing calls are unchanged', async () => {
    const c: AuthClient = { signInWithOtp: vi.fn(async () => ({ error: null })), verifyOtp: vi.fn(async () => ({ error: null })), signOut: vi.fn(async () => ({ error: null })) };
    await createPhoneAuth(c).sendCode('+66812345678');
    expect(c.signInWithOtp).toHaveBeenLastCalledWith({ phone: '+66812345678' });
    await createPhoneAuth(c).sendCode('+66812345678', 'vendor');
    expect(c.signInWithOtp).toHaveBeenLastCalledWith({ phone: '+66812345678', options: { data: { role: 'vendor' } } });
  });
});
''')

p.replace_once("packages/supabase/src/auth.ts", r'''export type AuthResult = { ok: true } | { ok: false; message: string };

/** The small slice of supabase.auth that we use, so it can be tested without a network. */
export type AuthClient = {
  signInWithOtp: (args: { phone: string }) => Promise<{ error: { message: string; status?: number } | null }>;
  verifyOtp: (args: { phone: string; token: string; type: 'sms' }) => Promise<{ error: { message: string; status?: number } | null }>;
  signOut: () => Promise<{ error: { message: string } | null }>;
''', r'''/** Chosen when someone first signs up. The database accepts only these two (0004_signup_profiles.sql). */
export type SignUpRole = 'customer' | 'vendor';

export type AuthResult = { ok: true } | { ok: false; message: string };

/** The small slice of supabase.auth that we use, so it can be tested without a network. */
export type AuthClient = {
  signInWithOtp: (args: { phone: string; options?: { data: { role: SignUpRole } } }) => Promise<{ error: { message: string; status?: number } | null }>;
  verifyOtp: (args: { phone: string; token: string; type: 'sms' }) => Promise<{ error: { message: string; status?: number } | null }>;
  signOut: () => Promise<{ error: { message: string } | null }>;
''')
p.replace_once("packages/supabase/src/auth.ts", r'''
export const createPhoneAuth = (auth: AuthClient) => ({
  sendCode: async (phoneE164: string): Promise<AuthResult> => {
    const { error } = await auth.signInWithOtp({ phone: phoneE164 });
    return error ? { ok: false, message: friendly(error) } : { ok: true };
  },
''', r'''
export const createPhoneAuth = (auth: AuthClient) => ({
  sendCode: async (phoneE164: string, role?: SignUpRole): Promise<AuthResult> => {
    const { error } = await auth.signInWithOtp(role ? { phone: phoneE164, options: { data: { role } } } : { phone: phoneE164 });
    return error ? { ok: false, message: friendly(error) } : { ok: true };
  },
''')

p.create("packages/supabase/src/chat.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { MessageRowSchema, toMessageView, type MessageView } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

export const MAX_MESSAGE_LENGTH = 2000; // same limit as messages_body_len in 0003

const ConversationRow = z.object({ id: z.string().uuid(), order_id: z.string().uuid().nullable() });
export type ConversationView = { id: string; orderId: string | null };

export const createChatApi = (client: SupabaseClient) => ({
  /** Customers only: finds or opens the chat with a provider, before or without an order. */
  async openConversation(vendorId: string): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('open_conversation', { p_vendor: vendorId });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async conversationForOrder(orderId: string): Promise<ApiResult<string | null>> {
    const { data, error } = await client.from('conversations').select('id').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    const row = z.object({ id: z.string().uuid() }).nullable().safeParse(data);
    return row.success ? ok(row.data?.id ?? null) : unexpected();
  },

  async listConversations(): Promise<ApiResult<ConversationView[]>> {
    const { data, error } = await client.from('conversations').select('id, order_id').order('id');
    if (error) return failed(error);
    const rows = z.array(ConversationRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ id: r.id, orderId: r.order_id }))) : unexpected();
  },

  async listMessages(conversationId: string): Promise<ApiResult<MessageView[]>> {
    const { data, error } = await client.from('messages').select('*').eq('conversation_id', conversationId).order('created_at', { ascending: true }).limit(500);
    if (error) return failed(error);
    const rows = z.array(MessageRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toMessageView)) : unexpected();
  },

  async send(conversationId: string, senderId: string, body: string): Promise<ApiResult<MessageView>> {
    const text = body.trim();
    if (text.length === 0) return { ok: false, message: 'Type a message first' };
    if (text.length > MAX_MESSAGE_LENGTH) return { ok: false, message: `Messages can be up to ${MAX_MESSAGE_LENGTH} characters` };
    const { data, error } = await client.from('messages').insert({ conversation_id: conversationId, sender_id: senderId, body: text }).select('*').single();
    if (error) return failed(error);
    const row = MessageRowSchema.safeParse(data);
    return row.success ? ok(toMessageView(row.data)) : unexpected();
  },

  async markRead(conversationId: string, userId: string): Promise<void> {
    await client.from('conversation_members').update({ last_read_at: new Date().toISOString() }).eq('conversation_id', conversationId).eq('user_id', userId);
  },

  /** Calls onMessage for every new message in this chat. Returns the function that stops listening. */
  subscribe(conversationId: string, onMessage: (m: MessageView) => void): () => void {
    const channel = client
      .channel(`chat-${conversationId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'messages', filter: `conversation_id=eq.${conversationId}` }, (payload) => {
        const row = MessageRowSchema.safeParse(payload.new);
        if (row.success) onMessage(toMessageView(row.data));
      })
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type ChatApi = ReturnType<typeof createChatApi>;
''')

p.create("packages/supabase/src/hooks.ts", r'''import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import type { MessageView, OrderView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';

export type Apis = { orders: OrdersApi; chat: ChatApi };

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
export const createDataHooks = (getClient: () => SupabaseClient | null, getUserId: () => string | null) => {
  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client) } : null), [client]);
  };

  /** All orders I can see, refreshed live. */
  const useOrders = () => {
    const apis = useApis();
    const [orders, setOrders] = useState<OrderView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.orders.listOrders();
      if (r.ok) { setOrders(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { orders, error, reload, configured: apis !== null };
  };

  /** One order with its items, extra charges and chat id, refreshed live. */
  const useOrderDetail = (orderId: string) => {
    const apis = useApis();
    const [detail, setDetail] = useState<OrderDetail | null>(null);
    const [conversationId, setConversationId] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const [d, c] = await Promise.all([apis.orders.getOrder(orderId), apis.chat.conversationForOrder(orderId)]);
      if (d.ok) { setDetail(d.data); setError(null); } else setError(d.message);
      if (c.ok) setConversationId(c.data);
    }, [apis, orderId]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { detail, conversationId, error, reload };
  };

  /** Messages of one chat: loads history, adds new ones live, and sends as me. */
  const useChat = (conversationId: string) => {
    const apis = useApis();
    const userId = getUserId();
    const [messages, setMessages] = useState<MessageView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const seen = useRef(new Set<string>());
    const add = useCallback((m: MessageView) => {
      if (seen.current.has(m.id)) return;
      seen.current.add(m.id);
      setMessages((list) => [...list, m].sort((a, b) => a.createdAtMs - b.createdAtMs));
    }, []);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      seen.current = new Set();
      setMessages([]);
      const stop = apis.chat.subscribe(conversationId, add);
      void apis.chat.listMessages(conversationId).then((r) => {
        if (!alive) return;
        if (r.ok) r.data.forEach(add); else setError(r.message);
      });
      if (userId) void apis.chat.markRead(conversationId, userId);
      return () => { alive = false; stop(); };
    }, [apis, conversationId, userId, add]);
    /** Resolves to an error message, or null when sent. */
    const send = useCallback(async (text: string): Promise<string | null> => {
      if (!apis || !userId) return 'Please sign in first';
      const r = await apis.chat.send(conversationId, userId, text);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    return { messages, send, error, userId };
  };

  return { useApis, useOrders, useOrderDetail, useChat };
};
''')

p.replace_once("packages/supabase/src/index.ts", r'''export * from './auth';
export * from './client';
''', r'''export * from './auth';
export * from './client';
export * from './result';
export * from './session';
export * from './orders';
export * from './chat';
export * from './hooks';
''')

p.create("packages/supabase/src/orders.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  DEFAULT_TIME_ZONE, ExtraRowSchema, OrderItemRowSchema, OrderRowSchema, PlaceOrderInputSchema, ScheduleSlotSchema, placeOrderRpcArgs,
  toExtraView, toItemView, toOrderView,
  type ExtraView, type OrderItemView, type OrderStatus, type OrderView, type PlaceOrderInput, type ScheduleSlot, type TimeRange,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

export type OrderDetail = { order: OrderView; items: OrderItemView[]; extras: ExtraView[] };
export type OfferView = { id: string; title: string; priceMinor: number; durationMinutes: number | undefined };
export type BookingInfo = { shopName: string; schedule: ScheduleSlot[]; timeZone: string };

const OfferRow = z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable() });
const VendorBookingRow = z.object({ shop_name: z.string(), schedule: z.array(ScheduleSlotSchema), franchises: z.object({ timezone: z.string() }).nullable() });
const BusyRow = z.object({ start_at: z.string(), end_at: z.string() });

/** Everything the apps do with orders. The database enforces the rules; this only calls it and tidies the answers. */
export const createOrdersApi = (client: SupabaseClient) => ({
  async placeOrder(input: PlaceOrderInput): Promise<ApiResult<string>> {
    const parsed = PlaceOrderInputSchema.safeParse(input);
    if (!parsed.success) return { ok: false, message: parsed.error.issues[0]?.message ?? 'Check your order and try again' };
    const { data, error } = await client.rpc('place_order', placeOrderRpcArgs(parsed.data));
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async listOrders(): Promise<ApiResult<OrderView[]>> {
    const { data, error } = await client.from('orders').select('*, franchises(timezone)').order('created_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const rows = z.array(OrderRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOrderView)) : unexpected();
  },

  async getOrder(id: string): Promise<ApiResult<OrderDetail>> {
    const [o, i, e] = await Promise.all([
      client.from('orders').select('*, franchises(timezone)').eq('id', id).maybeSingle(),
      client.from('order_items').select('*').eq('order_id', id),
      client.from('order_extras').select('*').eq('order_id', id).order('created_at', { ascending: true }),
    ]);
    const err = o.error ?? i.error ?? e.error;
    if (err) return failed(err);
    const order = OrderRowSchema.safeParse(o.data);
    const items = z.array(OrderItemRowSchema).safeParse(i.data);
    const extras = z.array(ExtraRowSchema).safeParse(e.data);
    if (!order.success || !items.success || !extras.success) return unexpected();
    return ok({ order: toOrderView(order.data), items: items.data.map(toItemView), extras: extras.data.map(toExtraView) });
  },

  async setStatus(orderId: string, status: OrderStatus): Promise<ApiResult<true>> {
    const { data, error } = await client.from('orders').update({ status }).eq('id', orderId).select('id');
    if (error) return failed(error);
    return data && data.length > 0 ? ok(true) : { ok: false, message: 'You cannot change this order' };
  },

  async proposeExtra(orderId: string, description: string, amountMinor: number): Promise<ApiResult<true>> {
    const text = description.trim();
    if (text.length < 1 || text.length > 200) return { ok: false, message: 'Describe the extra charge in a few words' };
    if (!Number.isInteger(amountMinor) || amountMinor <= 0) return { ok: false, message: 'Enter an amount above zero' };
    const { error } = await client.from('order_extras').insert({ order_id: orderId, description: text, amount_minor: amountMinor });
    return error ? failed(error) : ok(true);
  },

  async decideExtra(extraId: string, decision: 'approved' | 'declined'): Promise<ApiResult<true>> {
    const { data, error } = await client.from('order_extras').update({ status: decision }).eq('id', extraId).select('id');
    if (error) return failed(error);
    return data && data.length > 0 ? ok(true) : { ok: false, message: 'You cannot answer this extra charge' };
  },

  async listOffers(vendorId: string): Promise<ApiResult<OfferView[]>> {
    const { data, error } = await client.from('offers').select('id, title, price_minor, duration_minutes').eq('vendor_id', vendorId).eq('active', true).order('title');
    if (error) return failed(error);
    const rows = z.array(OfferRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ id: r.id, title: r.title, priceMinor: r.price_minor, durationMinutes: r.duration_minutes ?? undefined }))) : unexpected();
  },

  async getBookingInfo(vendorId: string): Promise<ApiResult<BookingInfo>> {
    const { data, error } = await client.from('vendors').select('shop_name, schedule, franchises(timezone)').eq('id', vendorId).maybeSingle();
    if (error) return failed(error);
    const row = VendorBookingRow.safeParse(data);
    return row.success ? ok({ shopName: row.data.shop_name, schedule: row.data.schedule, timeZone: row.data.franchises?.timezone ?? DEFAULT_TIME_ZONE }) : unexpected();
  },

  async busySlots(vendorId: string, fromMs: number, toMs: number): Promise<ApiResult<TimeRange[]>> {
    const { data, error } = await client.rpc('vendor_busy_slots', { p_vendor: vendorId, p_from: new Date(fromMs).toISOString(), p_to: new Date(toMs).toISOString() });
    if (error) return failed(error);
    const rows = z.array(BusyRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ startMs: Date.parse(r.start_at), endMs: Date.parse(r.end_at) }))) : unexpected();
  },

  /** Calls onChange whenever an order or an extra charge you can see changes. Returns the function that stops listening. */
  subscribe(onChange: () => void): () => void {
    const channel = client
      .channel(`orders-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'orders' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_extras' }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type OrdersApi = ReturnType<typeof createOrdersApi>;
''')

p.create("packages/supabase/src/result.ts", r'''import { friendlyOrderError } from '@lelelolo/types';

export type ApiResult<T> = { ok: true; data: T } | { ok: false; message: string };

export const ok = <T>(data: T): ApiResult<T> => ({ ok: true, data });
/** Database errors are turned into plain words; raw text never reaches the screen. */
export const failed = (error: { message: string }): { ok: false; message: string } => ({ ok: false, message: friendlyOrderError(error.message) });
export const unexpected = (): { ok: false; message: string } => ({ ok: false, message: 'Something went wrong. Please try again' });
''')

p.create("packages/supabase/src/session.ts", r'''import { createContext, createElement, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPhoneAuth, type PhoneAuth } from './auth';
import { createSupabase, type KeyValueStorage } from './client';
import { readSupabaseConfig } from './config';
import { createDataHooks } from './hooks';

export type AuthStatus = 'loading' | 'unconfigured' | 'signed_out' | 'signed_in';
export type AuthValue = { status: AuthStatus; userId: string | null; phoneAuth: PhoneAuth | null; client: SupabaseClient | null };

/**
 * One sign-in provider for both apps. Each app calls this once with its own env values
 * (Expo only inlines EXPO_PUBLIC_* when they are written out in full in the app file).
 */
export const createSessionKit = (env: Record<string, string | undefined>, storage?: KeyValueStorage) => {
  const config = readSupabaseConfig(env);
  const client = config ? createSupabase(config, storage) : null;
  const AuthContext = createContext<AuthValue>({ status: client ? 'loading' : 'unconfigured', userId: null, phoneAuth: null, client });

  const AuthProvider = ({ children }: { children: ReactNode }) => {
    const [state, setState] = useState<{ status: AuthStatus; userId: string | null }>({ status: client ? 'loading' : 'unconfigured', userId: null });

    useEffect(() => {
      if (!client) return;
      const apply = (session: { user: { id: string } } | null) => setState(session ? { status: 'signed_in', userId: session.user.id } : { status: 'signed_out', userId: null });
      client.auth.getSession().then(({ data }) => apply(data.session)).catch(() => apply(null));
      const { data } = client.auth.onAuthStateChange((_event, session) => apply(session));
      return () => data.subscription.unsubscribe();
    }, []);

    const value = useMemo<AuthValue>(
      () => ({ status: state.status, userId: state.userId, phoneAuth: client ? createPhoneAuth(client.auth) : null, client }),
      [state],
    );
    return createElement(AuthContext.Provider, { value }, children);
  };

  const useAuth = (): AuthValue => useContext(AuthContext);
  const hooks = createDataHooks(() => client, () => useAuth().userId);
  return { client, AuthProvider, useAuth, ...hooks };
};
''')

p.replace_once("packages/types/src/booking.test.ts", r'''import {
  PlaceOrderInputSchema, bookableStarts, bookingDurationMinutes, formatBaht, formatLocalTime, friendlyOrderError, localMidnightMs,
  placeOrderRpcArgs, toOrderView, upcomingDays, vendorActions, weekdayOf, customerCanCancel, OrderRowSchema,
} from './index';

''', r'''import {
  PlaceOrderInputSchema, bookableStarts, bookingDurationMinutes, formatBaht, formatLocalTime, friendlyOrderError, localMidnightMs,
  placeOrderRpcArgs, formatOrderTime, canProposeExtra, sortOrdersForInbox, formatDay, formatLocalDateTime, toOrderView, utcOffsetMinutes, ScheduleSlotSchema, upcomingDays, vendorActions, weekdayOf, customerCanCancel, OrderRowSchema,
} from './index';

''')
p.replace_once("packages/types/src/booking.test.ts", r'''    expect(friendlyOrderError('connection to server at "10.0.0.1" failed')).toBe('Something went wrong. Please try again');
  });
});
''', r'''    expect(friendlyOrderError('connection to server at "10.0.0.1" failed')).toBe('Something went wrong. Please try again');
  });
});

describe('time zones', () => {
  it('reads the offset from the zone name', () => {
    const at = Date.UTC(2026, 11, 10, 12);
    expect(utcOffsetMinutes('Asia/Bangkok', at)).toBe(420);
    expect(utcOffsetMinutes('UTC', at)).toBe(0);
    expect(utcOffsetMinutes('America/New_York', at)).toBe(-300);
    expect(utcOffsetMinutes('America/New_York', Date.UTC(2026, 6, 10, 12))).toBe(-240);
  });
  it('validates a stored weekly schedule', () => {
    expect(ScheduleSlotSchema.safeParse({ weekday: 1, start: '08:00', end: '17:30' }).success).toBe(true);
    expect(ScheduleSlotSchema.safeParse({ weekday: 7, start: '08:00', end: '17:30' }).success).toBe(false);
    expect(ScheduleSlotSchema.safeParse({ weekday: 1, start: '8am', end: '17:30' }).success).toBe(false);
  });
});

describe('day and time labels', () => {
  it('formats days and instants in local time', () => {
    expect(formatDay({ year: 2026, month: 12, day: 11 })).toBe('Fri 11 Dec');
    expect(formatLocalDateTime(Date.UTC(2026, 11, 11, 3, 30), 420)).toBe('Fri 11 Dec, 10:30');
    expect(formatLocalDateTime(Date.UTC(2026, 11, 11, 20, 0), 420)).toBe('Sat 12 Dec, 03:00');
  });
});

describe('order list helpers', () => {
  const view = (over: Partial<ReturnType<typeof toOrderView>>) => ({ id: 'x', vendorId: 'v', customerId: 'c', status: 'requested', lockedPriceMinor: 0, approvedExtrasMinor: 0, totalMinor: 0, paymentMethod: 'cash', bookedStartMs: null, bookedEndMs: null, proofPhotoCount: 0, createdAtMs: 0, timeZone: 'Asia/Bangkok', ...over }) as ReturnType<typeof toOrderView>;
  it('shows the booked time in the provider time zone', () => {
    expect(formatOrderTime(view({ bookedStartMs: Date.UTC(2026, 11, 11, 3) }))).toBe('Fri 11 Dec, 10:00');
    expect(formatOrderTime(view({ bookedStartMs: Date.UTC(2026, 11, 11, 3), timeZone: 'UTC' }))).toBe('Fri 11 Dec, 03:00');
    expect(formatOrderTime(view({}))).toBeNull();
  });
  it('extras only while the job is active', () => {
    expect(['requested', 'accepted', 'on_the_way', 'arrived', 'started', 'done', 'cancelled'].map((s) => canProposeExtra(s as 'done'))).toEqual([false, true, true, true, true, false, false]);
  });
  it('sorts open jobs by time, then finished ones newest first', () => {
    const list = [
      view({ id: 'done-old', status: 'done', createdAtMs: 1 }), view({ id: 'later', bookedStartMs: 500 }),
      view({ id: 'done-new', status: 'cancelled', createdAtMs: 9 }), view({ id: 'soon', bookedStartMs: 100 }), view({ id: 'asap', createdAtMs: 300 }),
    ];
    expect(sortOrdersForInbox(list).map((o) => o.id)).toEqual(['soon', 'asap', 'later', 'done-new', 'done-old']);
  });
});
''')

p.replace_once("packages/types/src/booking.ts", r'''export const SLOT_STEP_MINUTES = 30;
const MS_PER_MINUTE = 60_000;

export type CalendarDay = { year: number; month: number; day: number }; // month 1-12, the provider's local calendar date
''', r'''export const SLOT_STEP_MINUTES = 30;
const MS_PER_MINUTE = 60_000;

export const ScheduleSlotSchema = z.object({
  weekday: z.number().int().min(0).max(6),
  start: z.string().regex(/^\d{2}:\d{2}$/),
  end: z.string().regex(/^\d{2}:\d{2}$/),
});

/** Offset from UTC in minutes for an IANA time zone at a given instant (Asia/Bangkok = 420). Uses the phone's own time zone data. */
export const utcOffsetMinutes = (timeZone: string, atMs: number): number => {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric',
  }).formatToParts(new Date(atMs));
  const get = (type: string): number => Number(parts.find((p) => p.type === type)?.value);
  const localAsUtc = Date.UTC(get('year'), get('month') - 1, get('day'), get('hour'), get('minute'), get('second'));
  return Math.round((localAsUtc - Math.floor(atMs / 1000) * 1000) / MS_PER_MINUTE);
};

/** Same default as franchises.timezone in 0003. Used only when the database does not say. */
export const DEFAULT_TIME_ZONE = 'Asia/Bangkok';

export type CalendarDay = { year: number; month: number; day: number }; // month 1-12, the provider's local calendar date
''')
p.replace_once("packages/types/src/booking.ts", r'''};

/** The next `count` local calendar days starting from the day that contains nowMs. */
export const upcomingDays = (nowMs: number, utcOffsetMinutes: number, count: number): CalendarDay[] => {
''', r'''};

const WEEKDAY_SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'] as const;
const MONTH_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const;

/** "Fri 11 Dec" for a calendar day. */
export const formatDay = (day: CalendarDay): string => `${WEEKDAY_SHORT[weekdayOf(day)]} ${day.day} ${MONTH_SHORT[day.month - 1]}`;

/** "Fri 11 Dec, 10:00" for an instant, in the provider's local time. */
export const formatLocalDateTime = (ms: number, utcOffsetMinutes: number): string => {
  const d = new Date(ms + utcOffsetMinutes * MS_PER_MINUTE);
  const day = { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
  return `${formatDay(day)}, ${formatLocalTime(ms, utcOffsetMinutes)}`;
};

/** The next `count` local calendar days starting from the day that contains nowMs. */
export const upcomingDays = (nowMs: number, utcOffsetMinutes: number, count: number): CalendarDay[] => {
''')

p.replace_once("packages/types/src/index.ts", r'''export * from './booking';
export * from './orderView';
export * from './privacy';
export * from './availability';
''', r'''export * from './booking';
export * from './orderView';
export * from './phone';
export * from './privacy';
export * from './availability';
''')

p.replace_once("packages/types/src/orderView.ts", r'''import { z } from 'zod';
import { PaymentMethodSchema } from './domain';
import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';
''', r'''import { z } from 'zod';
import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';
import { PaymentMethodSchema } from './domain';
import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';
''')
p.replace_once("packages/types/src/orderView.ts", r'''  proof_photo_count: z.number().int(),
  created_at: z.string(),
});
export const OrderItemRowSchema = z.object({
''', r'''  proof_photo_count: z.number().int(),
  created_at: z.string(),
  franchises: z.object({ timezone: z.string() }).nullable().optional(), // from select('*, franchises(timezone)')
});
export const OrderItemRowSchema = z.object({
''')
p.replace_once("packages/types/src/orderView.ts", r'''  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
  bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number;
};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
''', r'''  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
  bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number; timeZone: string;
};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
''')
p.replace_once("packages/types/src/orderView.ts", r'''  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
  bookedStartMs: msOrNull(row.booked_start), bookedEndMs: msOrNull(row.booked_end),
  proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at),
});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
''', r'''  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
  bookedStartMs: msOrNull(row.booked_start), bookedEndMs: msOrNull(row.booked_end),
  proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at), timeZone: row.franchises?.timezone ?? DEFAULT_TIME_ZONE,
});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
''')
p.replace_once("packages/types/src/orderView.ts", r'''  return hit ? hit[1] : 'Something went wrong. Please try again';
};
''', r'''  return hit ? hit[1] : 'Something went wrong. Please try again';
};

/** "Fri 11 Dec, 10:00" in the provider's time zone, or null for an order with no booked time. */
export const formatOrderTime = (order: Pick<OrderView, 'bookedStartMs' | 'timeZone'>): string | null =>
  order.bookedStartMs === null ? null : formatLocalDateTime(order.bookedStartMs, utcOffsetMinutes(order.timeZone, order.bookedStartMs));

/** The provider can add an extra charge while the job is active (matches enforce_extra_rules in 0003). */
export const canProposeExtra = (status: OrderStatus): boolean => status === 'accepted' || status === 'on_the_way' || status === 'arrived' || status === 'started';

/** Open jobs first (soonest booking first), then finished ones (newest first). */
export const sortOrdersForInbox = (orders: readonly OrderView[]): OrderView[] => {
  const open = (o: OrderView): boolean => o.status !== 'done' && o.status !== 'cancelled';
  return [...orders].sort((a, b) => {
    if (open(a) !== open(b)) return open(a) ? -1 : 1;
    if (open(a)) return (a.bookedStartMs ?? a.createdAtMs) - (b.bookedStartMs ?? b.createdAtMs);
    return b.createdAtMs - a.createdAtMs;
  });
};
''')

p.create("packages/types/src/phone.ts", r'''/** Normalises a phone number to E.164 (+66812345678). Returns null when it cannot be a real number. */
export const toE164 = (input: string, defaultCountryCode = '66'): string | null => {
  const trimmed = input.trim();
  const hasPlus = trimmed.startsWith('+');
  const digits = trimmed.replace(/\D/g, '');
  if (digits.length === 0) return null;
  let full: string;
  if (hasPlus) full = digits;
  else if (digits.startsWith('00')) full = digits.slice(2);
  else if (digits.startsWith('0')) full = defaultCountryCode + digits.slice(1);
  else if (digits.startsWith(defaultCountryCode)) full = digits;
  else full = defaultCountryCode + digits;
  return full.length >= 8 && full.length <= 15 ? `+${full}` : null;
};

export const isValidOtp = (code: string): boolean => /^\d{6}$/.test(code.trim());
''')

p.replace_once("packages/ui/package.json", r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": { "typecheck": "tsc -p tsconfig.json" },
  "dependencies": { "@lelelolo/tokens": "*" },
  "peerDependencies": { "react": "*", "react-native": "*" },
  "devDependencies": { "@types/react": "~18.3.12", "react": "18.3.1", "react-native": "0.76.5", "typescript": "^5.6.0" }
}
''', r'''  "main": "src/index.ts",
  "types": "src/index.ts",
  "scripts": {
    "typecheck": "tsc -p tsconfig.json"
  },
  "dependencies": {
    "@lelelolo/tokens": "*",
    "@lelelolo/types": "*"
  },
  "peerDependencies": {
    "react": "*",
    "react-native": "*"
  },
  "devDependencies": {
    "@types/react": "~18.3.12",
    "react": "18.3.1",
    "react-native": "0.76.5",
    "typescript": "^5.6.0"
  }
}
''')

p.create("packages/ui/src/Card.tsx", r'''import type { ReactNode } from 'react';
import { View } from 'react-native';
import { colors, radius, sizes, spacing } from '@lelelolo/tokens';

/** The bordered surface used for list rows and summaries. Same look as the vendor cards in Look Around. */
export const Card = ({ children }: { children: ReactNode }) => (
  <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>{children}</View>
);
''')

p.create("packages/ui/src/ChatThread.tsx", r'''import { useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, Platform, Text, TextInput, View } from 'react-native';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MessageView } from '@lelelolo/types';
import { Button } from './Button';

export type ChatThreadProps = {
  messages: readonly MessageView[];
  myUserId: string | null;
  /** Resolves to an error message, or null when the message was sent. */
  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
};

const timeOf = (ms: number): string => {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
};

/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000 }: ChatThreadProps) => {
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const listRef = useRef<FlatList<MessageView>>(null);

  const send = async () => {
    if (busy || text.trim().length === 0) return;
    setBusy(true); setError(null);
    const problem = await onSend(text);
    setBusy(false);
    if (problem) setError(problem); else setText('');
  };

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <FlatList
        ref={listRef}
        data={messages}
        keyExtractor={(m) => m.id}
        contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}
        onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
        ListEmptyComponent={<Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No messages yet. Say hello.</Text>}
        renderItem={({ item }) => {
          const mine = item.senderId === myUserId;
          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primary : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              <Text style={{ color: mine ? colors.primaryText : colors.text, fontSize: fontSizes.body }}>{item.body}</Text>
              <Text style={{ color: mine ? colors.primaryText : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>{timeOf(item.createdAtMs)}</Text>
            </View>
          );
        }}
      />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        <TextInput
          accessibilityLabel="Message"
          value={text}
          onChangeText={setText}
          multiline
          maxLength={maxLength}
          placeholder="Type a message"
          placeholderTextColor={colors.textMuted}
          style={{ flex: 1, minHeight: minHitArea, maxHeight: sizes.avatar, borderWidth: sizes.borderThin, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, color: colors.text, fontSize: fontSizes.body, backgroundColor: colors.background }}
        />
        <Button label={busy ? 'Sending…' : 'Send'} onPress={send} disabled={busy || text.trim().length === 0} />
      </View>
    </KeyboardAvoidingView>
  );
};
''')

p.create("packages/ui/src/OrderViews.tsx", r'''import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { formatBaht, formatOrderTime, paymentLabel, statusLabel, type ExtraView, type OrderItemView, type OrderView } from '@lelelolo/types';
import { Card } from './Card';

const Muted = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{children}</Text>;
const Heading = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{children}</Text>;

/** One row in an orders list (same for customers and providers). */
export const OrderListItem = ({ order, title, onPress }: { order: OrderView; title: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${statusLabel[order.status]}`} onPress={onPress}>
    <Card>
      <Heading>{title}</Heading>
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{statusLabel[order.status]} · {formatBaht(order.totalMinor)}</Text>
      <Muted>{formatOrderTime(order) ?? 'No time booked'} · {paymentLabel[order.paymentMethod]}</Muted>
    </Card>
  </Pressable>
);

export type OrderDetailViewProps = {
  order: OrderView;
  items: readonly OrderItemView[];
  extras: readonly ExtraView[];
  /** Buttons shown under a still-open extra charge (the customer approves or declines). */
  extraActions?: (extra: ExtraView) => ReactNode;
};

const extraStatusLabel = { proposed: 'Waiting for the customer', approved: 'Approved', declined: 'Declined' } as const;

/** Status, what was ordered, extra charges and the total. The total is the locked price plus approved extras only. */
export const OrderDetailView = ({ order, items, extras, extraActions }: OrderDetailViewProps) => (
  <View style={{ gap: spacing.md }}>
    <Card>
      <Heading>{statusLabel[order.status]}</Heading>
      <Muted>{formatOrderTime(order) ?? 'No time booked'}</Muted>
      <Muted>Pay with: {paymentLabel[order.paymentMethod]}</Muted>
    </Card>
    <Card>
      <Heading>Ordered</Heading>
      {items.length === 0 ? <Muted>No items listed</Muted> : null}
      {items.map((i) => (
        <Text key={i.id} style={{ color: colors.text, fontSize: fontSizes.body }}>{i.quantity} × {i.title} · {formatBaht(i.priceMinor * i.quantity)}</Text>
      ))}
    </Card>
    {extras.length > 0 ? (
      <Card>
        <Heading>Extra charges</Heading>
        {extras.map((x) => (
          <View key={x.id} style={{ gap: spacing.sm }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{x.description} · {formatBaht(x.amountMinor)}</Text>
            <Muted>{extraStatusLabel[x.status]}</Muted>
            {x.status === 'proposed' ? extraActions?.(x) : null}
          </View>
        ))}
      </Card>
    ) : null}
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>Total {formatBaht(order.totalMinor)}</Text>
      <Muted>The price is locked when the order is placed. It only goes up when the customer approves an extra charge.</Muted>
    </Card>
  </View>
);
''')

p.create("packages/ui/src/PhoneSignIn.tsx", r'''import { useState } from 'react';
import { Text } from 'react-native';
import { colors, fontSizes } from '@lelelolo/tokens';
import { isValidOtp, toE164 } from '@lelelolo/types';
import { Button } from './Button';
import { TextField } from './TextField';

type Result = { ok: true } | { ok: false; message: string };
export type PhoneSignInProps = {
  /** null while Supabase is not configured: the form then explains instead of failing. */
  phoneAuth: { sendCode: (phoneE164: string, role?: 'customer' | 'vendor') => Promise<Result>; verifyCode: (phoneE164: string, code: string) => Promise<Result> } | null;
  role: 'customer' | 'vendor';
};

/** Two-step phone sign-in (number, then 6-digit code). On success the app's auth listener moves the person on. */
export const PhoneSignIn = ({ phoneAuth, role }: PhoneSignInProps) => {
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!phoneAuth) return <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Sign-in is not set up yet. See readme.txt to connect Supabase.</Text>;

  const send = async () => {
    const e164 = toE164(phone);
    if (!e164) { setError('Enter a valid phone number'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.sendCode(e164, role);
    setBusy(false);
    if (r.ok) setSentTo(e164); else setError(r.message);
  };
  const verify = async () => {
    if (!sentTo) return;
    if (!isValidOtp(code)) { setError('Enter the 6-digit code'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.verifyCode(sentTo, code);
    setBusy(false);
    if (!r.ok) setError(r.message);
  };

  return sentTo === null ? (
    <>
      <TextField label="Phone number" value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="081 234 5678" error={error} />
      <Button label={busy ? 'Sending…' : 'Send code'} onPress={send} disabled={busy} />
    </>
  ) : (
    <>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>We sent a code to {sentTo}</Text>
      <TextField label="6-digit code" value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={6} error={error} />
      <Button label={busy ? 'Checking…' : 'Verify and continue'} onPress={verify} disabled={busy} />
      <Button label="Use a different number" variant="secondary" onPress={() => { setSentTo(null); setCode(''); setError(null); }} />
    </>
  );
};
''')

p.replace_once("packages/ui/src/index.ts", r'''export * from './Button';
export * from './TextField';
''', r'''export * from './Button';
export * from './TextField';
export * from './Card';
export * from './PhoneSignIn';
export * from './ChatThread';
export * from './OrderViews';
''')

p.replace_once("packages/vendor-core/src/phone.ts", r'''/** Normalises a phone number to E.164 (+66812345678). Returns null when it cannot be a real number. */
export const toE164 = (input: string, defaultCountryCode = '66'): string | null => {
  const trimmed = input.trim();
  const hasPlus = trimmed.startsWith('+');
  const digits = trimmed.replace(/\D/g, '');
  if (digits.length === 0) return null;
  let full: string;
  if (hasPlus) full = digits;
  else if (digits.startsWith('00')) full = digits.slice(2);
  else if (digits.startsWith('0')) full = defaultCountryCode + digits.slice(1);
  else if (digits.startsWith(defaultCountryCode)) full = digits;
  else full = defaultCountryCode + digits;
  return full.length >= 8 && full.length <= 15 ? `+${full}` : null;
};

export const isValidOtp = (code: string): boolean => /^\d{6}$/.test(code.trim());
''', r'''// Phone helpers live in @lelelolo/types so the customer and vendor apps share one copy.
export { toE164, isValidOtp } from '@lelelolo/types';
''')

p.create("supabase/migrations/0004_signup_profiles.sql", r'''-- 0004: every new sign-up gets a profile automatically (role customer or vendor, in the launch franchise).
-- A user can ask for 'vendor' when signing up; any other value (including 'master') becomes 'customer'.
-- Master and franchise staff accounts are created by hand in the Supabase dashboard (see readme.txt).
create function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  -- Launch setup has one city franchise. When more exist, the signup flow must pass the city (later phase).
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  return new;
end $$;

create trigger on_auth_user_created after insert on auth.users for each row execute function app.handle_new_user();
''')

p.apply()
