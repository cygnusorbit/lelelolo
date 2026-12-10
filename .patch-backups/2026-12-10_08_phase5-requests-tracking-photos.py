#!/usr/bin/env python3
"""
Patch 2026-12-10_08_phase5-requests-tracking-photos
Phase 5: Request now (requests, offers, choosing), live tracking, proof/before/after photos, chat photos, idle-provider expiry. Adds migration 0006, API + hooks, shared UI, customer and provider screens, tests.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_08_phase5-requests-tracking-photos.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_08_phase5-requests-tracking-photos")

p.replace_once("apps/customer/app.json", r'''        "expo-location",
        {
          "locationWhenInUsePermission": "Lelelolo uses your location to show service providers near you. You can also pick a place instead."
        }
      ]
''', r'''        "expo-location",
        {
          "locationWhenInUsePermission": "Lelelolo uses your location to show service providers near you, to send a request, and to work out how far your provider is. You can also pick a place instead."
        }
      ],
      [
        "expo-image-picker",
        {
          "photosPermission": "Lelelolo needs your photos so you can send a picture in chat.",
          "cameraPermission": "Lelelolo needs the camera so you can send a picture in chat."
        }
      ]
''')

p.replace_once("apps/customer/package.json", r'''    "@shopify/flash-list": "1.7.1",
    "expo": "~52.0.0",
    "expo-location": "~18.0.4",
    "expo-router": "~4.0.0",
''', r'''    "@shopify/flash-list": "1.7.1",
    "expo": "~52.0.0",
    "expo-image-picker": "~16.0.3",
    "expo-location": "~18.0.4",
    "expo-router": "~4.0.0",
''')

p.replace_once("apps/customer/app/_layout.tsx", r'''        <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
        <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
      </Stack>
    </AuthProvider>
''', r'''        <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
        <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
        <Stack.Screen name="request/new" options={{ title: 'Request now' }} />
        <Stack.Screen name="request/[id]" options={{ title: 'Request' }} />
      </Stack>
    </AuthProvider>
''')

p.replace_once("apps/customer/app/index.tsx", r'''      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <Button label={status === 'signed_in' ? 'My orders' : 'Sign in'} variant="secondary" onPress={() => router.push(status === 'signed_in' ? '/orders' : '/sign-in')} />
      {chatError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{chatError}</Text> : null}
''', r'''      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <Button label="Request now" onPress={() => router.push(status === 'signed_in' ? '/request/new' : '/sign-in')} />
      <Button label={status === 'signed_in' ? 'My orders' : 'Sign in'} variant="secondary" onPress={() => router.push(status === 'signed_in' ? '/orders' : '/sign-in')} />
      {chatError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{chatError}</Text> : null}
''')

p.replace_once("apps/customer/app/chat/[id].tsx", r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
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
''', r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { pickFromLibrary, takePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/session';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { messages, send, sendPhoto, photoUrl, error, userId } = useChat(id);
  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={async () => (await takePhoto()) ?? (await pickFromLibrary())} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''')

p.replace_once("apps/customer/app/orders/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel } from '@lelelolo/types';
import { Button, OrderDetailView, Screen, confirmAction } from '@lelelolo/ui';
import { useApis, useOrderDetail } from '../../src/state/session';

export default function OrderDetail() {
''', r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel, distanceMeters, photoLabel } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TrackingCard, confirmAction } from '@lelelolo/ui';
import { currentPosition } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos, useVendorLocation } from '../../src/state/session';

export default function OrderDetail() {
''')
p.replace_once("apps/customer/app/orders/[id].tsx", r'''  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
''', r'''  const { detail, conversationId, error, reload } = useOrderDetail(id);
  const [problem, setProblem] = useState<string | null>(null);
  const onTheWay = detail?.order.status === 'on_the_way';
  const vendorLocation = useVendorLocation(id, onTheWay);
  const { photos } = useOrderPhotos(id);
  const [mine, setMine] = useState<{ lat: number; lng: number } | null>(null);
  const [nowMs, setNowMs] = useState(() => Date.now());
  // My own position is read once while the provider is on the way, only to work out the distance. It is never sent or stored.
  useEffect(() => {
    if (!onTheWay) return undefined;
    let alive = true;
    void currentPosition().then((p) => { if (alive) setMine(p); }).catch(() => undefined);
    const t = setInterval(() => setNowMs(Date.now()), 5000);
    return () => { alive = false; clearInterval(t); };
  }, [onTheWay]);

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
''')
p.replace_once("apps/customer/app/orders/[id].tsx", r'''        )}
      />
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
''', r'''        )}
      />
      {onTheWay ? <TrackingCard distanceM={vendorLocation && mine ? distanceMeters(vendorLocation, mine) : null} updatedAtMs={vendorLocation?.updatedAtMs ?? null} nowMs={nowMs} /> : null}
      {photos.length > 0 ? <Card><Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Photos</Text><PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /></Card> : null}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
''')

p.create("apps/customer/app/request/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  formatBaht, formatCountdown, formatDistance, isRequestOpen, requestRadiusMeters, requestSecondsLeft,
} from '@lelelolo/types';
import { Button, Card, Screen, confirmAction } from '@lelelolo/ui';
import { useRequest } from '../../src/state/session';

/** One request: the countdown, how wide the search is, and the offers coming in (cheapest first). */
export default function RequestScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { request, offers, error, reload, apis } = useRequest(id);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (request?.status === 'matched' && request.orderId) router.replace({ pathname: '/orders/[id]', params: { id: request.orderId } });
  }, [request, router]);

  if (!request) return <Screen title="Request"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;

  const open = isRequestOpen(request, nowMs);
  const choose = async (offerId: string) => {
    if (!apis || busy) return;
    setBusy(true); setProblem(null);
    const r = await apis.requests.chooseOffer(offerId);
    setBusy(false);
    if (!r.ok) { setProblem(r.message); await reload(); return; }
    router.replace({ pathname: '/orders/[id]', params: { id: r.data } });
  };
  const cancel = async () => {
    if (!apis || !(await confirmAction('Cancel this request?', 'Providers will stop seeing it.', 'Cancel request'))) return;
    const r = await apis.requests.cancelRequest(request.id);
    setProblem(r.ok ? null : r.message);
    await reload();
  };

  return (
    <Screen title="Request" scroll>
      <Card>
        <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>
          {open ? `Looking nearby · ${formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left` : request.status === 'cancelled' ? 'Cancelled' : 'This request has ended'}
        </Text>
        {open ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Searching within {formatDistance(requestRadiusMeters(request.createdAtMs, nowMs))}. The search widens while you wait.</Text> : null}
        {request.note ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{request.note}</Text> : null}
      </Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Offers ({offers.length})</Text>
      {offers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{open ? 'Waiting for providers to answer…' : 'No offers came in.'}</Text> : null}
      {offers.map((o) => (
        <Card key={o.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.shopName}</Text>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{formatBaht(o.priceMinor)} · arrives in about {o.etaMinutes} min{o.distanceM !== null ? ` · ${formatDistance(o.distanceM)} away` : ''}</Text>
          {open ? <Button label={busy ? 'Choosing…' : 'Choose this provider'} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
        </Card>
      ))}
      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {open ? <View style={{ gap: spacing.sm }}><Button label="Cancel request" variant="secondary" onPress={() => { void cancel(); }} /></View> : <Button label="Back to Look Around" variant="secondary" onPress={() => router.replace('/')} />}
    </Screen>
  );
}
''')

p.create("apps/customer/app/request/new.tsx", r'''import { useRouter } from 'expo-router';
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
''')

p.create("apps/customer/src/state/device.ts", r'''import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';

/** Asks permission, then opens the camera. Resolves to the picture's uri, or null when cancelled or not allowed. */
export const takePhoto = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

export const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** The device's position right now, or null when location is off or not allowed. Used once, never watched, never kept. */
export const currentPosition = async (): Promise<{ lat: number; lng: number } | null> => {
  const perm = await Location.requestForegroundPermissionsAsync();
  if (perm.status !== 'granted') return null;
  const pos = await Location.getCurrentPositionAsync({});
  return { lat: pos.coords.latitude, lng: pos.coords.longitude };
};
''')

p.replace_once("apps/customer/src/state/session.ts", r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat } = kit;
''', r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat, useCategories, useRequest, useOpenRequests, useVendorLocation, useOrderPhotos } = kit;
''')

p.replace_once("apps/vendor/app.json", r'''        "expo-image-picker",
        {
          "photosPermission": "Lelelolo Partner needs your photos so you can add a profile picture."
        }
      ]
''', r'''        "expo-image-picker",
        {
          "photosPermission": "Lelelolo Partner needs your photos so you can add pictures of your shop and your work.",
          "cameraPermission": "Lelelolo Partner needs the camera so you can take proof-of-work photos."
        }
      ],
      [
        "expo-location",
        {
          "locationWhenInUsePermission": "Lelelolo Partner uses your location to place your shop on the map and to show customers you are on the way."
        }
      ]
''')

p.replace_once("apps/vendor/app/_layout.tsx", r'''          <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
          <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
        </Stack>
      </VendorProvider>
''', r'''          <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
          <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
          <Stack.Screen name="requests" options={{ title: 'Requests' }} />
        </Stack>
      </VendorProvider>
''')

p.replace_once("apps/vendor/app/index.tsx", r'''      <View style={{ gap: spacing.sm }}>
        <Button label="Orders" onPress={() => router.push('/orders')} />
        <Button label="Shop profile" variant="secondary" onPress={() => router.push('/profile')} />
        <Button label="Services and products" variant="secondary" onPress={() => router.push('/catalog')} />
''', r'''      <View style={{ gap: spacing.sm }}>
        <Button label="Orders" onPress={() => router.push('/orders')} />
        <Button label="Requests near me" onPress={() => router.push('/requests')} />
        <Button label="Shop profile" variant="secondary" onPress={() => router.push('/profile')} />
        <Button label="Services and products" variant="secondary" onPress={() => router.push('/catalog')} />
''')

p.create("apps/vendor/app/requests.tsx", r'''import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { etaMinutes, formatBaht, formatCountdown, formatDistance, paymentLabel, requestSecondsLeft, type OpenRequestView } from '@lelelolo/types';
import { Button, Card, Screen, TextField } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useCategories, useOpenRequests } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

const OfferForm = ({ request, categoryName, nowMs, onDone }: { request: OpenRequestView; categoryName: string; nowMs: number; onDone: () => Promise<void> }) => {
  const apis = useApis();
  const [price, setPrice] = useState('');
  const [minutes, setMinutes] = useState(String(etaMinutes(request.distanceM)));
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const offered = request.myOfferStatus === 'offered';
  const withdrawn = request.myOfferStatus === 'withdrawn';

  const send = async () => {
    if (!apis || busy) return;
    const priceMinor = bahtToMinor(price);
    if (priceMinor === null) { setProblem('Enter your price in baht, for example 400'); return; }
    setBusy(true); setProblem(null);
    const r = await apis.requests.respond(request.id, priceMinor, Number(minutes));
    setBusy(false);
    if (!r.ok) setProblem(r.message);
    await onDone();
  };
  const withdraw = async () => {
    if (!apis || busy || !request.myOfferId) return;
    setBusy(true); setProblem(null);
    const r = await apis.requests.withdraw(request.myOfferId);
    setBusy(false);
    if (!r.ok) setProblem(r.message);
    await onDone();
  };

  return (
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{categoryName}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        About {formatDistance(request.distanceM)} away (area only) · {paymentLabel[request.paymentMethod]}{request.budgetMinor !== null ? ` · budget ${formatBaht(request.budgetMinor)}` : ''} · {formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left
      </Text>
      {request.note ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{request.note}</Text> : null}
      {request.myOfferStatus === 'chosen' ? <Text style={{ color: colors.success, fontSize: fontSizes.body }}>The customer chose you. Open Orders.</Text> : null}
      {request.myOfferStatus === 'declined' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>The customer chose someone else.</Text> : null}
      {request.myOfferStatus === 'chosen' || request.myOfferStatus === 'declined' ? null : (
        <>
          <TextField label="Your price in baht" value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="400" />
          <TextField label="Minutes to arrive" value={minutes} onChangeText={setMinutes} keyboardType="number-pad" />
          {problem ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem}</Text> : null}
          <Button label={busy ? 'Sending…' : offered ? 'Update my offer' : withdrawn ? 'Offer again' : 'Send offer'} onPress={() => { void send(); }} disabled={busy} />
          {offered ? <Button label="Withdraw my offer" variant="secondary" onPress={() => { void withdraw(); }} disabled={busy} /> : null}
        </>
      )}
    </Card>
  );
};

/** Requests near this provider that are still open. Only the area is shown until the customer chooses. */
export default function Requests() {
  const router = useRouter();
  const { state } = useVendor();
  const { categories } = useCategories();
  const canAnswer = state.online && state.approval === 'approved';
  const { requests, error, reload } = useOpenRequests(canAnswer);
  const nowMs = Date.now();

  return (
    <Screen title="Requests" scroll>
      {!canAnswer ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Go online with an approved shop to see requests near you.</Text>
          <Button label="Back to my shop" variant="secondary" onPress={() => router.replace('/')} />
        </View>
      ) : null}
      {canAnswer && requests.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No open requests near you right now. This list refreshes by itself.</Text> : null}
      {requests.map((r) => <OfferForm key={r.id} request={r} categoryName={categories.find((c) => c.id === r.categoryId)?.name ?? 'Service'} nowMs={nowMs} onDone={reload} />)}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
    </Screen>
  );
}
''')

p.replace_once("apps/vendor/app/chat/[id].tsx", r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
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
''', r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { pickFromLibrary, takePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/AuthProvider';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { messages, send, sendPhoto, photoUrl, error, userId } = useChat(id);
  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={async () => (await takePhoto()) ?? (await pickFromLibrary())} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''')

p.replace_once("apps/vendor/app/orders/[id].tsx", r'''import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useOrderDetail } from '../../src/state/AuthProvider';

export default function OrderDetail() {
''', r'''import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { currentPosition, pickFromLibrary, takePhoto } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';

export default function OrderDetail() {
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
''', r'''  const [extraText, setExtraText] = useState('');
  const [extraPrice, setExtraPrice] = useState('');
  const [uploading, setUploading] = useState(false);
  const { photos, reload: reloadPhotos } = useOrderPhotos(id);
  // Location is shared only between "On my way" and "Arrived".
  const share = useLiveShare(id, detail?.order.status === 'on_the_way');

  if (!detail) return <Screen title="Order"><Text style={{ color: error ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{error ?? 'Loading…'}</Text></Screen>;
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''  };

  const actions = vendorActions(order.status, order.proofPhotoCount);
  return (
''', r'''  };

  const addPhoto = async (kind: (typeof photoKinds)[number]) => {
    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    const uri = (await takePhoto()) ?? (await pickFromLibrary());
    if (!uri) { setUploading(false); setProblem('No photo was added. Allow the camera or photos, then try again'); return; }
    const here = await currentPosition();
    const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
    setUploading(false);
    setProblem(r.ok ? null : r.message);
    await Promise.all([reload(), reloadPhotos()]);
  };

  const canAddPhotos = order.status === 'arrived' || order.status === 'started';
  const actions = vendorActions(order.status, order.proofPhotoCount);
  return (
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => { void press(a); }} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason} (photo upload arrives in the next phase)</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
''', r'''            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => { void press(a); }} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason}</Text> : null}
            </View>
          ))}
        </Card>
      ) : null}
      {order.status === 'on_the_way' ? (
        <Text accessibilityLiveRegion="polite" style={{ color: share === 'sharing' ? colors.success : colors.textMuted, fontSize: fontSizes.caption }}>
          {share === 'denied' ? 'Allow location so the customer can see you coming' : share === 'failed' ? 'Could not share your location. Keep the app open and check your connection' : share === 'sharing' ? 'Sharing your location with the customer until you arrive' : 'Starting location sharing…'}
        </Text>
      ) : null}
      {canAddPhotos || photos.length > 0 ? (
        <Card>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Photos</Text>
          {photos.length > 0 ? <PhotoGrid photos={photos.map((p) => ({ id: p.id, url: p.url, label: photoLabel[p.kind] }))} /> : <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>A proof photo is needed before you can mark the order as done.</Text>}
          {canAddPhotos ? (
            <View style={{ gap: spacing.sm }}>
              {photoKinds.map((k) => <Button key={k} label={uploading ? 'Uploading…' : `Add ${photoLabel[k].toLowerCase()} photo`} variant={k === 'proof' ? 'primary' : 'secondary'} disabled={uploading} onPress={() => { void addPhoto(k); }} />)}
            </View>
          ) : null}
        </Card>
      ) : null}
''')

p.replace_once("apps/vendor/src/state/AuthProvider.tsx", r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat, useCategories } = kit;
''', r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat, useRequest, useOpenRequests, useVendorLocation, useOrderPhotos, useCategories } = kit;
''')

p.replace_once("apps/vendor/src/state/ShopSync.tsx", r'''const SAVE_DELAY_MS = 1500;
const STATUS_POLL_MS = 30_000;

export type ShopSync = {
''', r'''const SAVE_DELAY_MS = 1500;
const STATUS_POLL_MS = 30_000;
const HEARTBEAT_MS = 60_000;

export type ShopSync = {
''')
p.replace_once("apps/vendor/src/state/ShopSync.tsx", r'''  }, [enabled, apis, userId, dispatch]);

  // Going offline here (switch or automatic after inactivity) must reach the server too.
  const wasOnline = useRef(false);
''', r'''  }, [enabled, apis, userId, dispatch]);

  // While online and the app is open, tell the server this provider is still around (idle providers are set offline).
  useEffect(() => {
    if (!enabled || !apis || !state.online) return undefined;
    void apis.shop.heartbeat();
    const timer = setInterval(() => { void apis.shop.heartbeat(); }, HEARTBEAT_MS);
    const sub = AppState.addEventListener('change', (next) => { if (next === 'active') void apis.shop.heartbeat(); });
    return () => { clearInterval(timer); sub.remove(); };
  }, [enabled, apis, state.online]);

  // Going offline here (switch or automatic after inactivity) must reach the server too.
  const wasOnline = useRef(false);
''')

p.create("apps/vendor/src/state/device.ts", r'''import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';

/** Asks permission, then opens the camera. Resolves to the picture's uri, or null when cancelled or not allowed. */
export const takePhoto = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

export const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** Best-effort position for stamping a photo. Null when location is off or slow: the photo is still accepted. */
export const currentPosition = async (): Promise<{ lat: number; lng: number } | null> => {
  try {
    const perm = await Location.requestForegroundPermissionsAsync();
    if (perm.status !== 'granted') return null;
    const pos = await Location.getCurrentPositionAsync({});
    return { lat: pos.coords.latitude, lng: pos.coords.longitude };
  } catch {
    return null;
  }
};
''')

p.create("apps/vendor/src/state/useLiveShare.ts", r'''import * as Location from 'expo-location';
import { useEffect, useState } from 'react';
import { useApis } from './AuthProvider';

const SHARE_EVERY_MS = 10_000;

export type ShareState = 'off' | 'starting' | 'sharing' | 'denied' | 'failed';

/**
 * Shares this phone's position with the customer while `active` (the order is "on the way"), and stops the moment it is not.
 * Foreground only: it works while the app is open. The database also refuses and deletes the position after arrival.
 */
export const useLiveShare = (orderId: string, active: boolean): ShareState => {
  const apis = useApis();
  const [state, setState] = useState<ShareState>('off');
  useEffect(() => {
    if (!active || !apis) { setState('off'); return undefined; }
    let alive = true;
    let sub: Location.LocationSubscription | null = null;
    setState('starting');
    void (async () => {
      const perm = await Location.requestForegroundPermissionsAsync();
      if (!alive) return;
      if (perm.status !== 'granted') { setState('denied'); return; }
      const s = await Location.watchPositionAsync({ accuracy: Location.Accuracy.Balanced, timeInterval: SHARE_EVERY_MS, distanceInterval: 0 }, (pos) => {
        void apis.tracking.pushLocation(orderId, pos.coords.latitude, pos.coords.longitude).then((r) => { if (alive) setState(r.ok ? 'sharing' : 'failed'); });
      });
      if (alive) sub = s; else s.remove();
    })().catch(() => { if (alive) setState('failed'); });
    return () => { alive = false; sub?.remove(); };
  }, [apis, orderId, active]);
  return state;
};
''')

p.replace_once("packages/db-tests/src/harness.ts", r'''  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''', r'''  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(migration('0006_requests_tracking_photos.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''')

p.create("packages/db-tests/src/phase5.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101'; // instant request
let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
});

const CAT_CLEAN = '00000000-0000-4000-8000-000000000102'; // not instant
const advance = async (...to: string[]) => { for (const st of to) await su(`update orders set status = '${st}' where id = '${ID.orderA}'`); };
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };

// Seeded provider A is online at 13.75, 100.5 in category Plumbing.
const request = (who = ID.custA, cat = CAT_PLUMB, lat = 13.7563, lng = 100.5018) =>
  as<{ id: string }>(db, who, `select public.create_request('${cat}', 'Leaking tap', 50000, 'cash', ${lat}, ${lng}) as id`).then((r) => r[0]?.id ?? '');
const open = async (who: string) => as<{ id: string; distance_m: number; rounded_lat: number; rounded_lng: number }>(db, who, 'select * from public.open_requests_for_vendor()');

describe('Request now: creating and finding requests', () => {
  it('a customer can request an instant service; the provider sees only a rounded area', async () => {
    const id = await request();
    const seen = await open(ID.vendorA);
    expect(seen.map((r) => r.id)).toEqual([id]);
    expect(seen[0]).toMatchObject({ rounded_lat: 13.76, rounded_lng: 100.5 });
    expect(JSON.stringify(seen)).not.toContain('13.7563');
    expect(await as(db, ID.vendorA, 'select * from service_requests')).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select * from request_private_location')).toHaveLength(0);
    expect(await as(db, ID.custA, 'select * from request_private_location')).toHaveLength(1);
  });
  it('only customers, only instant categories, only valid input', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).toContain('only customers');
    expect(await errorOf(db, 'anon', `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_CLEAN}', '', null, 'cash', 13.7, 100.5)`)).toContain('cannot be requested instantly');
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 99, 100.5)`)).toContain('invalid location');
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '${'x'.repeat(501)}', null, 'cash', 13.7, 100.5)`)).not.toBeNull();
  });
  it('at most three open requests per customer', async () => {
    await request(); await request(); await request();
    expect(await errorOf(db, ID.custA, `select public.create_request('${CAT_PLUMB}', '', null, 'cash', 13.7, 100.5)`)).toContain('too many open requests');
  });
  it('providers who are offline, in another franchise, another category, or too far never see it', async () => {
    await request();
    expect(await open(ID.vendorA2)).toHaveLength(0);            // offline
    expect(await open(ID.vendorB)).toHaveLength(0);             // other franchise
    await su(`update vendors set category_id = null where id = '${ID.vendorA}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);             // no category
    await su(`update vendors set category_id = '${CAT_PLUMB}', lat = 14.5 where id = '${ID.vendorA}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);             // ~86 km away
    expect(await open(ID.custA)).toHaveLength(0);               // not a provider
  });
  it('the search widens over time: 3 km, then 5 km, then 10 km, and the request expires', async () => {
    const id = await request(); // provider A is about 1.4 km away from the rounded point
    await su(`update vendors set lat = 13.80 where id = '${ID.vendorA}'`); // ~4.4 km north
    expect(await open(ID.vendorA)).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '3 minutes', expires_at = now() + interval '7 minutes' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(1);
    await su(`update vendors set lat = 13.84 where id = '${ID.vendorA}'`); // ~8.9 km
    expect(await open(ID.vendorA)).toHaveLength(0);
    await su(`update service_requests set created_at = now() - interval '5 minutes', expires_at = now() + interval '5 minutes' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(1);
    await su(`update service_requests set expires_at = now() - interval '1 second' where id = '${id}'`);
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
});

describe('Request now: offers and choosing', () => {
  const respond = (who: string, id: string, price = 45000, eta = 20) => as<{ r: string }>(db, who, `select public.respond_to_request('${id}', ${price}, ${eta}) as r`);

  it('a provider answers with price and arrival time; the customer sees offers cheapest first with distance', async () => {
    const id = await request();
    await su(`update vendors set online = true, lat = 13.77, lng = 100.5 where id = '${ID.vendorA2}'`);
    await respond(ID.vendorA, id, 45000, 20);
    await respond(ID.vendorA2, id, 30000, 40);
    const offers = await as<{ shop_name: string; price_minor: number; eta_minutes: number; distance_m: number }>(db, ID.custA, `select * from public.request_offers_for('${id}')`);
    expect(offers.map((o) => [o.shop_name, o.price_minor, o.eta_minutes])).toEqual([['Shop A2 (offline)', 30000, 40], ['Shop A', 45000, 20]]);
    expect(offers.every((o) => o.distance_m > 0)).toBe(true);
    expect(await as(db, ID.custA2, `select * from public.request_offers_for('${id}')`)).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select id from request_offers')).toHaveLength(1);
  });
  it('answering again updates the same offer; bad numbers and closed requests are refused', async () => {
    const id = await request();
    await respond(ID.vendorA, id, 45000, 20);
    await respond(ID.vendorA, id, 40000, 15);
    expect(Number((await db.query<{ n: string }>(`select count(*) n from request_offers`)).rows[0]?.n)).toBe(1);
    expect((await db.query<{ p: number }>(`select price_minor p from request_offers`)).rows[0]?.p).toBe(40000);
    expect(await errorOf(db, ID.vendorA, `select public.respond_to_request('${id}', -1, 20)`)).toContain('invalid price');
    expect(await errorOf(db, ID.vendorA, `select public.respond_to_request('${id}', 100, 0)`)).toContain('invalid arrival time');
    expect(await errorOf(db, ID.vendorA2, `select public.respond_to_request('${id}', 100, 20)`)).toContain('no longer open');
    expect(await errorOf(db, ID.custA, `select public.respond_to_request('${id}', 100, 20)`)).not.toBeNull();
  });
  it('choosing an offer creates an accepted order at exactly that price, with the exact location and a chat', async () => {
    const id = await request();
    const [{ r: offerId } = { r: '' }] = await respond(ID.vendorA, id, 45000, 20);
    const [{ o } = { o: '' }] = await as<{ o: string }>(db, ID.custA, `select public.choose_request_offer('${offerId}') as o`);
    const order = (await db.query<Record<string, unknown>>(`select * from orders where id = '${o}'`)).rows[0];
    expect(order).toMatchObject({ status: 'accepted', locked_price_minor: 45000, vendor_id: ID.vendorA, customer_id: ID.custA, rounded_lat: 13.76 });
    expect((await db.query<Record<string, unknown>>(`select title, price_minor from order_items where order_id = '${o}'`)).rows[0]).toMatchObject({ title: 'Plumbing: Leaking tap', price_minor: 45000 });
    expect(await as(db, ID.vendorA, `select lat from order_private_location where order_id = '${o}'`)).toEqual([{ lat: 13.7563 }]);
    expect(await as(db, ID.vendorA, `select 1 from conversations where order_id = '${o}'`)).toHaveLength(1);
    expect(await as(db, ID.vendorA, 'select 1 from service_requests')).toHaveLength(0);
    expect((await db.query<{ status: string }>(`select status from service_requests where id = '${id}'`)).rows[0]?.status).toBe('matched');
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
  it('other offers are declined, an offer cannot be chosen twice, and only the owner can choose', async () => {
    const id = await request();
    await su(`update vendors set online = true, lat = 13.77, lng = 100.5 where id = '${ID.vendorA2}'`);
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    const [{ r: b } = { r: '' }] = await respond(ID.vendorA2, id);
    expect(await errorOf(db, ID.custA2, `select public.choose_request_offer('${a}')`)).toContain('offer not found');
    expect(await errorOf(db, ID.vendorA, `select public.choose_request_offer('${a}')`)).toContain('offer not found');
    await as(db, ID.custA, `select public.choose_request_offer('${a}')`);
    expect(await errorOf(db, ID.custA, `select public.choose_request_offer('${b}')`)).toContain('no longer open');
    const statuses = (await db.query<{ status: string }>(`select status from request_offers order by status`)).rows.map((r) => r.status);
    expect(statuses).toEqual(['chosen', 'declined']);
  });
  it('an expired or cancelled request cannot be chosen; cancelling declines the offers', async () => {
    const id = await request();
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    await su(`update service_requests set expires_at = now() - interval '1 second' where id = '${id}'`);
    expect(await errorOf(db, ID.custA, `select public.choose_request_offer('${a}')`)).toContain('no longer open');
    const id2 = await request();
    await respond(ID.vendorA, id2);
    await as(db, ID.custA, `select public.cancel_request('${id2}')`);
    expect((await db.query<{ s: string }>(`select status s from request_offers where request_id = '${id2}'`)).rows[0]?.s).toBe('declined');
    expect(await errorOf(db, ID.custA2, `select public.cancel_request('${id2}')`)).toContain('request not found');
    expect(await open(ID.vendorA)).toHaveLength(0);
  });
  it('a provider can withdraw their offer, and it disappears for the customer', async () => {
    const id = await request();
    const [{ r: a } = { r: '' }] = await respond(ID.vendorA, id);
    const mine = await as<{ my_offer_id: string | null; my_offer_status: string | null }>(db, ID.vendorA, 'select my_offer_id, my_offer_status from public.open_requests_for_vendor()');
    expect(mine).toEqual([{ my_offer_id: a, my_offer_status: 'offered' }]);
    await as(db, ID.vendorA, `select public.withdraw_request_offer('${a}')`);
    expect(await as(db, ID.custA, `select * from public.request_offers_for('${id}')`)).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA2, `select public.withdraw_request_offer('${a}')`)).toContain('offer not found');
  });
  it('requests and offers cannot be written to directly', async () => {
    expect(await errorOf(db, ID.custA, `insert into service_requests (franchise_id, customer_id, category_id, rounded_lat, rounded_lng) values ('${ID.fA}','${ID.custA}','${CAT_PLUMB}',1,1)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into request_offers (request_id, franchise_id, vendor_id, price_minor, eta_minutes) values (gen_random_uuid(),'${ID.fA}','${ID.vendorA}',1,1)`)).not.toBeNull();
  });
});

describe('proof photos', () => {
  const photo = (who: string, path: string, kind = 'proof') => errorOf(db, who, `select public.add_order_photo('${ID.orderA}', '${kind}', '${path}', 13.7, 100.5)`);
  const start = () => advance('accepted', 'started');

  it('only the provider, only after arriving, only inside the order folder', async () => {
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).toContain('once you have arrived');
    await start();
    expect(await photo(ID.custA, `${ID.orderA}/a.jpg`)).toContain('only the provider');
    expect(await photo(ID.vendorA2, `${ID.orderA}/a.jpg`)).toContain('only the provider');
    expect(await photo(ID.vendorA, `${ID.orderB}/a.jpg`)).toContain('invalid photo path');
    expect(await photo(ID.vendorA, `../a.jpg`)).toContain('invalid photo path');
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).toBeNull();
    expect(await photo(ID.vendorA, `${ID.orderA}/a.jpg`)).not.toBeNull(); // same file twice
  });
  it('the proof count follows the proof photos only and cannot be set by hand', async () => {
    await start();
    await photo(ID.vendorA, `${ID.orderA}/b.jpg`, 'before');
    expect((await db.query<{ c: number }>(`select proof_photo_count c from orders where id = '${ID.orderA}'`)).rows[0]?.c).toBe(0);
    await photo(ID.vendorA, `${ID.orderA}/p.jpg`, 'proof');
    expect((await db.query<{ c: number }>(`select proof_photo_count c from orders where id = '${ID.orderA}'`)).rows[0]?.c).toBe(1);
    expect(await errorOf(db, ID.vendorA, `update orders set proof_photo_count = 9 where id = '${ID.orderA}'`)).toContain('counted from uploads');
    expect(await errorOf(db, ID.custA, `update orders set proof_photo_count = 9 where id = '${ID.orderA}'`)).not.toBeNull();
  });
  it('both sides see the photos, nobody else does, nobody writes directly', async () => {
    await start();
    await photo(ID.vendorA, `${ID.orderA}/p.jpg`);
    expect(await as(db, ID.custA, 'select path from order_photos')).toHaveLength(1);
    expect(await as(db, ID.vendorA, 'select path from order_photos')).toHaveLength(1);
    expect(await as(db, ID.custA2, 'select path from order_photos')).toHaveLength(0);
    expect(await as(db, ID.vendorB, 'select path from order_photos')).toHaveLength(0);
    expect(await as(db, ID.staffA, 'select path from order_photos')).toHaveLength(1);
    expect(await errorOf(db, ID.vendorA, `insert into order_photos (order_id, franchise_id, kind, path, taken_by) values ('${ID.orderA}','${ID.fA}','proof','${ID.orderA}/x.jpg','${ID.vendorA}')`)).not.toBeNull();
  });
  it('storage: the provider uploads into the order folder, the customer can only read; strangers get nothing', async () => {
    const ins = (who: string, name: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name) values ('order-photos', '${name}')`);
    expect(await ins(ID.vendorA, `${ID.orderA}/p.jpg`)).toBeNull();
    expect(await ins(ID.custA, `${ID.orderA}/c.jpg`)).not.toBeNull();
    expect(await ins(ID.vendorA, `${ID.orderB}/p.jpg`)).not.toBeNull();
    expect(await ins(ID.vendorA, `not-a-uuid/p.jpg`)).not.toBeNull();
    const read = (who: string) => as(db, who, `select 1 from storage.objects where bucket_id = 'order-photos'`);
    expect(await read(ID.custA)).toHaveLength(1);
    expect(await read(ID.vendorA)).toHaveLength(1);
    expect(await read(ID.custA2)).toHaveLength(0);
    expect(await read(ID.vendorB)).toHaveLength(0);
    expect(await read('anon')).toHaveLength(0);
  });
});

describe('chat photos', () => {
  const send = (who: string, extra: string, body = '') => errorOf(db, who, `insert into messages (conversation_id, sender_id, body, image_path) values ('${ID.conv}','${who}','${body}',${extra})`);
  it('a member can send a photo with or without text; the path must be inside the chat folder', async () => {
    expect(await send(ID.custA, `'${ID.conv}/a.jpg'`)).toBeNull();
    expect(await send(ID.vendorA, `'${ID.conv}/b.jpg'`, 'here')).toBeNull();
    expect(await send(ID.custA, `'${ID.orderA}/a.jpg'`)).toContain('invalid photo path');
    expect(await send(ID.custA, `'../a.jpg'`)).toContain('invalid photo path');
    expect(await send(ID.custA, 'null')).not.toBeNull(); // empty text without a photo is still refused
  });
  it('storage: only chat members read or write the chat folder', async () => {
    const ins = (who: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name) values ('chat-photos', '${ID.conv}/p.jpg')`);
    expect(await ins(ID.custA)).toBeNull();
    expect(await ins(ID.vendorA)).toBeNull();
    expect(await ins(ID.custA2)).not.toBeNull();
    expect(await as(db, ID.vendorA, `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(2);
    expect(await as(db, ID.custA2, `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(0);
    expect(await as(db, 'anon', `select 1 from storage.objects where bucket_id = 'chat-photos'`)).toHaveLength(0);
  });
});

describe('live tracking', () => {
  it('the live location row is removed as soon as the provider arrives, cancels, or the order ends', async () => {
    await advance('accepted', 'on_the_way');
    await as(db, ID.vendorA, `update vendor_live_location set lat = 13.71 where order_id = '${ID.orderA}'`);
    expect(await as(db, ID.custA, 'select lat from vendor_live_location')).toEqual([{ lat: 13.71 }]);
    await as(db, ID.vendorA, `update orders set status = 'arrived' where id = '${ID.orderA}'`);
    expect((await db.query(`select 1 from vendor_live_location where order_id = '${ID.orderA}'`)).rows).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA, `insert into vendor_live_location (order_id, lat, lng) values ('${ID.orderA}', 1, 1)`)).not.toBeNull();
  });
  it('only the provider of that order writes the location, only the customer reads it, only while on the way', async () => {
    await advance('accepted', 'on_the_way');
    expect(await as(db, ID.custA2, 'select 1 from vendor_live_location')).toHaveLength(0);
    expect(await as(db, ID.vendorA2, `update vendor_live_location set lat = 1 returning 1`)).toHaveLength(0);
    expect(await as(db, ID.custA, `update vendor_live_location set lat = 1 returning 1`)).toHaveLength(0);
  });
});

describe('idle providers', () => {
  it('go offline after the idle time, unless their heartbeat keeps arriving', async () => {
    await su(`update vendors set online = true where id = '${ID.vendorA2}'`);
    await su(`update vendors set last_seen_at = now() - interval '2 hours' where id in ('${ID.vendorA}', '${ID.vendorA2}')`);
    await as(db, ID.vendorA, 'select public.vendor_heartbeat()');
    const n = await db.query<{ n: number }>('select app.expire_idle_vendors(30) as n');
    expect(n.rows[0]?.n).toBe(1);
    const state = (await db.query<{ id: string; online: boolean }>('select id, online from vendors where id in ($1, $2)', [ID.vendorA, ID.vendorA2])).rows;
    expect(state.find((r) => r.id === ID.vendorA)?.online).toBe(true);
    expect(state.find((r) => r.id === ID.vendorA2)?.online).toBe(false);
  });
  it('nobody can call the expiry function from an app', async () => {
    expect(await errorOf(db, ID.vendorA, 'select app.expire_idle_vendors(0)')).not.toBeNull();
  });
});
''')

p.replace_once("packages/db-tests/src/security.test.ts", r'''    await as(db, ID.vendorA, `update orders set status = 'started' where id = '${ID.orderA}'`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toMatch(/proof photo required/);
    await as(db, ID.vendorA, `update orders set proof_photo_count = 1 where id = '${ID.orderA}'`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${ID.orderA}'`)).toMatch(/illegal order transition/);
''', r'''    await as(db, ID.vendorA, `update orders set status = 'started' where id = '${ID.orderA}'`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toMatch(/proof photo required/);
    expect(await errorOf(db, ID.vendorA, `update orders set proof_photo_count = 1 where id = '${ID.orderA}'`)).toMatch(/counted from uploads/);
    await as(db, ID.vendorA, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p1.jpg', 13.7, 100.5)`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${ID.orderA}'`)).toMatch(/illegal order transition/);
''')

p.replace_once("packages/supabase/src/chat.ts", r'''  },

  async markRead(conversationId: string, userId: string): Promise<void> {
    await client.from('conversation_members').update({ last_read_at: new Date().toISOString() }).eq('conversation_id', conversationId).eq('user_id', userId);
''', r'''  },

  /** Sends a photo that is already uploaded to the chat folder, with an optional caption. */
  async sendImage(conversationId: string, senderId: string, path: string, caption = ''): Promise<ApiResult<MessageView>> {
    const text = caption.trim();
    if (text.length > MAX_MESSAGE_LENGTH) return { ok: false, message: `Messages can be up to ${MAX_MESSAGE_LENGTH} characters` };
    const { data, error } = await client.from('messages').insert({ conversation_id: conversationId, sender_id: senderId, body: text, image_path: path }).select('*').single();
    if (error) return failed(error);
    const row = MessageRowSchema.safeParse(data);
    return row.success ? ok(toMessageView(row.data)) : unexpected();
  },

  async markRead(conversationId: string, userId: string): Promise<void> {
    await client.from('conversation_members').update({ last_read_at: new Date().toISOString() }).eq('conversation_id', conversationId).eq('user_id', userId);
''')

p.replace_once("packages/supabase/src/hooks.ts", r'''import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { seedCategories, type CategoryInfo, type MessageView, type OrderView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createShopApi, type ShopApi } from './shop';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi };

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
''', r'''import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { seedCategories, type CategoryInfo, type MessageView, type OpenRequestView, type OrderView, type RequestOfferView, type RequestView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createShopApi, type ShopApi } from './shop';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';
import { createRequestsApi, type RequestsApi } from './requests';
import { createPhotosApi, type OrderPhoto, type PhotosApi } from './photos';
import { createTrackingApi, type LiveLocation, type TrackingApi } from './tracking';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi };

const REQUEST_POLL_MS = 4000;
const OPEN_REQUESTS_POLL_MS = 8000;

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
''')
p.replace_once("packages/supabase/src/hooks.ts", r'''  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client) } : null), [client]);
  };

''', r'''  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client) } : null), [client]);
  };

''')
p.replace_once("packages/supabase/src/hooks.ts", r'''      return null;
    }, [apis, userId, conversationId, add]);
    return { messages, send, error, userId };
  };

''', r'''      return null;
    }, [apis, userId, conversationId, add]);
    /** Uploads a photo from this device and sends it as a message. Resolves to an error message, or null when sent. */
    const sendPhoto = useCallback(async (uri: string): Promise<string | null> => {
      if (!apis || !userId) return 'Please sign in first';
      const up = await apis.photos.uploadChatPhoto(conversationId, uri);
      if (!up.ok) return up.message;
      const r = await apis.chat.sendImage(conversationId, userId, up.data);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    /** Turns a stored photo path into a link the picture can load from. */
    const photoUrl = useCallback(async (path: string): Promise<string | null> => (apis ? apis.photos.chatPhotoUrl(path) : null), [apis]);
    return { messages, send, sendPhoto, photoUrl, error, userId };
  };

''')
p.replace_once("packages/supabase/src/hooks.ts", r'''  };

  return { useApis, useOrders, useOrderDetail, useChat, useCategories };
};
''', r'''  };

  /** One "Request now" for the customer: the request and the offers coming in, refreshed live and by polling as a safety net. */
  const useRequest = (requestId: string) => {
    const apis = useApis();
    const [request, setRequest] = useState<RequestView | null>(null);
    const [offers, setOffers] = useState<RequestOfferView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const [r, o] = await Promise.all([apis.requests.getRequest(requestId), apis.requests.offersFor(requestId)]);
      if (r.ok) { setRequest(r.data); setError(null); } else setError(r.message);
      if (o.ok) setOffers(o.data);
    }, [apis, requestId]);
    useEffect(() => {
      void reload();
      if (!apis) return undefined;
      const stop = apis.requests.subscribe(requestId, () => { void reload(); });
      const timer = setInterval(() => { void reload(); }, REQUEST_POLL_MS);
      return () => { stop(); clearInterval(timer); };
    }, [apis, requestId, reload]);
    return { request, offers, error, reload, apis };
  };

  /** For providers: requests near them that they can answer, refreshed by polling. */
  const useOpenRequests = (enabled: boolean) => {
    const apis = useApis();
    const [requests, setRequests] = useState<OpenRequestView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.requests.openForVendor();
      if (r.ok) { setRequests(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => {
      if (!enabled) { setRequests([]); return undefined; }
      void reload();
      const timer = setInterval(() => { void reload(); }, OPEN_REQUESTS_POLL_MS);
      return () => clearInterval(timer);
    }, [enabled, reload]);
    return { requests, error, reload, apis };
  };

  /** The provider's live position for an order, or null when none is shared. */
  const useVendorLocation = (orderId: string, enabled: boolean) => {
    const apis = useApis();
    const [location, setLocation] = useState<LiveLocation | null>(null);
    useEffect(() => {
      if (!apis || !enabled) { setLocation(null); return undefined; }
      let alive = true;
      void apis.tracking.getLocation(orderId).then((r) => { if (alive && r.ok) setLocation(r.data); });
      const stop = apis.tracking.subscribe(orderId, (l) => { if (alive) setLocation(l); });
      return () => { alive = false; stop(); };
    }, [apis, orderId, enabled]);
    return location;
  };

  /** Photos on an order (proof, before, after), refreshed with the order. */
  const useOrderPhotos = (orderId: string) => {
    const apis = useApis();
    const [photos, setPhotos] = useState<OrderPhoto[]>([]);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.photos.listOrderPhotos(orderId);
      if (r.ok) setPhotos(r.data);
    }, [apis, orderId]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { photos, reload, apis };
  };

  return { useApis, useOrders, useOrderDetail, useChat, useCategories, useRequest, useOpenRequests, useVendorLocation, useOrderPhotos };
};
''')

p.replace_once("packages/supabase/src/index.ts", r'''export * from './hooks';
export * from './shop';
''', r'''export * from './hooks';
export * from './shop';
export * from './requests';
export * from './photos';
export * from './tracking';
''')

p.replace_once("packages/supabase/src/orders.ts", r'''      .on('postgres_changes', { event: '*', schema: 'public', table: 'orders' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_extras' }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
''', r'''      .on('postgres_changes', { event: '*', schema: 'public', table: 'orders' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_extras' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_photos' }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
''')

p.create("packages/supabase/src/phase5.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPhotosApi, MAX_PHOTO_BYTES } from './photos';
import { createRequestsApi } from './requests';
import { createTrackingApi } from './tracking';

const ID = '123e4567-e89b-12d3-a456-426614174001';
type Res = { data?: unknown; error?: { message: string } | null };

/** Client stand-in: rpc and table calls resolve to the queued result; storage is a spy. */
const fake = (res: Res, storage: Record<string, unknown> = {}) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop === 'then') return (r: (v: unknown) => void) => r(done);
      return (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); };
    },
  };
  const base = new Proxy(chain, handler) as unknown as Record<string, unknown>;
  const rpc = (name: string, args: unknown) => { spy('rpc', name, args); return Promise.resolve(done); };
  const client = { ...base, from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc, storage: { from: () => storage }, channel: vi.fn(), removeChannel: vi.fn() } as unknown as SupabaseClient;
  return { client, spy };
};

describe('requests api', () => {
  it('rejects an invalid answer before calling the server', async () => {
    const { client, spy } = fake({ data: ID });
    const r = await createRequestsApi(client).respond(ID, -5, 10);
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('sends a valid answer to respond_to_request', async () => {
    const { client, spy } = fake({ data: ID });
    const r = await createRequestsApi(client).respond(ID, 35000, 15);
    expect(r).toEqual({ ok: true, data: ID });
    expect(spy).toHaveBeenCalledWith('rpc', 'respond_to_request', { p_request: ID, p_price_minor: 35000, p_eta_minutes: 15 });
  });
  it('turns a server error into a friendly message', async () => {
    const { client } = fake({ error: { message: 'request is no longer open' } });
    const r = await createRequestsApi(client).chooseOffer(ID);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.message.length).toBeGreaterThan(0);
  });
  it('treats an unexpected offers payload as an error, not as an empty list', async () => {
    const { client } = fake({ data: [{ nonsense: true }] });
    expect((await createRequestsApi(client).offersFor(ID)).ok).toBe(false);
  });
  it('lists nothing when there are no offers', async () => {
    const { client } = fake({ data: [] });
    expect(await createRequestsApi(client).offersFor(ID)).toEqual({ ok: true, data: [] });
  });
});

describe('photos api', () => {
  const bucket = (uploadError: unknown = null) => ({ upload: vi.fn().mockResolvedValue({ error: uploadError }), remove: vi.fn().mockResolvedValue({}) });
  it('refuses an empty or oversized photo without uploading', async () => {
    const b = bucket();
    const { client } = fake({}, b);
    expect((await createPhotosApi(client, async () => new ArrayBuffer(0)).uploadChatPhoto(ID, 'x')).ok).toBe(false);
    expect((await createPhotosApi(client, async () => new ArrayBuffer(MAX_PHOTO_BYTES + 1)).uploadChatPhoto(ID, 'x')).ok).toBe(false);
    expect(b.upload).not.toHaveBeenCalled();
  });
  it('uploads under the conversation folder', async () => {
    const b = bucket();
    const { client } = fake({}, b);
    const r = await createPhotosApi(client, async () => new ArrayBuffer(10)).uploadChatPhoto(ID, 'x');
    expect(r.ok && r.data.startsWith(`${ID}/`)).toBe(true);
  });
  it('removes the file again when the server refuses to record an order photo', async () => {
    const b = bucket();
    const { client } = fake({ error: { message: 'photos can be added once the provider has arrived' } }, b);
    const r = await createPhotosApi(client, async () => new ArrayBuffer(10)).uploadOrderPhoto(ID, 'proof', 'x', null);
    expect(r.ok).toBe(false);
    expect(b.remove).toHaveBeenCalledTimes(1);
  });
  it('reports a readable message when the file cannot be read', async () => {
    const { client } = fake({}, bucket());
    const r = await createPhotosApi(client, async () => { throw new Error('nope'); }).uploadChatPhoto(ID, 'x');
    expect(r.ok).toBe(false);
  });
});

describe('tracking api', () => {
  it('refuses impossible coordinates', async () => {
    const { client, spy } = fake({});
    expect((await createTrackingApi(client).pushLocation(ID, 120, 0)).ok).toBe(false);
    expect((await createTrackingApi(client).pushLocation(ID, Number.NaN, 0)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('returns null when no location is shared, and the position when there is one', async () => {
    expect(await createTrackingApi(fake({ data: null }).client).getLocation(ID)).toEqual({ ok: true, data: null });
    const r = await createTrackingApi(fake({ data: { lat: 13.7, lng: 100.5, updated_at: '2026-12-10T08:00:00Z' } }).client).getLocation(ID);
    expect(r).toEqual({ ok: true, data: { lat: 13.7, lng: 100.5, updatedAtMs: Date.parse('2026-12-10T08:00:00Z') } });
  });
});
''')

p.create("packages/supabase/src/photos.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { OrderPhotoRowSchema, toOrderPhotoView, type OrderPhotoView } from '@lelelolo/types';
import { failed, ok, type ApiResult } from './result';

export const ORDER_PHOTO_BUCKET = 'order-photos';
export const CHAT_PHOTO_BUCKET = 'chat-photos';
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const SIGNED_URL_SECONDS = 60 * 60;

export type ReadFile = (uri: string) => Promise<ArrayBuffer>;
export const readWithFetch: ReadFile = async (uri) => (await fetch(uri)).arrayBuffer();
export type PhotoKind = 'before' | 'after' | 'proof';
export type OrderPhoto = OrderPhotoView & { url: string | null };

const fileName = (): string => `${Date.now()}-${Math.random().toString(36).slice(2, 10)}.jpg`;

/** Photos for orders (proof, before, after) and for chat. Both buckets are private: pictures are shown through short-lived links. */
export const createPhotosApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => {
  const upload = async (bucket: string, folder: string, uri: string): Promise<ApiResult<string>> => {
    let bytes: ArrayBuffer;
    try { bytes = await readFile(uri); } catch { return { ok: false, message: 'Could not read that photo. Please take or pick it again' }; }
    if (bytes.byteLength === 0) return { ok: false, message: 'That photo is empty. Please pick another' };
    if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: 'That photo is too large (5 MB at most)' };
    const path = `${folder}/${fileName()}`;
    const r = await client.storage.from(bucket).upload(path, bytes, { contentType: 'image/jpeg' });
    if (r.error) return { ok: false, message: 'The photo could not be uploaded. Check your connection and try again' };
    return ok(path);
  };

  const signedUrls = async (bucket: string, paths: readonly string[]): Promise<Map<string, string>> => {
    const urls = new Map<string, string>();
    if (paths.length === 0) return urls;
    const { data } = await client.storage.from(bucket).createSignedUrls([...paths], SIGNED_URL_SECONDS);
    for (const item of data ?? []) if (item.path && item.signedUrl) urls.set(item.path, item.signedUrl);
    return urls;
  };

  return {
    /** The provider adds a photo to an order. The server stamps who took it and counts proof photos. */
    async uploadOrderPhoto(orderId: string, kind: PhotoKind, uri: string, at: { lat: number; lng: number } | null): Promise<ApiResult<null>> {
      const up = await upload(ORDER_PHOTO_BUCKET, orderId, uri);
      if (!up.ok) return up;
      const { error } = await client.rpc('add_order_photo', { p_order: orderId, p_kind: kind, p_path: up.data, p_lat: at?.lat ?? null, p_lng: at?.lng ?? null });
      if (error) {
        void client.storage.from(ORDER_PHOTO_BUCKET).remove([up.data]); // do not leave an unrecorded file behind
        return failed(error);
      }
      return ok(null);
    },

    async listOrderPhotos(orderId: string): Promise<ApiResult<OrderPhoto[]>> {
      const { data, error } = await client.from('order_photos').select('id, order_id, kind, path, taken_at, lat, lng').eq('order_id', orderId).order('taken_at');
      if (error) return failed(error);
      const rows = z.array(OrderPhotoRowSchema).safeParse(data);
      if (!rows.success) return { ok: false, message: 'Something went wrong. Please try again' };
      const views = rows.data.map(toOrderPhotoView);
      const urls = await signedUrls(ORDER_PHOTO_BUCKET, views.map((v) => v.path));
      return ok(views.map((v) => ({ ...v, url: urls.get(v.path) ?? null })));
    },

    uploadChatPhoto: (conversationId: string, uri: string): Promise<ApiResult<string>> => upload(CHAT_PHOTO_BUCKET, conversationId, uri),

    async chatPhotoUrl(path: string): Promise<string | null> {
      return (await signedUrls(CHAT_PHOTO_BUCKET, [path])).get(path) ?? null;
    },
  };
};
export type PhotosApi = ReturnType<typeof createPhotosApi>;
''')

p.create("packages/supabase/src/requests.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  AnswerSchema, NewRequestSchema, OfferRowSchema, OpenRequestRowSchema, RequestRowSchema, createRequestRpcArgs, toOfferView, toOpenRequestView, toRequestView,
  type NewRequest, type OpenRequestView, type RequestOfferView, type RequestView,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Request now. The database decides who sees what; this calls it and tidies the answers. */
export const createRequestsApi = (client: SupabaseClient) => ({
  // ----- customer -----
  async createRequest(input: NewRequest): Promise<ApiResult<string>> {
    const parsed = NewRequestSchema.safeParse(input);
    if (!parsed.success) return { ok: false, message: parsed.error.issues[0]?.message ?? 'Check your request and try again' };
    const { data, error } = await client.rpc('create_request', createRequestRpcArgs(parsed.data));
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async getRequest(id: string): Promise<ApiResult<RequestView | null>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('id', id).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = RequestRowSchema.safeParse(data);
    return row.success ? ok(toRequestView(row.data)) : unexpected();
  },

  async offersFor(requestId: string): Promise<ApiResult<RequestOfferView[]>> {
    const { data, error } = await client.rpc('request_offers_for', { p_request: requestId });
    if (error) return failed(error);
    const rows = z.array(OfferRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOfferView)) : unexpected();
  },

  /** Picks one offer. Resolves to the new order's id. */
  async chooseOffer(offerId: string): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('choose_request_offer', { p_offer: offerId });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async cancelRequest(requestId: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('cancel_request', { p_request: requestId });
    return error ? failed(error) : ok(null);
  },

  // ----- provider -----
  async openForVendor(): Promise<ApiResult<OpenRequestView[]>> {
    const { data, error } = await client.rpc('open_requests_for_vendor');
    if (error) return failed(error);
    const rows = z.array(OpenRequestRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOpenRequestView)) : unexpected();
  },

  async respond(requestId: string, priceMinor: number, etaMinutes: number): Promise<ApiResult<string>> {
    const parsed = AnswerSchema.safeParse({ priceMinor, etaMinutes });
    if (!parsed.success) return { ok: false, message: parsed.error.issues[0]?.message ?? 'Check the price and time' };
    const { data, error } = await client.rpc('respond_to_request', { p_request: requestId, p_price_minor: parsed.data.priceMinor, p_eta_minutes: parsed.data.etaMinutes });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async withdraw(offerId: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('withdraw_request_offer', { p_offer: offerId });
    return error ? failed(error) : ok(null);
  },

  /** Calls onChange when this request or its offers change. Returns the function that stops listening. */
  subscribe(requestId: string, onChange: () => void): () => void {
    const channel = client
      .channel(`request-${requestId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'request_offers', filter: `request_id=eq.${requestId}` }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'service_requests', filter: `id=eq.${requestId}` }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type RequestsApi = ReturnType<typeof createRequestsApi>;
''')

p.replace_once("packages/supabase/src/shop.ts", r'''const isUuid = (v: string | null): v is string => v !== null && z.string().uuid().safeParse(v).success;

export type ReadFile = (uri: string) => Promise<ArrayBuffer>;
const readWithFetch: ReadFile = async (uri) => (await fetch(uri)).arrayBuffer();

export type ShopStatus = { approval: ApprovalState; online: boolean };
''', r'''const isUuid = (v: string | null): v is string => v !== null && z.string().uuid().safeParse(v).success;

import { readWithFetch, type ReadFile } from './photos';

export type ShopStatus = { approval: ApprovalState; online: boolean };
''')
p.replace_once("packages/supabase/src/shop.ts", r'''  },

  async setOnline(userId: string, online: boolean): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ online }).eq('id', userId);
''', r'''  },

  /** Tells the server this provider is still around, so they are not set offline for being idle. */
  async heartbeat(): Promise<void> {
    await client.rpc('vendor_heartbeat');
  },

  async setOnline(userId: string, online: boolean): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ online }).eq('id', userId);
''')

p.create("packages/supabase/src/tracking.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { failed, ok, unexpected, type ApiResult } from './result';

export type LiveLocation = { lat: number; lng: number; updatedAtMs: number };
const Row = z.object({ lat: z.number(), lng: z.number(), updated_at: z.string() });
const toLive = (r: z.infer<typeof Row>): LiveLocation => ({ lat: r.lat, lng: r.lng, updatedAtMs: Date.parse(r.updated_at) });

/**
 * The provider's live location for one order. The database only accepts and shows it while the order is "on the way"
 * and deletes it the moment the order moves on, so nothing here needs to enforce that again.
 */
export const createTrackingApi = (client: SupabaseClient) => ({
  async pushLocation(orderId: string, lat: number, lng: number): Promise<ApiResult<null>> {
    if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return { ok: false, message: 'Invalid location' };
    const { error } = await client.from('vendor_live_location').upsert({ order_id: orderId, lat, lng, updated_at: new Date().toISOString() }, { onConflict: 'order_id' });
    return error ? failed(error) : ok(null);
  },

  /** The latest position, or null when none is shared (not on the way yet, or already arrived). */
  async getLocation(orderId: string): Promise<ApiResult<LiveLocation | null>> {
    const { data, error } = await client.from('vendor_live_location').select('lat, lng, updated_at').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = Row.safeParse(data);
    return row.success ? ok(toLive(row.data)) : unexpected();
  },

  subscribe(orderId: string, onLocation: (l: LiveLocation | null) => void): () => void {
    const channel = client
      .channel(`track-${orderId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'vendor_live_location', filter: `order_id=eq.${orderId}` }, (payload) => {
        if (payload.eventType === 'DELETE') { onLocation(null); return; }
        const row = Row.safeParse(payload.new);
        if (row.success) onLocation(toLive(row.data));
      })
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type TrackingApi = ReturnType<typeof createTrackingApi>;
''')

p.replace_once("packages/tokens/src/index.ts", r'''export const fontWeights = { regular: '400', medium: '500', bold: '700' } as const;
export const minHitArea = 44;
export const sizes = { avatar: 96, pin: 44, toggleTrackWidth: 48, toggleTrackHeight: 28, toggleKnob: 22, labelColumn: 64, borderThin: 1, borderThick: 2 } as const;

export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;
''', r'''export const fontWeights = { regular: '400', medium: '500', bold: '700' } as const;
export const minHitArea = 44;
export const sizes = { avatar: 96, pin: 44, toggleTrackWidth: 48, toggleTrackHeight: 28, toggleKnob: 22, labelColumn: 64, photo: 200, borderThin: 1, borderThick: 2 } as const;

export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;
''')

p.replace_once("packages/types/src/index.ts", r'''export * from './rewards';
export * from './seed';
''', r'''export * from './rewards';
export * from './seed';
export * from './tracking';
export * from './request';
export * from './money';
''')

p.create("packages/types/src/money.ts", r'''/** Parses a baht amount typed by a person ("350", "350.5", "1,200.00") into satang without float errors. */
export const bahtToMinor = (input: string): number | null => {
  const cleaned = input.replace(/[,\s฿]/g, '');
  const m = /^(\d+)(?:\.(\d{1,2}))?$/.exec(cleaned);
  if (!m) return null;
  const whole = Number(m[1]);
  const frac = Number((m[2] ?? '').padEnd(2, '0'));
  const minor = whole * 100 + frac;
  return Number.isSafeInteger(minor) ? minor : null;
};

export const minorToBaht = (minor: number): string => (minor / 100).toLocaleString('en-US', { minimumFractionDigits: minor % 100 === 0 ? 0 : 2, maximumFractionDigits: 2 });
''')

p.replace_once("packages/types/src/orderView.ts", r'''});
export const MessageRowSchema = z.object({
  id: z.string().uuid(), conversation_id: z.string().uuid(), sender_id: z.string().uuid(), body: z.string(), created_at: z.string(),
});

export type OrderView = {
''', r'''});
export const MessageRowSchema = z.object({
  id: z.string().uuid(), conversation_id: z.string().uuid(), sender_id: z.string().uuid(), body: z.string(), created_at: z.string(), image_path: z.string().nullable().optional(),
});

/** Proof, before and after photos of an order. `path` lives in the private order-photos bucket. */
export const photoKinds = ['before', 'after', 'proof'] as const;
export const photoLabel: Readonly<Record<(typeof photoKinds)[number], string>> = { before: 'Before', after: 'After', proof: 'Proof of work' };
export const OrderPhotoRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), kind: z.enum(photoKinds), path: z.string(), taken_at: z.string(),
  lat: z.number().nullable(), lng: z.number().nullable(),
});
export type OrderPhotoView = { id: string; kind: (typeof photoKinds)[number]; path: string; takenAtMs: number; lat: number | null; lng: number | null };
export const toOrderPhotoView = (row: z.infer<typeof OrderPhotoRowSchema>): OrderPhotoView => ({ id: row.id, kind: row.kind, path: row.path, takenAtMs: Date.parse(row.taken_at), lat: row.lat, lng: row.lng });

export type OrderView = {
''')
p.replace_once("packages/types/src/orderView.ts", r'''export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
export type MessageView = { id: string; conversationId: string; senderId: string; body: string; createdAtMs: number };

const ms = (iso: string): number => Date.parse(iso);
''', r'''export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
export type MessageView = { id: string; conversationId: string; senderId: string; body: string; imagePath: string | null; createdAtMs: number };

const ms = (iso: string): number => Date.parse(iso);
''')
p.replace_once("packages/types/src/orderView.ts", r'''export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
export const toMessageView = (row: z.infer<typeof MessageRowSchema>): MessageView => ({ id: row.id, conversationId: row.conversation_id, senderId: row.sender_id, body: row.body, createdAtMs: ms(row.created_at) });

// ----- Wording -----
''', r'''export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
export const toMessageView = (row: z.infer<typeof MessageRowSchema>): MessageView => ({ id: row.id, conversationId: row.conversation_id, senderId: row.sender_id, body: row.body, imagePath: row.image_path ?? null, createdAtMs: ms(row.created_at) });

// ----- Wording -----
''')
p.replace_once("packages/types/src/orderView.ts", r'''    [/already decided/i, 'This extra charge was already answered'],
    [/service not found/i, 'That service is no longer offered'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
    [/must be approved before going online/i, 'Your shop must be approved before you can go online'],
''', r'''    [/already decided/i, 'This extra charge was already answered'],
    [/service not found/i, 'That service is no longer offered'],
    [/no longer open/i, 'This request is no longer open'],
    [/no longer available/i, 'That offer is no longer available'],
    [/too many open requests/i, 'You already have 3 open requests. Cancel one to start another'],
    [/cannot be requested instantly/i, 'This service cannot be requested instantly. Open the provider and order instead'],
    [/offer not found|request not found/i, 'That request or offer could not be found'],
    [/invalid arrival time/i, 'Enter the arrival time in minutes, from 1 to 600'],
    [/only customers can make a request/i, 'Only customer accounts can make a request'],
    [/only providers can answer/i, 'Only provider accounts can answer requests'],
    [/photos can be added once/i, 'You can add photos once you have arrived, until the job is done'],
    [/only the provider can add photos/i, 'Only the provider of this order can add photos'],
    [/too many photos/i, 'This order already has the maximum number of photos'],
    [/invalid photo path/i, 'That photo could not be saved. Please pick it again'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
    [/must be approved before going online/i, 'Your shop must be approved before you can go online'],
''')

p.create("packages/types/src/request.ts", r'''import { z } from 'zod';
import { PaymentMethodSchema } from './domain';

/** Request now: how long a request stays open and how the search widens. Mirrors app.request_radius_m in migration 0006. */
export const REQUEST_EXPIRY_MINUTES = 10;
export const REQUEST_MAX_NOTE = 500;
export const REQUEST_MAX_OPEN = 3;

export const requestRadiusMeters = (createdAtMs: number, nowMs: number): number => {
  const age = nowMs - createdAtMs;
  if (age < 2 * 60_000) return 3000;
  if (age < 4 * 60_000) return 5000;
  return 10_000;
};
export const requestSecondsLeft = (expiresAtMs: number, nowMs: number): number => Math.max(0, Math.ceil((expiresAtMs - nowMs) / 1000));
export const formatCountdown = (seconds: number): string => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export const requestStatuses = ['open', 'matched', 'cancelled'] as const;
export const RequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(),
  payment_method: PaymentMethodSchema, status: z.enum(requestStatuses), order_id: z.string().uuid().nullable(),
  created_at: z.string(), expires_at: z.string(),
});
export type RequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  status: (typeof requestStatuses)[number]; orderId: string | null; createdAtMs: number; expiresAtMs: number;
};
export const toRequestView = (r: z.infer<typeof RequestRowSchema>): RequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, paymentMethod: r.payment_method, status: r.status,
  orderId: r.order_id, createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at),
});
/** Open and not yet expired (the database only flips the status when someone chooses or cancels). */
export const isRequestOpen = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): boolean => r.status === 'open' && nowMs < r.expiresAtMs;

/** An offer from a provider, as the customer sees it. */
export const OfferRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string(), price_minor: z.number().int(), eta_minutes: z.number().int(),
  distance_m: z.number().nullable(), created_at: z.string(),
});
export type RequestOfferView = { id: string; vendorId: string; shopName: string; priceMinor: number; etaMinutes: number; distanceM: number | null };
export const toOfferView = (r: z.infer<typeof OfferRowSchema>): RequestOfferView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.shop_name.trim() === '' ? 'Provider' : r.shop_name, priceMinor: r.price_minor, etaMinutes: r.eta_minutes, distanceM: r.distance_m,
});

/** A request as a provider sees it: rounded area only. */
export const OpenRequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(),
  payment_method: PaymentMethodSchema, distance_m: z.number(), created_at: z.string(), expires_at: z.string(),
  my_offer_status: z.enum(['offered', 'chosen', 'declined', 'withdrawn']).nullable(), my_offer_id: z.string().uuid().nullable(),
});
export type OpenRequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  distanceM: number; createdAtMs: number; expiresAtMs: number; myOfferStatus: 'offered' | 'chosen' | 'declined' | 'withdrawn' | null; myOfferId: string | null;
};
export const toOpenRequestView = (r: z.infer<typeof OpenRequestRowSchema>): OpenRequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, paymentMethod: r.payment_method, distanceM: r.distance_m,
  createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at), myOfferStatus: r.my_offer_status, myOfferId: r.my_offer_id,
});

export const NewRequestSchema = z.object({
  categoryId: z.string().uuid('Choose a service'),
  note: z.string().trim().max(REQUEST_MAX_NOTE, `Up to ${REQUEST_MAX_NOTE} characters`),
  budgetMinor: z.number().int().nonnegative().max(100_000_000).nullable(),
  paymentMethod: PaymentMethodSchema,
  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }, { required_error: 'Share your location so providers know which area you are in' }),
});
export type NewRequest = z.infer<typeof NewRequestSchema>;
export const createRequestRpcArgs = (r: NewRequest) => ({
  p_category: r.categoryId, p_note: r.note, p_budget_minor: r.budgetMinor, p_payment: r.paymentMethod, p_lat: r.location.lat, p_lng: r.location.lng,
});

export const AnswerSchema = z.object({
  priceMinor: z.number().int('Enter the price in baht').min(0, 'Enter the price in baht').max(100_000_000),
  etaMinutes: z.number().int('Enter minutes as a whole number').min(1, 'Arrival time is at least 1 minute').max(600, 'Arrival time is at most 600 minutes'),
});
''')

p.replace_once("packages/types/src/seed.ts", r'''// SEED DATA ONLY until categories are loaded from Supabase (admin-managed).
export type CategoryInfo = { id: string; name: string };
export const seedCategories: readonly CategoryInfo[] = [
  { id: '00000000-0000-4000-8000-000000000101', name: 'Plumbing' },
  { id: '00000000-0000-4000-8000-000000000102', name: 'Cleaning' },
  { id: '00000000-0000-4000-8000-000000000103', name: 'Electrician' },
  { id: '00000000-0000-4000-8000-000000000104', name: 'Dentist' },
];
''', r'''// SEED DATA ONLY until categories are loaded from Supabase (admin-managed).
/** `instant` = the category accepts Request now (set by admin). */
export type CategoryInfo = { id: string; name: string; instant?: boolean };
export const seedCategories: readonly CategoryInfo[] = [
  { id: '00000000-0000-4000-8000-000000000101', name: 'Plumbing', instant: true },
  { id: '00000000-0000-4000-8000-000000000102', name: 'Cleaning' },
  { id: '00000000-0000-4000-8000-000000000103', name: 'Electrician', instant: true },
  { id: '00000000-0000-4000-8000-000000000104', name: 'Dentist' },
];
''')

p.create("packages/types/src/tracking.test.ts", r'''import { describe, expect, it } from 'vitest';
import { distanceMeters } from './privacy';
import { etaMinutes, formatAge, formatDistance, locationFreshness } from './tracking';
import { AnswerSchema, NewRequestSchema, createRequestRpcArgs, formatCountdown, isRequestOpen, requestRadiusMeters, requestSecondsLeft, toOfferView } from './request';
import { friendlyOrderError, toMessageView } from './orderView';

const bkk = { lat: 13.7563, lng: 100.5018 };
describe('tracking', () => {
  it('measures distance on the ground', () => {
    expect(distanceMeters(bkk, bkk)).toBe(0);
    const d = distanceMeters(bkk, { lat: 13.7563, lng: 100.5118 }); // 0.01 degrees of longitude at this latitude
    expect(d).toBeGreaterThan(1050); expect(d).toBeLessThan(1100);
    expect(distanceMeters(bkk, { lat: 14.7563, lng: 100.5018 })).toBeCloseTo(111_195, -2);
  });
  it('estimates arrival at city speed, never below 1 minute', () => {
    expect(etaMinutes(0)).toBe(1);
    expect(etaMinutes(416)).toBe(1);
    expect(etaMinutes(5000)).toBe(12);
    expect(etaMinutes(5000, 50)).toBe(6);
  });
  it('words for distance and age', () => {
    expect(formatDistance(3)).toBe('10 m');
    expect(formatDistance(432)).toBe('430 m');
    expect(formatDistance(1540)).toBe('1.5 km');
    expect(formatAge(1000, 4000)).toBe('3 s ago');
    expect(formatAge(0, 125_000)).toBe('2 min ago');
    expect(formatAge(5000, 1000)).toBe('0 s ago');
  });
  it('a location older than a minute is stale', () => {
    expect(locationFreshness(0, 60_000)).toBe('live');
    expect(locationFreshness(0, 60_001)).toBe('stale');
  });
});

describe('request now rules', () => {
  const t0 = 1_000_000;
  it('the search widens 3 km, 5 km, 10 km (same steps as the database)', () => {
    expect(requestRadiusMeters(t0, t0)).toBe(3000);
    expect(requestRadiusMeters(t0, t0 + 119_999)).toBe(3000);
    expect(requestRadiusMeters(t0, t0 + 120_000)).toBe(5000);
    expect(requestRadiusMeters(t0, t0 + 240_000)).toBe(10_000);
  });
  it('countdown and open state', () => {
    expect(requestSecondsLeft(t0 + 61_500, t0)).toBe(62);
    expect(requestSecondsLeft(t0, t0 + 5)).toBe(0);
    expect(formatCountdown(62)).toBe('1:02');
    expect(isRequestOpen({ status: 'open', expiresAtMs: t0 + 1 }, t0)).toBe(true);
    expect(isRequestOpen({ status: 'open', expiresAtMs: t0 }, t0)).toBe(false);
    expect(isRequestOpen({ status: 'matched', expiresAtMs: t0 + 99 }, t0)).toBe(false);
  });
  const good = { categoryId: '00000000-0000-4000-8000-000000000101', note: '  leaking tap ', budgetMinor: 50000, paymentMethod: 'cash', location: { lat: 13.75, lng: 100.5 } };
  it('a request needs a service and a location; the note is trimmed and capped', () => {
    const p = NewRequestSchema.parse(good);
    expect(p.note).toBe('leaking tap');
    expect(createRequestRpcArgs(p)).toEqual({ p_category: good.categoryId, p_note: 'leaking tap', p_budget_minor: 50000, p_payment: 'cash', p_lat: 13.75, p_lng: 100.5 });
    expect(NewRequestSchema.safeParse({ ...good, location: undefined }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, categoryId: 'cat-plumbing' }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, note: 'x'.repeat(501) }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, location: { lat: 99, lng: 0 } }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, budgetMinor: -1 }).success).toBe(false);
  });
  it('an answer needs a price and an arrival time from 1 to 600 minutes', () => {
    expect(AnswerSchema.safeParse({ priceMinor: 45000, etaMinutes: 20 }).success).toBe(true);
    for (const bad of [{ priceMinor: -1, etaMinutes: 20 }, { priceMinor: 1.5, etaMinutes: 20 }, { priceMinor: 100, etaMinutes: 0 }, { priceMinor: 100, etaMinutes: 601 }]) {
      expect(AnswerSchema.safeParse(bad).success).toBe(false);
    }
  });
  it('an offer without a shop name still has a readable name', () => {
    const v = toOfferView({ id: '123e4567-e89b-12d3-a456-426614174001', vendor_id: '123e4567-e89b-12d3-a456-426614174002', shop_name: ' ', price_minor: 1, eta_minutes: 5, distance_m: null, created_at: '' });
    expect(v.shopName).toBe('Provider');
  });
});

describe('wording and chat photos', () => {
  it('request and photo errors are shown in plain words', () => {
    expect(friendlyOrderError('this request is no longer open')).toBe('This request is no longer open');
    expect(friendlyOrderError('too many open requests')).toMatch(/3 open requests/);
    expect(friendlyOrderError('photos can be added once you have arrived, until the job is done')).toMatch(/once you have arrived/);
    expect(friendlyOrderError('proof photos are counted from uploads')).toBe('Something went wrong. Please try again');
  });
  it('a message row may carry a photo path', () => {
    const base = { id: '123e4567-e89b-12d3-a456-426614174001', conversation_id: '123e4567-e89b-12d3-a456-426614174002', sender_id: '123e4567-e89b-12d3-a456-426614174003', body: '', created_at: '2026-12-10T10:00:00Z' };
    expect(toMessageView({ ...base, image_path: 'c/a.jpg' }).imagePath).toBe('c/a.jpg');
    expect(toMessageView(base).imagePath).toBeNull();
  });
});
''')

p.create("packages/types/src/tracking.ts", r'''
/** Average speed used for arrival estimates in city traffic. Replaced by a routes service in a later release. */
export const TRAVEL_SPEED_KMH = 25;
/** A location older than this is shown as "last seen" instead of live. */
export const LOCATION_STALE_MS = 60_000;

/** Whole minutes, at least 1, at the average city speed. */
export const etaMinutes = (meters: number, speedKmh: number = TRAVEL_SPEED_KMH): number =>
  Math.max(1, Math.ceil(meters / ((speedKmh * 1000) / 60)));

export const formatDistance = (meters: number): string =>
  meters < 1000 ? `${Math.max(10, Math.round(meters / 10) * 10)} m` : `${(meters / 1000).toFixed(1)} km`;

export type Freshness = 'live' | 'stale';
export const locationFreshness = (updatedAtMs: number, nowMs: number): Freshness => (nowMs - updatedAtMs > LOCATION_STALE_MS ? 'stale' : 'live');

export const formatAge = (updatedAtMs: number, nowMs: number): string => {
  const s = Math.max(0, Math.round((nowMs - updatedAtMs) / 1000));
  return s < 60 ? `${s} s ago` : `${Math.floor(s / 60)} min ago`;
};
''')

p.replace_once("packages/ui/src/ChatThread.tsx", r'''import { useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, Platform, Text, TextInput, View } from 'react-native';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MessageView } from '@lelelolo/types';
''', r'''import { useEffect, useRef, useState } from 'react';
import { FlatList, Image, KeyboardAvoidingView, Platform, Text, TextInput, View } from 'react-native';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MessageView } from '@lelelolo/types';
''')
p.replace_once("packages/ui/src/ChatThread.tsx", r'''  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
};

''', r'''  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
  /** Photo sending. The app owns the camera/gallery, so this package needs no native module. Resolves to a picture's uri, or null when cancelled. */
  pickPhoto?: () => Promise<string | null>;
  /** Resolves to an error message, or null when the photo was sent. */
  onSendPhoto?: (uri: string) => Promise<string | null>;
  /** Turns a stored photo path into a link to load the picture from. */
  photoUrl?: (path: string) => Promise<string | null>;
};

/** A photo bubble: fetches its own short-lived link and shows a quiet placeholder until then. */
const ChatPhoto = ({ path, photoUrl }: { path: string; photoUrl?: (path: string) => Promise<string | null> }) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    if (photoUrl) void photoUrl(path).then((u) => { if (alive) setUrl(u); });
    return () => { alive = false; };
  }, [path, photoUrl]);
  return url
    ? <Image accessibilityLabel="Photo in chat" source={{ uri: url }} style={{ width: sizes.photo, height: sizes.photo, borderRadius: radius.sm }} />
    : <View accessibilityLabel="Loading photo" style={{ width: sizes.photo, height: sizes.photo, borderRadius: radius.sm, backgroundColor: colors.border }} />;
};

''')
p.replace_once("packages/ui/src/ChatThread.tsx", r'''
/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000 }: ChatThreadProps) => {
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);
''', r'''
/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000, pickPhoto, onSendPhoto, photoUrl }: ChatThreadProps) => {
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);
''')
p.replace_once("packages/ui/src/ChatThread.tsx", r'''    setBusy(false);
    if (problem) setError(problem); else setText('');
  };

''', r'''    setBusy(false);
    if (problem) setError(problem); else setText('');
  };

  const attach = async () => {
    if (busy || !pickPhoto || !onSendPhoto) return;
    setBusy(true); setError(null);
    const uri = await pickPhoto();
    const problem = uri ? await onSendPhoto(uri) : null;
    setBusy(false);
    if (problem) setError(problem);
  };

''')
p.replace_once("packages/ui/src/ChatThread.tsx", r'''          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primary : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              <Text style={{ color: mine ? colors.primaryText : colors.text, fontSize: fontSizes.body }}>{item.body}</Text>
              <Text style={{ color: mine ? colors.primaryText : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>{timeOf(item.createdAtMs)}</Text>
            </View>
''', r'''          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primary : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              {item.imagePath ? <ChatPhoto path={item.imagePath} photoUrl={photoUrl} /> : null}
              {item.body.length > 0 ? <Text style={{ color: mine ? colors.primaryText : colors.text, fontSize: fontSizes.body }}>{item.body}</Text> : null}
              <Text style={{ color: mine ? colors.primaryText : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>{timeOf(item.createdAtMs)}</Text>
            </View>
''')
p.replace_once("packages/ui/src/ChatThread.tsx", r'''      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        <TextInput
          accessibilityLabel="Message"
''', r'''      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        {pickPhoto && onSendPhoto ? <Button label="Photo" variant="secondary" onPress={attach} disabled={busy} /> : null}
        <TextInput
          accessibilityLabel="Message"
''')

p.create("packages/ui/src/TrackingViews.tsx", r'''import { Image, Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { etaMinutes, formatAge, formatDistance, locationFreshness } from '@lelelolo/types';
import { Card } from './Card';

export type TrackingCardProps = {
  /** Straight-line distance from the provider to the customer, or null when not known. */
  distanceM: number | null;
  /** The provider's last position time, or null when nothing is shared yet. */
  updatedAtMs: number | null;
  nowMs: number;
};

/** "On the way": distance, a rough arrival time, and whether the position is live or last seen. */
export const TrackingCard = ({ distanceM, updatedAtMs, nowMs }: TrackingCardProps) => {
  const live = updatedAtMs !== null && locationFreshness(updatedAtMs, nowMs) === 'live';
  return (
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>Provider is on the way</Text>
      {updatedAtMs === null || distanceM === null ? (
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Waiting for the provider's location…</Text>
      ) : (
        <>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{formatDistance(distanceM)} away · about {etaMinutes(distanceM)} min</Text>
          <Text accessibilityLiveRegion="polite" style={{ color: live ? colors.success : colors.warning, fontSize: fontSizes.caption }}>
            {live ? 'Live' : `Last seen ${formatAge(updatedAtMs, nowMs)}`}
          </Text>
        </>
      )}
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>The estimate is a straight line at city speed, not a route.</Text>
    </Card>
  );
};

export type PhotoTile = { id: string; url: string | null; label: string };

/** A row-wrapped grid of order photos with their kind underneath. */
export const PhotoGrid = ({ photos }: { photos: readonly PhotoTile[] }) => (
  <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
    {photos.map((p) => (
      <View key={p.id} style={{ gap: spacing.xs }}>
        {p.url
          ? <Image accessibilityLabel={`${p.label} photo`} source={{ uri: p.url }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />
          : <View accessibilityLabel="Loading photo" style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md, backgroundColor: colors.border }} />}
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{p.label}</Text>
      </View>
    ))}
  </View>
);
''')

p.replace_once("packages/ui/src/index.ts", r'''export * from './ChatThread';
export * from './OrderViews';
export * from './confirm';
''', r'''export * from './ChatThread';
export * from './OrderViews';
export * from './TrackingViews';
export * from './confirm';
''')

p.replace_once("packages/vendor-core/src/money.ts", r'''/** Parses a baht amount typed by a person ("350", "350.5", "1,200.00") into satang without float errors. */
export const bahtToMinor = (input: string): number | null => {
  const cleaned = input.replace(/[,\s฿]/g, '');
  const m = /^(\d+)(?:\.(\d{1,2}))?$/.exec(cleaned);
  if (!m) return null;
  const whole = Number(m[1]);
  const frac = Number((m[2] ?? '').padEnd(2, '0'));
  const minor = whole * 100 + frac;
  return Number.isSafeInteger(minor) ? minor : null;
};

export const minorToBaht = (minor: number): string => (minor / 100).toLocaleString('en-US', { minimumFractionDigits: minor % 100 === 0 ? 0 : 2, maximumFractionDigits: 2 });
''', r'''/** Lives in @lelelolo/types so the customer and provider apps share one parser. */
export { bahtToMinor, minorToBaht } from '@lelelolo/types';
''')

p.create("supabase/migrations/0006_requests_tracking_photos.sql", r'''-- 0006: Request now, live tracking clean-up, proof photos, chat photos, idle-vendor expiry (Phase 5).
-- Follows docs/MASTER_PLAN.md section 7 (Customers: Request now, delivery-style tracking; Trust: photo proof).
-- Tested by packages/db-tests (in-process Postgres). Storage and realtime parts are skipped when those do not exist.

-- ===== Helpers =====
create function app.distance_m(lat1 double precision, lng1 double precision, lat2 double precision, lng2 double precision)
returns double precision language sql immutable as $$
  select 2 * 6371000 * asin(least(1, sqrt(
    power(sin(radians(lat2 - lat1) / 2), 2) + cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2))))
$$;

create function app.is_uuid_text(v text) returns boolean language sql immutable as $$
  select v ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
$$;

-- ===== Proof, before and after photos =====
create type app.photo_kind as enum ('before','after','proof');

create table order_photos (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  kind app.photo_kind not null,
  path text not null unique,
  taken_by uuid not null references profiles(id),
  taken_at timestamptz not null default now(),
  lat double precision,            -- where the photo was taken (stamped with the photo, shown to both sides)
  lng double precision
);
create index order_photos_order_idx on order_photos (order_id);
alter table order_photos enable row level security;
create policy order_photos_read on order_photos for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid()))
         or app.is_master() or app.is_staff_of(franchise_id));
grant select on order_photos to authenticated;

create function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or o.vendor_id <> caller then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;
revoke all on function public.add_order_photo(uuid, app.photo_kind, text, double precision, double precision) from public, anon;
grant execute on function public.add_order_photo(uuid, app.photo_kind, text, double precision, double precision) to authenticated;

-- The proof count is only ever the number of proof photos: set by this trigger, never by an app.
create function app.sync_proof_count() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update orders set proof_photo_count = (select count(*) from order_photos p where p.order_id = new.order_id and p.kind = 'proof') where id = new.order_id;
  return new;
end $$;
create trigger order_photos_count after insert on order_photos for each row execute function app.sync_proof_count();

create function app.guard_proof_count() returns trigger language plpgsql as $$
begin
  if new.proof_photo_count is distinct from old.proof_photo_count and pg_trigger_depth() < 2 and auth.uid() is not null and not app.is_master() then
    raise exception 'proof photos are counted from uploads';
  end if;
  return new;
end $$;
create trigger orders_proof_guard before update on orders for each row execute function app.guard_proof_count();

-- ===== Live tracking: the vendor's location row disappears the moment the order leaves "on the way" =====
create function app.drop_live_location() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if old.status = 'on_the_way' and new.status <> 'on_the_way' then delete from vendor_live_location where order_id = new.id; end if;
  return new;
end $$;
create trigger orders_drop_live after update of status on orders for each row execute function app.drop_live_location();

-- ===== Chat photos =====
alter table messages drop constraint messages_body_len;
alter table messages add constraint messages_body_len check (char_length(body) <= 2000 and (char_length(body) >= 1 or image_path is not null));
create function app.check_message_image() returns trigger language plpgsql as $$
begin
  if new.image_path is not null and new.image_path !~ ('^' || new.conversation_id::text || '/[A-Za-z0-9._-]{1,100}$') then
    raise exception 'invalid photo path';
  end if;
  return new;
end $$;
create trigger messages_image_check before insert on messages for each row execute function app.check_message_image();

-- ===== Request now =====
create type app.request_status as enum ('open','matched','cancelled');
create type app.request_offer_status as enum ('offered','chosen','declined','withdrawn');

-- How the search widens (design: Request now). Constants live here until admin settings exist (Phase 6).
create function app.request_radius_m(created timestamptz) returns integer language sql stable as $$
  select case when now() < created + interval '2 minutes' then 3000 when now() < created + interval '4 minutes' then 5000 else 10000 end
$$;

create table service_requests (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  customer_id uuid not null references profiles(id),
  category_id uuid not null references categories(id),
  note text not null default '' check (char_length(note) <= 500),
  budget_minor integer check (budget_minor is null or budget_minor >= 0),
  payment_method app.payment_method not null default 'cash',
  rounded_lat double precision not null,
  rounded_lng double precision not null,
  status app.request_status not null default 'open',
  order_id uuid references orders(id),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '10 minutes'
);
create index service_requests_open_idx on service_requests (franchise_id, category_id) where status = 'open';

create table request_private_location (
  request_id uuid primary key references service_requests(id) on delete cascade,
  lat double precision not null,
  lng double precision not null
);

create table request_offers (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null references service_requests(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id),
  price_minor integer not null check (price_minor >= 0),
  eta_minutes integer not null check (eta_minutes between 1 and 600),
  status app.request_offer_status not null default 'offered',
  created_at timestamptz not null default now(),
  unique (request_id, vendor_id)
);

alter table service_requests enable row level security;
alter table request_private_location enable row level security;
alter table request_offers enable row level security;

create policy requests_customer on service_requests for select to authenticated
  using (customer_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy request_loc_customer on request_private_location for select to authenticated
  using (exists (select 1 from service_requests r where r.id = request_id and r.customer_id = auth.uid()));
create policy request_offers_parties on request_offers for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id)
         or exists (select 1 from service_requests r where r.id = request_id and r.customer_id = auth.uid()));
grant select on service_requests, request_private_location, request_offers to authenticated;

-- Can this provider see and answer this request right now? (approved, online, same area, same category, inside the radius)
create function app.vendor_can_answer(p_vendor uuid, p_request uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from service_requests r join vendors v on v.id = p_vendor
    where r.id = p_request and r.status = 'open' and now() < r.expires_at
      and v.approved and v.published and v.online and v.lat is not null and v.lng is not null
      and v.franchise_id = r.franchise_id and v.category_id = r.category_id
      and app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng) <= app.request_radius_m(r.created_at)
  )
$$;

create function public.create_request(
  p_category uuid, p_note text, p_budget_minor integer, p_payment app.payment_method, p_lat double precision, p_lng double precision
) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can make a request'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if not exists (select 1 from categories where id = p_category and active and instant_request) then raise exception 'this service cannot be requested instantly'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if char_length(coalesce(p_note, '')) > 500 then raise exception 'note too long'; end if;
  if (select count(*) from service_requests where customer_id = caller and status = 'open' and now() < expires_at) >= 3 then
    raise exception 'too many open requests';
  end if;
  insert into service_requests (franchise_id, customer_id, category_id, note, budget_minor, payment_method, rounded_lat, rounded_lng)
  values (me.franchise_id, caller, p_category, coalesce(btrim(p_note), ''), p_budget_minor, p_payment,
          round(p_lat::numeric, 2)::double precision, round(p_lng::numeric, 2)::double precision)
  returning id into new_id;
  insert into request_private_location (request_id, lat, lng) values (new_id, p_lat, p_lng);
  return new_id;
end $$;

-- What a provider sees: the rounded area only, never the exact address.
create function public.open_requests_for_vendor()
returns table (id uuid, category_id uuid, note text, budget_minor integer, payment_method app.payment_method,
               rounded_lat double precision, rounded_lng double precision, distance_m integer, created_at timestamptz, expires_at timestamptz,
               my_offer_status app.request_offer_status, my_offer_id uuid)
language sql stable security definer set search_path = public as $$
  select r.id, r.category_id, r.note, r.budget_minor, r.payment_method, r.rounded_lat, r.rounded_lng,
         round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer, r.created_at, r.expires_at, o.status, o.id
  from service_requests r
  join vendors v on v.id = auth.uid()
  left join request_offers o on o.request_id = r.id and o.vendor_id = v.id
  where app.vendor_can_answer(v.id, r.id)
  order by r.created_at desc
$$;

create function public.respond_to_request(p_request uuid, p_price_minor integer, p_eta_minutes integer)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); v vendors%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = caller;
  if v.id is null then raise exception 'only providers can answer requests'; end if;
  if not app.vendor_can_answer(caller, p_request) then raise exception 'this request is no longer open to you'; end if;
  if p_price_minor is null or p_price_minor < 0 or p_price_minor > 100000000 then raise exception 'invalid price'; end if;
  if p_eta_minutes is null or p_eta_minutes not between 1 and 600 then raise exception 'invalid arrival time'; end if;
  insert into request_offers (request_id, franchise_id, vendor_id, price_minor, eta_minutes)
  values (p_request, v.franchise_id, caller, p_price_minor, p_eta_minutes)
  on conflict (request_id, vendor_id) do update set price_minor = excluded.price_minor, eta_minutes = excluded.eta_minutes, status = 'offered'
    where request_offers.status in ('offered','withdrawn')
  returning id into new_id;
  if new_id is null then raise exception 'this request is no longer open to you'; end if;
  return new_id;
end $$;

create function public.withdraw_request_offer(p_offer uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update request_offers set status = 'withdrawn' where id = p_offer and vendor_id = auth.uid() and status = 'offered';
  if not found then raise exception 'offer not found'; end if;
end $$;

-- Offers on my request, with the shop name and how far away the provider is (from the rounded point).
create function public.request_offers_for(p_request uuid)
returns table (id uuid, vendor_id uuid, shop_name text, price_minor integer, eta_minutes integer, distance_m integer, created_at timestamptz)
language sql stable security definer set search_path = public as $$
  select o.id, o.vendor_id, v.shop_name, o.price_minor, o.eta_minutes,
         case when v.lat is null then null else round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer end, o.created_at
  from request_offers o
  join service_requests r on r.id = o.request_id
  join vendors v on v.id = o.vendor_id
  where o.request_id = p_request and o.status = 'offered' and r.customer_id = auth.uid()
  order by o.price_minor, o.eta_minutes
$$;

-- The customer picks one offer: it becomes an accepted order at that price. Exact location is shared only now.
create function public.choose_request_offer(p_offer uuid) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid(); o request_offers%rowtype; r service_requests%rowtype; v vendors%rowtype;
  cat text; priv request_private_location%rowtype; new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from request_offers where id = p_offer;
  if o.id is null then raise exception 'offer not found'; end if;
  select * into r from service_requests where id = o.request_id for update;
  if r.customer_id <> caller then raise exception 'offer not found'; end if;
  if r.status <> 'open' or now() >= r.expires_at then raise exception 'this request is no longer open'; end if;
  if o.status <> 'offered' then raise exception 'this offer is no longer available'; end if;
  select * into v from vendors where id = o.vendor_id;
  if not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  select name into cat from categories where id = r.category_id;
  select * into priv from request_private_location where request_id = r.id;

  insert into orders (franchise_id, customer_id, vendor_id, status, locked_price_minor, payment_method, rounded_lat, rounded_lng)
  values (r.franchise_id, r.customer_id, o.vendor_id, 'accepted', o.price_minor, r.payment_method, r.rounded_lat, r.rounded_lng)
  returning id into new_id;
  insert into order_items (order_id, franchise_id, title, price_minor, quantity)
  values (new_id, r.franchise_id, left(cat || case when r.note = '' then '' else ': ' || r.note end, 200), o.price_minor, 1);
  insert into order_private_location (order_id, lat, lng) values (new_id, priv.lat, priv.lng);

  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = o.vendor_id)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (r.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, o.vendor_id);
  else
    update conversations set order_id = new_id where id = conv;
  end if;

  update request_offers set status = case when id = p_offer then 'chosen' else 'declined' end::app.request_offer_status
    where request_id = r.id and status = 'offered';
  update service_requests set status = 'matched', order_id = new_id where id = r.id;
  return new_id;
end $$;

create function public.cancel_request(p_request uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update service_requests set status = 'cancelled' where id = p_request and customer_id = auth.uid() and status = 'open';
  if not found then raise exception 'request not found'; end if;
  update request_offers set status = 'declined' where request_id = p_request and status = 'offered';
end $$;

-- ===== Idle providers go offline on their own =====
alter table vendors add column last_seen_at timestamptz;
create function app.touch_online() returns trigger language plpgsql as $$
begin
  if new.online and (tg_op = 'INSERT' or not old.online) then new.last_seen_at := now(); end if;
  return new;
end $$;
create trigger vendors_touch_online before insert or update on vendors for each row execute function app.touch_online();

create function public.vendor_heartbeat() returns void language sql security definer set search_path = public as $$
  update vendors set last_seen_at = now() where id = auth.uid() and online
$$;

create function app.expire_idle_vendors(p_minutes integer default 30) returns integer language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  update vendors set online = false where online and coalesce(last_seen_at, '-infinity') < now() - make_interval(mins => p_minutes);
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function app.expire_idle_vendors(integer) from public, anon, authenticated;

do $$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('lelelolo-expire-idle-vendors', '*/5 * * * *', 'select app.expire_idle_vendors(30)');
  end if;
end $$;

-- ===== Grants =====
revoke all on function public.create_request(uuid, text, integer, app.payment_method, double precision, double precision) from public, anon;
revoke all on function public.open_requests_for_vendor() from public, anon;
revoke all on function public.respond_to_request(uuid, integer, integer) from public, anon;
revoke all on function public.withdraw_request_offer(uuid) from public, anon;
revoke all on function public.request_offers_for(uuid) from public, anon;
revoke all on function public.choose_request_offer(uuid) from public, anon;
revoke all on function public.cancel_request(uuid) from public, anon;
revoke all on function public.vendor_heartbeat() from public, anon;
grant execute on function public.create_request(uuid, text, integer, app.payment_method, double precision, double precision) to authenticated;
grant execute on function public.open_requests_for_vendor() to authenticated;
grant execute on function public.respond_to_request(uuid, integer, integer) to authenticated;
grant execute on function public.withdraw_request_offer(uuid) to authenticated;
grant execute on function public.request_offers_for(uuid) to authenticated;
grant execute on function public.choose_request_offer(uuid) to authenticated;
grant execute on function public.cancel_request(uuid) to authenticated;
grant execute on function public.vendor_heartbeat() to authenticated;

-- ===== Storage: private buckets for order photos and chat photos =====
create function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;
create function app.chat_folder_access(folder text) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from conversation_members m where m.conversation_id = folder::uuid and m.user_id = auth.uid()
  ) else false end
$$;

do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('order-photos', 'order-photos', false), ('chat-photos', 'chat-photos', false) on conflict (id) do nothing;
    execute $p$create policy order_photos_read on storage.objects for select to authenticated
      using (bucket_id = 'order-photos' and app.order_folder_access((storage.foldername(name))[1], false))$p$;
    execute $p$create policy order_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'order-photos' and app.order_folder_access((storage.foldername(name))[1], true))$p$;
    execute $p$create policy chat_photos_read on storage.objects for select to authenticated
      using (bucket_id = 'chat-photos' and app.chat_folder_access((storage.foldername(name))[1]))$p$;
    execute $p$create policy chat_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'chat-photos' and app.chat_folder_access((storage.foldername(name))[1]))$p$;
  end if;
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table service_requests, request_offers, order_photos, vendor_live_location;
  end if;
end $$;
''')

p.apply()
