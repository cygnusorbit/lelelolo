#!/usr/bin/env python3
"""
Patch 2026-12-10_07_phase3b-vendor-shop-sync
Phase 3b: vendor shop, categories, offers, hours and profile photo sync to Supabase (migration 0005: approval rules, save_vendor_shop, set_vendor_photo, vendor-photos bucket); vendor app autosave, approval, online state; 15 db tests, 11 api tests, store tests.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_07_phase3b-vendor-shop-sync.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_07_phase3b-vendor-shop-sync")

p.replace_once("apps/vendor/app/index.tsx", r'''import { Redirect, useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
''', r'''import { Redirect, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
''')
p.replace_once("apps/vendor/app/index.tsx", r'''
const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/catalog' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', offer: '/catalog', payment_method: '/catalog', schedule: '/schedule',
};
const APPROVAL_TEXT = { draft: 'Not sent for approval yet', pending: 'Waiting for approval', approved: 'Approved', rejected: 'Not approved. Update your shop and send again' } as const;
''', r'''
const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/catalog' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/catalog', payment_method: '/catalog', schedule: '/schedule',
};
const APPROVAL_TEXT = { draft: 'Not sent for approval yet', pending: 'Waiting for approval', approved: 'Approved', rejected: 'Not approved. Update your shop and send again' } as const;
''')
p.replace_once("apps/vendor/app/index.tsx", r'''  const router = useRouter();
  const { status } = useAuth();
  const { state, dispatch } = useVendor();
  if (status === 'signed_out') return <Redirect href="/sign-in" />;

''', r'''  const router = useRouter();
  const { status } = useAuth();
  const { state, dispatch, sync } = useVendor();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (status === 'signed_out') return <Redirect href="/sign-in" />;

''')
p.replace_once("apps/vendor/app/index.tsx", r'''
      <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <ToggleSwitch label={state.online ? 'Online: customers can find you' : 'Offline: hidden from the map'} value={state.online} onValueChange={(next) => dispatch({ type: 'set_online', online: next, nowMs: Date.now() })} />
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{APPROVAL_TEXT[state.approval]}</Text>
        {state.notice ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{state.notice}</Text> : null}
      </View>

''', r'''
      <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <ToggleSwitch label={state.online ? 'Online: customers can find you' : 'Offline: hidden from the map'} value={state.online} onValueChange={(next) => { setProblem(null); setBusy(true); void sync.setOnline(next).then((m) => { setProblem(m); setBusy(false); }); }} />
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{APPROVAL_TEXT[state.approval]}</Text>
        {problem ?? sync.message ?? state.notice ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? sync.message ?? state.notice}</Text> : null}
        {sync.enabled ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{sync.saving ? 'Saving…' : 'Saved online'}</Text> : null}
      </View>

''')
p.replace_once("apps/vendor/app/index.tsx", r'''      ) : null}

      {canSubmit ? <Button label="Send for approval" onPress={() => dispatch({ type: 'submit_for_approval' })} /> : null}

      <View style={{ gap: spacing.sm }}>
''', r'''      ) : null}

      {canSubmit ? <Button label={busy ? 'Sending…' : 'Send for approval'} disabled={busy} onPress={() => { setProblem(null); setBusy(true); void sync.submit().then((m) => { setProblem(m); setBusy(false); }); }} /> : null}

      <View style={{ gap: spacing.sm }}>
''')

p.replace_once("apps/vendor/app/profile.tsx", r'''import * as ImagePicker from 'expo-image-picker';
import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { seedCategories } from '@lelelolo/types';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { useVendor } from '../src/state/VendorProvider';

''', r'''import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { useApis, useCategories } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

''')
p.replace_once("apps/vendor/app/profile.tsx", r'''  const { state, dispatch } = useVendor();
  const [photoError, setPhotoError] = useState<string | null>(null);

  const pickPhoto = async () => {
''', r'''  const { state, dispatch } = useVendor();
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [locationMessage, setLocationMessage] = useState<string | null>(null);
  const { categories, source } = useCategories();
  const apis = useApis();
  const savedPhotoUrl = state.profilePhotoPath && apis ? apis.shop.publicPhotoUrl(state.profilePhotoPath) : null;
  const photoShown = state.profilePhotoUri ?? savedPhotoUrl;

  const fillLocation = async () => {
    setLocationMessage(null);
    const perm = await Location.requestForegroundPermissionsAsync();
    if (!perm.granted) { setLocationMessage('Allow location access, or stand at your shop and try again'); return; }
    try {
      const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      dispatch({ type: 'set_location', lat: pos.coords.latitude, lng: pos.coords.longitude });
      setLocationMessage('Shop location saved');
    } catch { setLocationMessage('Could not find your location. Try again outdoors or check that location is on'); }
  };

  const pickPhoto = async () => {
''')
p.replace_once("apps/vendor/app/profile.tsx", r'''      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Category</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {seedCategories.map((c) => (
          <Button key={c.id} label={c.name} variant={state.categoryId === c.id ? 'primary' : 'secondary'} onPress={() => dispatch({ type: 'set_category', categoryId: c.id })} />
        ))}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Profile photo (required)</Text>
      {state.profilePhotoUri ? <Image accessibilityLabel="Your profile photo" source={{ uri: state.profilePhotoUri }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill }} /> : null}
      <Button label={state.profilePhotoUri ? 'Change photo' : 'Add photo'} variant="secondary" onPress={pickPhoto} />
      {photoError ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{photoError}</Text> : null}
    </Screen>
''', r'''      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Category</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {categories.map((c) => (
          <Button key={c.id} label={c.name} variant={state.categoryId === c.id ? 'primary' : 'secondary'} onPress={() => dispatch({ type: 'set_category', categoryId: c.id })} />
        ))}
      </View>
      {source === 'sample' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>Sample categories: connect Supabase to load the live list</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Shop location (where customers find you)</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{state.location ? `Set: ${state.location.lat.toFixed(4)}, ${state.location.lng.toFixed(4)}` : 'Not set yet'}</Text>
      <Button label={state.location ? 'Update to where I am now' : 'Use where I am now'} variant="secondary" onPress={fillLocation} />
      {locationMessage ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{locationMessage}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Profile photo (required)</Text>
      {photoShown ? <Image accessibilityLabel="Your profile photo" source={{ uri: photoShown }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill }} /> : null}
      <Button label={photoShown ? 'Change photo' : 'Add photo'} variant="secondary" onPress={pickPhoto} />
      {photoError ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{photoError}</Text> : null}
    </Screen>
''')

p.replace_once("apps/vendor/package.json", r'''{
  "name": "@lelelolo/vendor",
  "version": "0.0.2",
  "private": true,
  "main": "expo-router/entry",
''', r'''{
  "name": "@lelelolo/vendor",
  "version": "0.0.1",
  "private": true,
  "main": "expo-router/entry",
''')
p.replace_once("apps/vendor/package.json", r'''    "expo": "~52.0.0",
    "expo-image-picker": "~16.0.3",
    "expo-router": "~4.0.0",
    "expo-status-bar": "~2.0.0",
''', r'''    "expo": "~52.0.0",
    "expo-image-picker": "~16.0.3",
    "expo-location": "~18.0.4",
    "expo-router": "~4.0.0",
    "expo-status-bar": "~2.0.0",
''')

p.replace_once("apps/vendor/src/state/AuthProvider.tsx", r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat } = kit;
''', r'''  AsyncStorage,
);
export const { AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat, useCategories } = kit;
''')

p.create("apps/vendor/src/state/ShopSync.tsx", r'''import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState } from 'react-native';
import { shopPayload } from '@lelelolo/supabase';
import { isBlankShop, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useApis, useAuth } from './AuthProvider';

const SAVE_DELAY_MS = 1500;
const STATUS_POLL_MS = 30_000;

export type ShopSync = {
  /** True when this phone is signed in and Supabase is configured. Otherwise the shop stays on the phone only. */
  enabled: boolean;
  saving: boolean;
  /** The last thing that went wrong while syncing, in plain words. */
  message: string | null;
  /** Saves everything, then asks for approval. Resolves to an error message or null. */
  submit: () => Promise<string | null>;
  setOnline: (online: boolean) => Promise<string | null>;
};

/** What gets saved online, without the server ids (they come back after a save and must not trigger another one). */
const signature = (s: VendorState): string => JSON.stringify({ ...shopPayload(s), offers: shopPayload(s).offers.map((o) => ({ ...o, id: null })) });

/**
 * Keeps the shop on this phone and in Supabase the same. The phone copy is the working draft:
 * - first sign-in on an empty phone adopts the saved shop; otherwise the phone draft is saved online;
 * - edits are saved a moment after the vendor stops typing;
 * - the approval decision and online state are read back every 30 seconds and when the app opens.
 */
export const useShopSync = (state: VendorState, dispatch: (a: VendorAction) => void, ready: boolean): ShopSync => {
  const { status, userId } = useAuth();
  const apis = useApis();
  const enabled = status === 'signed_in' && apis !== null && userId !== null;
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const initialised = useRef<string | null>(null); // user id whose first load finished
  const lastSaved = useRef<string | null>(null);
  const inFlight = useRef<Promise<string | null> | null>(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  const photoRef = useRef<string | null>(null); // uri being uploaded

  const pushPhoto = useCallback(async (): Promise<string | null> => {
    const s = stateRef.current;
    if (!apis || !userId || !s.profilePhotoUri || s.profilePhotoPath || photoRef.current === s.profilePhotoUri) return null;
    photoRef.current = s.profilePhotoUri;
    const r = await apis.shop.uploadProfilePhoto(userId, s.profilePhotoUri);
    if (r.ok) { dispatch({ type: 'photo_uploaded', path: r.data }); return null; }
    photoRef.current = null; // allow a retry
    return r.message;
  }, [apis, userId, dispatch]);

  const pushShop = useCallback(async (): Promise<string | null> => {
    if (inFlight.current) await inFlight.current;
    const run = async (): Promise<string | null> => {
      if (!apis) return null;
      const s = stateRef.current;
      const sig = signature(s);
      if (sig === lastSaved.current) return null;
      setSaving(true);
      const r = await apis.shop.saveShop(s);
      setSaving(false);
      if (!r.ok) return r.message;
      lastSaved.current = sig;
      dispatch({ type: 'offers_saved', ids: r.data });
      return null;
    };
    inFlight.current = run();
    const result = await inFlight.current;
    inFlight.current = null;
    return result;
  }, [apis, dispatch]);

  // First load after sign-in.
  useEffect(() => {
    if (!enabled || !ready || !apis || !userId || initialised.current === userId) return;
    let alive = true;
    void (async () => {
      const r = await apis.shop.loadShop(userId);
      if (!alive) return;
      if (!r.ok) { setMessage(r.message); return; }
      const server = r.data;
      const serverHasShop = server !== null && (server.shopName.trim() !== '' || server.offers.length > 0 || server.categoryId !== null);
      if (serverHasShop && isBlankShop(stateRef.current)) {
        dispatch({ type: 'adopt_server', shop: server });
        lastSaved.current = signature({ ...stateRef.current, ...server }); // same as the server: nothing to save
      } else if (isBlankShop(stateRef.current)) {
        lastSaved.current = signature(stateRef.current); // nothing entered anywhere yet
      } // else: the phone draft differs from the server and is saved by the autosave below
      initialised.current = userId;
      setMessage(null);
    })();
    return () => { alive = false; };
  }, [enabled, ready, apis, userId, dispatch]);

  // Save a moment after each change.
  const sig = signature(state);
  useEffect(() => {
    if (!enabled || initialised.current !== userId || sig === lastSaved.current) return;
    const timer = setTimeout(() => { void pushShop().then((m) => setMessage(m)); }, SAVE_DELAY_MS);
    return () => clearTimeout(timer);
  }, [enabled, userId, sig, pushShop]);

  // Upload a newly picked photo.
  useEffect(() => {
    if (!enabled || initialised.current !== userId || !state.profilePhotoUri || state.profilePhotoPath) return;
    void pushPhoto().then((m) => { if (m) setMessage(m); });
  }, [enabled, userId, state.profilePhotoUri, state.profilePhotoPath, pushPhoto]);

  // Read the approval decision back.
  useEffect(() => {
    if (!enabled || !apis || !userId) return;
    const check = () => {
      if (initialised.current !== userId) return;
      void apis.shop.fetchStatus(userId).then((r) => {
        if (!r.ok || r.data === null) return;
        const cur = stateRef.current;
        if (r.data.approval !== cur.approval || r.data.online !== cur.online) dispatch({ type: 'server_status', ...r.data });
      });
    };
    const timer = setInterval(check, STATUS_POLL_MS);
    const sub = AppState.addEventListener('change', (next) => { if (next === 'active') check(); });
    return () => { clearInterval(timer); sub.remove(); };
  }, [enabled, apis, userId, dispatch]);

  // Going offline here (switch or automatic after inactivity) must reach the server too.
  const wasOnline = useRef(false);
  useEffect(() => {
    if (enabled && apis && userId && initialised.current === userId && wasOnline.current && !state.online) void apis.shop.setOnline(userId, false);
    wasOnline.current = state.online;
  }, [enabled, apis, userId, state.online]);

  const submit = useCallback(async (): Promise<string | null> => {
    if (!enabled || !apis || !userId) { dispatch({ type: 'submit_for_approval' }); return null; }
    if (initialised.current !== userId) return 'Still loading your shop. Please try again in a moment';
    const photoError = await pushPhoto();
    if (photoError) { setMessage(photoError); return photoError; }
    const saveError = await pushShop();
    if (saveError) { setMessage(saveError); return saveError; }
    const r = await apis.shop.submitForApproval(userId);
    if (!r.ok) { setMessage(r.message); return r.message; }
    setMessage(null);
    dispatch({ type: 'submit_for_approval' });
    return null;
  }, [enabled, apis, userId, dispatch, pushPhoto, pushShop]);

  const setOnline = useCallback(async (online: boolean): Promise<string | null> => {
    if (!enabled || !apis || !userId) { dispatch({ type: 'set_online', online, nowMs: Date.now() }); return null; }
    if (online) {
      const fresh = await apis.shop.fetchStatus(userId);
      if (fresh.ok && fresh.data) dispatch({ type: 'server_status', ...fresh.data });
    }
    const r = await apis.shop.setOnline(userId, online);
    if (!r.ok) { setMessage(r.message); return r.message; }
    setMessage(null);
    dispatch({ type: 'set_online', online, nowMs: Date.now() });
    return null;
  }, [enabled, apis, userId, dispatch]);

  return { enabled, saving, message, submit, setOnline };
};
''')

p.replace_once("apps/vendor/src/state/VendorProvider.tsx", r'''import { AppState } from 'react-native';
import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { INACTIVITY_CHECK_MS, INACTIVITY_LIMIT_MINUTES } from '../config/settings';

const KEY = 'vendor.shop.v1';

type Ctx = { state: VendorState; dispatch: Dispatch<VendorAction>; ready: boolean };
const VendorContext = createContext<Ctx | null>(null);

''', r'''import { AppState } from 'react-native';
import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useShopSync, type ShopSync } from './ShopSync';
import { INACTIVITY_CHECK_MS, INACTIVITY_LIMIT_MINUTES } from '../config/settings';

const KEY = 'vendor.shop.v1';

type Ctx = { state: VendorState; dispatch: Dispatch<VendorAction>; ready: boolean; sync: ShopSync };
const VendorContext = createContext<Ctx | null>(null);

''')
p.replace_once("apps/vendor/src/state/VendorProvider.tsx", r'''  }, []);

  return <VendorContext.Provider value={{ state, dispatch: dispatch as Dispatch<VendorAction>, ready }}>{children}</VendorContext.Provider>;
};
''', r'''  }, []);

  const sync = useShopSync(state, dispatch as Dispatch<VendorAction>, ready);
  return <VendorContext.Provider value={{ state, dispatch: dispatch as Dispatch<VendorAction>, ready, sync }}>{children}</VendorContext.Provider>;
};
''')

p.replace_once("apps/customer/src/data/seed.ts", r'''
export const seedVendors: readonly VendorListing[] = [
  v('v1', 'Somchai Plumbing', 'cat-plumbing', 0.004, 0.003, { verified: true, minPriceMinor: 35000 }),
  v('v2', 'Aroon Pipe Fix', 'cat-plumbing', -0.01, 0.006, { ratingAverage: 4.2, reviewCount: 5, minPriceMinor: 25000 }),
  v('v3', 'Clean Home BKK', 'cat-cleaning', 0.012, -0.004, { minPriceMinor: 80000, verified: true }),
  v('v4', 'Nok Cleaners', 'cat-cleaning', -0.002, -0.012, { ratingAverage: 5, reviewCount: 1, minPriceMinor: 60000 }),
  v('v5', 'Bright Spark Electric', 'cat-electric', 0.02, 0.015, { minPriceMinor: 45000 }),
  v('v6', 'Smile Dental', 'cat-dentist', -0.018, 0.01, { minPriceMinor: 120000, verified: true, kinds: ['service'] }),
  v('v7', 'Offline Plumber', 'cat-plumbing', 0.001, 0.001, { online: false }),
];
''', r'''
export const seedVendors: readonly VendorListing[] = [
  v('v1', 'Somchai Plumbing', '00000000-0000-4000-8000-000000000101', 0.004, 0.003, { verified: true, minPriceMinor: 35000 }),
  v('v2', 'Aroon Pipe Fix', '00000000-0000-4000-8000-000000000101', -0.01, 0.006, { ratingAverage: 4.2, reviewCount: 5, minPriceMinor: 25000 }),
  v('v3', 'Clean Home BKK', '00000000-0000-4000-8000-000000000102', 0.012, -0.004, { minPriceMinor: 80000, verified: true }),
  v('v4', 'Nok Cleaners', '00000000-0000-4000-8000-000000000102', -0.002, -0.012, { ratingAverage: 5, reviewCount: 1, minPriceMinor: 60000 }),
  v('v5', 'Bright Spark Electric', '00000000-0000-4000-8000-000000000103', 0.02, 0.015, { minPriceMinor: 45000 }),
  v('v6', 'Smile Dental', '00000000-0000-4000-8000-000000000104', -0.018, 0.01, { minPriceMinor: 120000, verified: true, kinds: ['service'] }),
  v('v7', 'Offline Plumber', '00000000-0000-4000-8000-000000000101', 0.001, 0.001, { online: false }),
];
''')

p.replace_once("packages/db-tests/src/harness.ts", r'''    create table auth.users (id uuid primary key default gen_random_uuid(), phone text, raw_user_meta_data jsonb not null default '{}'::jsonb);
  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''', r'''    create table auth.users (id uuid primary key default gen_random_uuid(), phone text, raw_user_meta_data jsonb not null default '{}'::jsonb);
  `);
  // Minimal stand-in for Supabase Storage so bucket policies can be tested.
  await db.exec(`
    create schema storage;
    create table storage.buckets (id text primary key, name text not null, public boolean not null default false);
    create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text not null references storage.buckets(id), name text not null, owner uuid);
    alter table storage.objects enable row level security;
    create function storage.foldername(name text) returns text[] language sql immutable as $$ select string_to_array(name, '/') $$;
    grant usage on schema storage to anon, authenticated;
    grant select, insert, update, delete on storage.objects to anon, authenticated;
    grant select on storage.buckets to anon, authenticated;
  `);
  await db.exec(migration('0001_core.sql'));
  await db.exec(migration('0003_orders_booking_chat.sql'));
  await db.exec(migration('0004_signup_profiles.sql'));
  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''')

p.create("packages/db-tests/src/shop.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const hours = [{ weekday: 1, start: '09:00', end: '17:00' }, { weekday: 2, start: '09:00', end: '17:00' }];
const offer = (extra: Record<string, unknown> = {}) => ({ title: 'Fix tap', priceMinor: 35000, priceIsFrom: false, durationMinutes: 60, serviceLocation: 'at_customer', paymentMethods: ['cash', 'promptpay'], active: true, ...extra });
const shop = (extra: Record<string, unknown> = {}) => ({ shopName: 'New Shop', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: hours, offers: [offer()], ...extra });
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;

const newVendor = async (): Promise<string> => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('+66811111111', '{"role":"vendor"}'::jsonb) returning id`);
  return u.rows[0]?.id ?? '';
};
const save = (who: string, s: unknown) => as<{ r: { offerIds: string[] } }>(db, who, `select public.save_vendor_shop(${q(s)}) as r`);
const row = async (id: string) => (await db.query<Record<string, unknown>>(`select * from vendors where id = '${id}'`)).rows[0] ?? {};

describe('vendor sign-up and saving the shop', () => {
  it('sign-up as a vendor also creates an empty draft shop in the launch franchise', async () => {
    const id = await newVendor();
    const v = await row(id);
    expect(v).toMatchObject({ franchise_id: ID.fA, shop_name: '', approval_status: 'draft', approved: false, online: false });
  });
  it('seeds the starting categories for everyone, including signed-out visitors', async () => {
    const names = (await as<{ name: string }>(db, 'anon', 'select name from categories order by name')).map((r) => r.name);
    expect(names).toEqual(expect.arrayContaining(['Plumbing', 'Cleaning', 'Electrician', 'Dentist']));
  });
  it('saves name, location, hours and offers, and returns the new offer ids in order', async () => {
    const id = await newVendor();
    const res = await save(id, shop({ offers: [offer(), offer({ title: 'Fix pipe', priceMinor: 50000, priceIsFrom: true })] }));
    const ids = res[0]?.r.offerIds ?? [];
    expect(ids).toHaveLength(2);
    expect(await row(id)).toMatchObject({ shop_name: 'New Shop', category_id: CAT, lat: 13.75, lng: 100.5, published: true });
    const offers = await as<{ id: string; title: string; price_is_from: boolean; franchise_id: string }>(db, id, `select id, title, price_is_from, franchise_id from offers where vendor_id = '${id}' order by title`);
    expect(offers.map((o) => o.title)).toEqual(['Fix pipe', 'Fix tap']);
    expect(offers.every((o) => o.franchise_id === ID.fA)).toBe(true);
    expect(offers.find((o) => o.title === 'Fix pipe')?.price_is_from).toBe(true);
  });
  it('saving again updates offers in place by id, adds new ones, and hides removed ones instead of deleting', async () => {
    const id = await newVendor();
    const first = (await save(id, shop({ offers: [offer(), offer({ title: 'B' })] })))[0]?.r.offerIds ?? [];
    const second = (await save(id, shop({ offers: [offer({ id: first[0], title: 'Fix tap v2', priceMinor: 40000 }), offer({ title: 'C' })] })))[0]?.r.offerIds ?? [];
    expect(second[0]).toBe(first[0]);
    const all = await as<{ id: string; title: string; active: boolean; price_minor: number }>(db, id, `select id, title, active, price_minor from offers where vendor_id = '${id}' order by title`);
    expect(all.map((o) => [o.title, o.active])).toEqual([['B', false], ['C', true], ['Fix tap v2', true]]);
    expect(all.find((o) => o.title === 'Fix tap v2')?.price_minor).toBe(40000);
  });
  it('rejects bad data without changing anything', async () => {
    const id = await newVendor();
    const bad: [string, unknown][] = [
      ['invalid weekly hours', shop({ schedule: [{ weekday: 9, start: '09:00', end: '17:00' }] })],
      ['invalid weekly hours', shop({ schedule: [{ weekday: 1, start: '17:00', end: '09:00' }] })],
      ['unknown category', shop({ categoryId: '00000000-0000-4000-8000-0000000009ff' })],
      ['choose a category first', shop({ categoryId: null })],
      ['every service needs a title', shop({ offers: [offer({ title: '  ' })] })],
      ['invalid price', shop({ offers: [offer({ priceMinor: -5 })] })],
      ['choose at least one payment method', shop({ offers: [offer({ paymentMethods: [] })] })],
      ['unknown offer', shop({ offers: [offer({ id: ID.offerA })] })],
    ];
    for (const [msg, s] of bad) expect(await errorOf(db, id, `select public.save_vendor_shop(${q(s)})`), msg).toContain(msg);
    expect((await row(id))['shop_name']).toBe('');
    expect((await db.query(`select 1 from offers where vendor_id = '${id}'`)).rows).toHaveLength(0);
  });
  it('only vendors can save a shop, signed-in only, and never touch another vendor’s offers', async () => {
    expect(await errorOf(db, ID.custA, `select public.save_vendor_shop(${q(shop())})`)).toContain('only vendors');
    expect(await errorOf(db, 'anon', `select public.save_vendor_shop(${q(shop())})`)).not.toBeNull();
    const id = await newVendor();
    expect(await errorOf(db, id, `select public.save_vendor_shop(${q(shop({ offers: [offer({ id: ID.offerA2 })] }))})`)).toContain('unknown offer');
    expect((await db.query<{ title: string }>(`select title from offers where id = '${ID.offerA2}'`)).rows[0]?.title).toBe('Fix pipe');
  });
});

describe('approval rules', () => {
  const ready = async (): Promise<string> => {
    const id = await newVendor();
    await save(id, shop());
    await as(db, id, `select public.set_vendor_photo('${id}/profile-1.jpg')`);
    return id;
  };

  it('a shop that is not complete cannot be sent for approval, and the server says what is missing', async () => {
    const id = await newVendor();
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('add your shop name');
    await save(id, shop({ offers: [], schedule: [] }));
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('profile photo');
    await as(db, id, `select public.set_vendor_photo('${id}/p.jpg')`);
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('weekly hours');
    await save(id, shop({ offers: [] }));
    expect(await errorOf(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`)).toContain('a service or product');
  });
  it('a complete shop can be sent, taken back, and sent again', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await row(id)).toMatchObject({ approval_status: 'pending', approved: false });
    await as(db, id, `update vendors set approval_status = 'draft' where id = '${id}'`);
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect((await row(id))['approval_status']).toBe('pending');
  });
  it('a vendor can never approve themselves, in any way', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await errorOf(db, id, `update vendors set approval_status = 'approved' where id = '${id}'`)).toContain('only the franchise');
    expect(await errorOf(db, id, `update vendors set approved = true where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, id, `update vendors set franchise_id = '${ID.fB}' where id = '${id}'`)).not.toBeNull();
    expect(await row(id)).toMatchObject({ approval_status: 'pending', approved: false, franchise_id: ID.fA });
  });
  it('the franchise approves, then the vendor can go online and the shop shows on the public map', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect(await errorOf(db, id, `update vendors set online = true where id = '${id}'`)).toContain('must be approved');
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(true);
    await as(db, id, `update vendors set online = true where id = '${id}'`);
    const visible = await as<{ id: string }>(db, 'anon', `select id from vendors where id = '${id}'`);
    expect(visible).toHaveLength(1);
    expect(await as(db, 'anon', `select 1 from offers where vendor_id = '${id}'`)).toHaveLength(1);
  });
  it('another franchise cannot approve; a rejected shop can be fixed and sent again', async () => {
    const id = await ready();
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    await as(db, ID.vendorB, `update vendors set approval_status = 'approved' where id = '${id}'`).catch(() => undefined);
    expect((await row(id))['approval_status']).toBe('pending');
    await as(db, ID.master, `update vendors set approval_status = 'rejected' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(false);
    await as(db, id, `update vendors set approval_status = 'pending' where id = '${id}'`);
    expect((await row(id))['approval_status']).toBe('pending');
  });
  it('an approved shop that is changed to unapproved goes offline-safe: approved always follows the status', async () => {
    const id = await ready();
    await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); // dashboard / service role: no signed-in user
    await db.exec(`update vendors set approval_status = 'approved', online = true where id = '${id}'`);
    expect((await row(id))['approved']).toBe(true);
    await db.exec(`update vendors set approval_status = 'rejected' where id = '${id}'`);
    expect((await row(id))['approved']).toBe(false);
    expect(await as(db, 'anon', `select 1 from vendors where id = '${id}'`)).toHaveLength(0);
  });
});

describe('profile photo', () => {
  it('can only point inside the vendor’s own folder', async () => {
    const id = await newVendor();
    for (const bad of [`${ID.vendorA}/x.jpg`, '../x.jpg', `${id}/a/b.jpg`, '', `${id}/`]) {
      expect(await errorOf(db, id, `select public.set_vendor_photo('${bad}')`), bad).toContain('invalid photo path');
    }
    expect(await errorOf(db, id, `update vendors set profile_photo_path = 'x' where id = '${id}'`)).not.toBeNull();
    await as(db, id, `select public.set_vendor_photo('${id}/me.jpg')`);
    expect((await row(id))['profile_photo_path']).toBe(`${id}/me.jpg`);
  });
  it('customers cannot set a shop photo', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_vendor_photo('${ID.custA}/x.jpg')`)).toContain('only vendors');
  });
  it('storage: anyone can read vendor photos, but only the owner writes into their own folder', async () => {
    const id = await newVendor();
    await as(db, id, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${id}/me.jpg')`);
    expect(await errorOf(db, id, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${ID.vendorA}/evil.jpg')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into storage.objects (bucket_id, name) values ('vendor-photos', '${ID.custA}/x.jpg')`)).toBeNull();
    expect(await as(db, 'anon', `select 1 from storage.objects where bucket_id = 'vendor-photos' and name = '${id}/me.jpg'`)).toHaveLength(1);
    expect(await as(db, ID.vendorA, `delete from storage.objects where name = '${id}/me.jpg' returning 1`)).toHaveLength(0);
  });
});
''')

p.replace_once("packages/discovery/src/search.test.ts", r'''import { clusterPins } from './cluster';

const plumbing = 'cat-plumbing';
const clean = 'cat-clean';
const base = (o: Partial<VendorListing> & { id: string }): VendorListing => ({
''', r'''import { clusterPins } from './cluster';

const plumbing = '00000000-0000-4000-8000-000000000101';
const clean = 'cat-clean';
const base = (o: Partial<VendorListing> & { id: string }): VendorListing => ({
''')

p.replace_once("packages/supabase/package.json", r'''{
  "name": "@lelelolo/supabase",
  "version": "0.0.2",
  "private": true,
  "main": "src/index.ts",
''', r'''{
  "name": "@lelelolo/supabase",
  "version": "0.0.1",
  "private": true,
  "main": "src/index.ts",
''')
p.replace_once("packages/supabase/package.json", r'''    "@supabase/supabase-js": "^2.46.0",
    "@lelelolo/types": "*",
    "zod": "^3.23.8"
  },
  "peerDependencies": {
''', r'''    "@supabase/supabase-js": "^2.46.0",
    "@lelelolo/types": "*",
    "zod": "^3.23.8",
    "@lelelolo/vendor-core": "*"
  },
  "peerDependencies": {
''')

p.replace_once("packages/supabase/src/hooks.ts", r'''import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import type { MessageView, OrderView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';

export type Apis = { orders: OrdersApi; chat: ChatApi };

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
''', r'''import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import { seedCategories, type CategoryInfo, type MessageView, type OrderView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createShopApi, type ShopApi } from './shop';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';

export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi };

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
''')
p.replace_once("packages/supabase/src/hooks.ts", r'''  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client) } : null), [client]);
  };

''', r'''  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client) } : null), [client]);
  };

''')
p.replace_once("packages/supabase/src/hooks.ts", r'''  };

  return { useApis, useOrders, useOrderDetail, useChat };
};
''', r'''  };

  /** Categories from Supabase, or the built-in starting list when it is not configured or cannot be reached. */
  const useCategories = (): { categories: readonly CategoryInfo[]; source: 'live' | 'sample' } => {
    const apis = useApis();
    const [live, setLive] = useState<CategoryInfo[] | null>(null);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      void apis.shop.listCategories().then((r) => { if (alive && r.ok && r.data.length > 0) setLive(r.data); });
      return () => { alive = false; };
    }, [apis]);
    return live ? { categories: live, source: 'live' } : { categories: seedCategories, source: 'sample' };
  };

  return { useApis, useOrders, useOrderDetail, useChat, useCategories };
};
''')

p.replace_once("packages/supabase/src/index.ts", r'''export * from './chat';
export * from './hooks';
''', r'''export * from './chat';
export * from './hooks';
export * from './shop';
''')

p.create("packages/supabase/src/shop.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { OfferDraftSchema, type ShopDraft } from '@lelelolo/vendor-core';
import { createShopApi, shopPayload } from './shop';

const uid = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const CAT = '00000000-0000-4000-8000-000000000101';

/** Query-builder stand-in: every call returns itself; awaiting gives the next queued result (or the default). */
const fake = (results: { data?: unknown; error?: { message: string } | null }[], extra: Record<string, unknown> = {}) => {
  const spy = vi.fn();
  const queue = [...results];
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop in extra) return extra[prop];
      if (prop === 'then') { const r = queue.length > 1 ? queue.shift() : queue[0]; return (res: (v: unknown) => void) => res({ data: r?.data ?? null, error: r?.error ?? null }); }
      return (...args: unknown[]) => { spy(prop, ...args); return new Proxy(chain, handler); };
    },
  };
  return { client: new Proxy(chain, handler) as unknown as SupabaseClient, spy };
};

const offer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 35000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const shop: ShopDraft = { shopName: '  Somchai  ', categoryId: CAT, profilePhotoUri: 'file://p.jpg', location: { lat: 13.75, lng: 100.5 }, offers: [offer], schedule: [{ weekday: 1, start: '09:00', end: '17:00' }] };

describe('shop payload', () => {
  it('trims the name, sends the location and offers, and never anything about approval or the photo file', () => {
    const p = shopPayload(shop);
    expect(p).toMatchObject({ shopName: 'Somchai', categoryId: CAT, lat: 13.75, lng: 100.5 });
    expect(p.offers[0]).toMatchObject({ id: null, title: 'Fix tap', priceMinor: 35000, paymentMethods: ['cash'] });
    expect(JSON.stringify(p)).not.toMatch(/approv|online|file:/i);
  });
  it('sends null for a missing location and keeps an existing offer id', () => {
    const p = shopPayload({ ...shop, location: null, offers: [{ ...offer, id: uid(1) }] });
    expect(p.lat).toBeNull();
    expect(p.offers[0]?.id).toBe(uid(1));
  });
});

describe('shop api', () => {
  it('saves through the server function and returns offer ids in order', async () => {
    const { client, spy } = fake([{ data: { offerIds: [uid(1)] } }]);
    const r = await createShopApi(client).saveShop(shop);
    expect(r).toEqual({ ok: true, data: [uid(1)] });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_vendor_shop', { p_shop: expect.objectContaining({ shopName: 'Somchai' }) });
  });
  it('refuses a sample (non-uuid) category before calling the server', async () => {
    const { client, spy } = fake([{ data: null }]);
    const r = await createShopApi(client).saveShop({ ...shop, categoryId: 'cat-plumbing' });
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('turns server messages into plain words and hides unknown ones', async () => {
    const a = fake([{ error: { message: 'shop is not ready: add your profile photo' } }]);
    expect(await createShopApi(a.client).submitForApproval(uid(1))).toEqual({ ok: false, message: 'Add your profile photo before sending for approval' });
    const b = fake([{ error: { message: 'shop must be approved before going online' } }]);
    expect(await createShopApi(b.client).setOnline(uid(1), true)).toEqual({ ok: false, message: 'Your shop must be approved before you can go online' });
    const c = fake([{ error: { message: 'duplicate key value violates unique constraint "pg_internal"' } }]);
    expect(await createShopApi(c.client).saveShop(shop)).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
  it('loads the saved shop with its offers', async () => {
    const vendor = { shop_name: 'Saved', category_id: CAT, lat: 13.7, lng: 100.5, schedule: [{ weekday: 2, start: '08:00', end: '12:00' }], approval_status: 'pending', online: false, profile_photo_path: `${uid(1)}/p.jpg` };
    const offers = [{ id: uid(2), title: 'Fix', price_minor: 1000, price_is_from: true, duration_minutes: null, service_location: 'either', payment_methods: ['cash', 'promptpay'], active: false }];
    const { client } = fake([{ data: vendor }, { data: offers }]);
    const r = await createShopApi(client).loadShop(uid(1));
    expect(r.ok && r.data).toMatchObject({ shopName: 'Saved', approval: 'pending', location: { lat: 13.7, lng: 100.5 }, profilePhotoPath: `${uid(1)}/p.jpg` });
    expect(r.ok && r.data?.offers[0]).toMatchObject({ id: uid(2), priceIsFrom: true, active: false, paymentMethods: ['cash', 'promptpay'] });
  });
  it('a vendor with no shop row yet loads as null; a malformed row is an error, not garbage', async () => {
    expect(await createShopApi(fake([{ data: null }]).client).loadShop(uid(1))).toEqual({ ok: true, data: null });
    const bad = fake([{ data: { shop_name: 5 } }, { data: [] }]);
    expect((await createShopApi(bad.client).loadShop(uid(1))).ok).toBe(false);
  });
  it('lists categories', async () => {
    const { client } = fake([{ data: [{ id: CAT, name: 'Plumbing' }] }]);
    expect(await createShopApi(client).listCategories()).toEqual({ ok: true, data: [{ id: CAT, name: 'Plumbing' }] });
  });
});

describe('profile photo upload', () => {
  const storage = (uploadError: { message: string } | null) => {
    const upload = vi.fn(async () => ({ data: {}, error: uploadError }));
    return { upload, extra: { storage: { from: () => ({ upload, getPublicUrl: (p: string) => ({ data: { publicUrl: `https://x/${p}` } }) }) } } };
  };
  it('uploads into the vendor’s own folder, then records the path with the server function', async () => {
    const s = storage(null);
    const { client, spy } = fake([{ data: null }], s.extra);
    const r = await createShopApi(client, async () => new ArrayBuffer(10)).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect(r.ok && r.data).toMatch(new RegExp(`^${uid(1)}/profile-\\d+\\.jpg$`));
    expect(s.upload).toHaveBeenCalledWith(expect.stringMatching(new RegExp(`^${uid(1)}/`)), expect.anything(), expect.objectContaining({ contentType: 'image/jpeg' }));
    expect(spy).toHaveBeenCalledWith('rpc', 'set_vendor_photo', { p_path: expect.stringContaining(uid(1)) });
  });
  it('does not record anything when the upload fails, and never shows the raw error', async () => {
    const s = storage({ message: 'StorageApiError: bucket policy xyz' });
    const { client, spy } = fake([{ data: null }], s.extra);
    const r = await createShopApi(client, async () => new ArrayBuffer(10)).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect(r).toEqual({ ok: false, message: 'The photo could not be uploaded. Check your connection and try again' });
    expect(spy).not.toHaveBeenCalledWith('rpc', 'set_vendor_photo', expect.anything());
  });
  it('rejects an unreadable, empty or oversized photo before uploading', async () => {
    const s = storage(null);
    const { client } = fake([{ data: null }], s.extra);
    const api = (read: () => Promise<ArrayBuffer>) => createShopApi(client, read).uploadProfilePhoto(uid(1), 'file://p.jpg');
    expect((await api(async () => { throw new Error('x'); })).ok).toBe(false);
    expect((await api(async () => new ArrayBuffer(0))).ok).toBe(false);
    expect((await api(async () => new ArrayBuffer(6 * 1024 * 1024))).ok).toBe(false);
    expect(s.upload).not.toHaveBeenCalled();
  });
});
''')

p.create("packages/supabase/src/shop.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { PaymentMethodSchema, ServiceLocationSchema, type CategoryInfo } from '@lelelolo/types';
import type { ApprovalState, OfferDraft, ServerShop, ShopDraft } from '@lelelolo/vendor-core';
import { failed, ok, unexpected, type ApiResult } from './result';

export const PHOTO_BUCKET = 'vendor-photos';

const ScheduleRow = z.array(z.object({ weekday: z.number().int().min(0).max(6), start: z.string(), end: z.string() }));
const VendorRow = z.object({
  shop_name: z.string(), category_id: z.string().uuid().nullable(), lat: z.number().nullable(), lng: z.number().nullable(),
  schedule: ScheduleRow, approval_status: z.enum(['draft', 'pending', 'approved', 'rejected']), online: z.boolean(), profile_photo_path: z.string().nullable(),
});
const OfferRow = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string() });
const SaveResult = z.object({ offerIds: z.array(z.string().uuid()) });

/** The exact JSON the save_vendor_shop function expects (see 0005). Nothing else about the shop is sent. */
export const shopPayload = (shop: ShopDraft) => ({
  shopName: shop.shopName.trim(),
  categoryId: shop.categoryId,
  lat: shop.location?.lat ?? null,
  lng: shop.location?.lng ?? null,
  schedule: shop.schedule.map((s) => ({ weekday: s.weekday, start: s.start, end: s.end })),
  offers: shop.offers.map((o) => ({
    id: o.id ?? null, title: o.title, priceMinor: o.priceMinor, priceIsFrom: o.priceIsFrom, durationMinutes: o.durationMinutes ?? null,
    serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  })),
});

const isUuid = (v: string | null): v is string => v !== null && z.string().uuid().safeParse(v).success;

export type ReadFile = (uri: string) => Promise<ArrayBuffer>;
const readWithFetch: ReadFile = async (uri) => (await fetch(uri)).arrayBuffer();

export type ShopStatus = { approval: ApprovalState; online: boolean };

export const createShopApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => ({
  async listCategories(): Promise<ApiResult<CategoryInfo[]>> {
    const { data, error } = await client.from('categories').select('id, name').order('name');
    if (error) return failed(error);
    const rows = z.array(CategoryRow).safeParse(data);
    return rows.success ? ok(rows.data) : unexpected();
  },

  /** The shop saved online, or null when this account has none yet. */
  async loadShop(userId: string): Promise<ApiResult<ServerShop | null>> {
    const [v, o] = await Promise.all([
      client.from('vendors').select('shop_name, category_id, lat, lng, schedule, approval_status, online, profile_photo_path').eq('id', userId).maybeSingle(),
      client.from('offers').select('id, title, price_minor, price_is_from, duration_minutes, service_location, payment_methods, active').eq('vendor_id', userId).order('title'),
    ]);
    if (v.error) return failed(v.error);
    if (o.error) return failed(o.error);
    if (v.data === null) return ok(null);
    const vendor = VendorRow.safeParse(v.data);
    const offers = z.array(OfferRow).safeParse(o.data);
    if (!vendor.success || !offers.success) return unexpected();
    const r = vendor.data;
    return ok({
      shopName: r.shop_name, categoryId: r.category_id, profilePhotoPath: r.profile_photo_path,
      location: r.lat !== null && r.lng !== null ? { lat: r.lat, lng: r.lng } : null,
      schedule: r.schedule, approval: r.approval_status, online: r.online,
      offers: offers.data.map<OfferDraft>((x) => ({
        id: x.id, title: x.title, priceMinor: x.price_minor, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
        serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active,
      })),
    });
  },

  /** Saves the whole shop. Resolves to the server ids of the offers, in the order sent. */
  async saveShop(shop: ShopDraft): Promise<ApiResult<string[]>> {
    if (shop.categoryId !== null && !isUuid(shop.categoryId)) return { ok: false, message: 'Pick a category from the list' };
    const { data, error } = await client.rpc('save_vendor_shop', { p_shop: shopPayload(shop) });
    if (error) return failed(error);
    const res = SaveResult.safeParse(data);
    return res.success ? ok(res.data.offerIds) : unexpected();
  },

  /** Uploads the picked photo into the vendor's own folder and records it on the shop. Resolves to the stored path. */
  async uploadProfilePhoto(userId: string, uri: string): Promise<ApiResult<string>> {
    let bytes: ArrayBuffer;
    try { bytes = await readFile(uri); } catch { return { ok: false, message: 'Could not read that photo. Please pick it again' }; }
    if (bytes.byteLength === 0) return { ok: false, message: 'That photo is empty. Please pick another' };
    if (bytes.byteLength > 5 * 1024 * 1024) return { ok: false, message: 'That photo is too large (5 MB at most)' };
    const path = `${userId}/profile-${Date.now()}.jpg`;
    const up = await client.storage.from(PHOTO_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
    if (up.error) return { ok: false, message: 'The photo could not be uploaded. Check your connection and try again' };
    const { error } = await client.rpc('set_vendor_photo', { p_path: path });
    return error ? failed(error) : ok(path);
  },

  publicPhotoUrl(path: string): string {
    return client.storage.from(PHOTO_BUCKET).getPublicUrl(path).data.publicUrl;
  },

  /** The server checks the shop is complete and says what is missing if it is not. */
  async submitForApproval(userId: string): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ approval_status: 'pending' }).eq('id', userId);
    return error ? failed(error) : ok(null);
  },

  async setOnline(userId: string, online: boolean): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ online }).eq('id', userId);
    return error ? failed(error) : ok(null);
  },

  /** Current approval and online state, so a decision made by the franchise shows up in the app. */
  async fetchStatus(userId: string): Promise<ApiResult<ShopStatus | null>> {
    const { data, error } = await client.from('vendors').select('approval_status, online').eq('id', userId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = z.object({ approval_status: z.enum(['draft', 'pending', 'approved', 'rejected']), online: z.boolean() }).safeParse(data);
    return row.success ? ok({ approval: row.data.approval_status, online: row.data.online }) : unexpected();
  },
});
export type ShopApi = ReturnType<typeof createShopApi>;
''')

p.replace_once("packages/types/src/orderView.ts", r'''    [/service not found/i, 'That service is no longer offered'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
  ];
  const hit = rules.find(([re]) => re.test(message));
  return hit ? hit[1] : 'Something went wrong. Please try again';
''', r'''    [/service not found/i, 'That service is no longer offered'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
    [/must be approved before going online/i, 'Your shop must be approved before you can go online'],
    [/only the franchise can approve/i, 'Only your franchise can approve a shop'],
    [/choose a category first/i, 'Choose a category first'],
    [/every service needs a title/i, 'Every service needs a title'],
    [/choose at least one payment method/i, 'Choose at least one payment method for every service'],
    [/invalid weekly hours/i, 'Check your weekly hours: each opening time must be before its closing time'],
    [/invalid price/i, 'Check the price of your services'],
    [/not linked to a franchise/i, 'Your account is not linked to a city yet. Please contact support'],
  ];
  const missing = /shop is not ready: add your (.+)/i.exec(message);
  if (missing?.[1]) return `Add your ${missing[1]} before sending for approval`;
  const hit = rules.find(([re]) => re.test(message));
  return hit ? hit[1] : 'Something went wrong. Please try again';
''')

p.replace_once("packages/types/src/seed.ts", r'''export type CategoryInfo = { id: string; name: string };
export const seedCategories: readonly CategoryInfo[] = [
  { id: 'cat-plumbing', name: 'Plumbing' },
  { id: 'cat-cleaning', name: 'Cleaning' },
  { id: 'cat-electric', name: 'Electrician' },
  { id: 'cat-dentist', name: 'Dentist' },
];
''', r'''export type CategoryInfo = { id: string; name: string };
export const seedCategories: readonly CategoryInfo[] = [
  { id: '00000000-0000-4000-8000-000000000101', name: 'Plumbing' },
  { id: '00000000-0000-4000-8000-000000000102', name: 'Cleaning' },
  { id: '00000000-0000-4000-8000-000000000103', name: 'Electrician' },
  { id: '00000000-0000-4000-8000-000000000104', name: 'Dentist' },
];
''')

p.replace_once("packages/vendor-core/src/shop.ts", r'''
export const OfferDraftSchema = z.object({
  title: z.string().trim().min(1, 'Add a title').max(120),
  priceMinor: z.number().int().nonnegative(),
''', r'''
export const OfferDraftSchema = z.object({
  id: z.string().uuid().optional(), // set once the offer exists on the server
  title: z.string().trim().min(1, 'Add a title').max(120),
  priceMinor: z.number().int().nonnegative(),
''')
p.replace_once("packages/vendor-core/src/shop.ts", r'''  categoryId: string | null;
  profilePhotoUri: string | null;
  offers: readonly OfferDraft[];
  schedule: readonly ScheduleSlot[];
};

export type PublishBlocker = 'shop_name' | 'category' | 'profile_photo' | 'offer' | 'payment_method' | 'schedule';

/** What is still missing before a shop can be sent for approval. A profile photo is required (design: Vendors). */
''', r'''  categoryId: string | null;
  profilePhotoUri: string | null;
  /** Where the photo lives on the server once uploaded (folder/file inside the vendor-photos bucket). */
  profilePhotoPath?: string | null;
  location?: { lat: number; lng: number } | null;
  offers: readonly OfferDraft[];
  schedule: readonly ScheduleSlot[];
};

export type PublishBlocker = 'shop_name' | 'category' | 'profile_photo' | 'location' | 'offer' | 'payment_method' | 'schedule';

/** What is still missing before a shop can be sent for approval. A profile photo is required (design: Vendors). */
''')
p.replace_once("packages/vendor-core/src/shop.ts", r'''  if (shop.shopName.trim().length === 0) blockers.push('shop_name');
  if (!shop.categoryId) blockers.push('category');
  if (!shop.profilePhotoUri) blockers.push('profile_photo');
  const activeOffers = shop.offers.filter((o) => o.active);
  if (activeOffers.length === 0) blockers.push('offer');
''', r'''  if (shop.shopName.trim().length === 0) blockers.push('shop_name');
  if (!shop.categoryId) blockers.push('category');
  if (!shop.profilePhotoUri && !shop.profilePhotoPath) blockers.push('profile_photo');
  if (!shop.location) blockers.push('location');
  const activeOffers = shop.offers.filter((o) => o.active);
  if (activeOffers.length === 0) blockers.push('offer');
''')
p.replace_once("packages/vendor-core/src/shop.ts", r'''  category: 'Choose a category',
  profile_photo: 'Add a profile photo',
  offer: 'Add at least one service or product',
  payment_method: 'Choose how customers can pay',
''', r'''  category: 'Choose a category',
  profile_photo: 'Add a profile photo',
  location: 'Set your shop location',
  offer: 'Add at least one service or product',
  payment_method: 'Choose how customers can pay',
''')

p.replace_once("packages/vendor-core/src/store.test.ts", r'''import { describe, expect, it } from 'vitest';
import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from './store';
import { OfferDraftSchema } from './shop';
import { openDay } from './schedule';
''', r'''import { describe, expect, it } from 'vitest';
import { initialVendorState, isBlankShop, vendorReducer, type ServerShop, type VendorAction, type VendorState } from './store';
import { OfferDraftSchema } from './shop';
import { openDay } from './schedule';
''')
p.replace_once("packages/vendor-core/src/store.test.ts", r'''
const complete = (): VendorState => run(initialVendorState(T0),
  { type: 'set_name', name: 'Somchai' }, { type: 'set_category', categoryId: 'c1' }, { type: 'set_photo', uri: 'file://p.jpg' },
  { type: 'add_offer', offer }, { type: 'set_schedule', schedule: openDay([], 1) });

''', r'''
const complete = (): VendorState => run(initialVendorState(T0),
  { type: 'set_name', name: 'Somchai' }, { type: 'set_category', categoryId: 'c1' }, { type: 'set_photo', uri: 'file://p.jpg' }, { type: 'set_location', lat: 13.75, lng: 100.5 },
  { type: 'add_offer', offer }, { type: 'set_schedule', schedule: openDay([], 1) });

''')
p.replace_once("packages/vendor-core/src/store.test.ts", r'''  });
});
''', r'''  });
});

describe('syncing with the server', () => {
  const id1 = '123e4567-e89b-12d3-a456-426614174001';
  it('stores the server ids on offers, in the order they were sent', () => {
    const two = run(complete(), { type: 'add_offer', offer: { ...offer, title: 'B' } });
    const s = run(two, { type: 'offers_saved', ids: [id1, '123e4567-e89b-12d3-a456-426614174002'] });
    expect(s.offers.map((o) => o.id)).toEqual([id1, '123e4567-e89b-12d3-a456-426614174002']);
  });
  it('ignores a late answer when the offer list changed meanwhile', () => {
    const s = complete();
    expect(run(s, { type: 'offers_saved', ids: [id1, 'extra'] })).toEqual(s);
  });
  it('an uploaded photo path replaces the need for the local file', () => {
    const s = run(complete(), { type: 'photo_uploaded', path: 'u/p.jpg' });
    expect(s.profilePhotoPath).toBe('u/p.jpg');
    expect(run(s, { type: 'set_photo', uri: 'file://new.jpg' }).profilePhotoPath).toBeNull();
  });
  it('knows when a shop is still blank', () => {
    expect(isBlankShop(initialVendorState(T0))).toBe(true);
    expect(isBlankShop(run(initialVendorState(T0), { type: 'set_name', name: 'x' }))).toBe(false);
  });
  it('adopts the shop saved online, including approval and online state', () => {
    const server: ServerShop = { shopName: 'Saved', categoryId: 'c', profilePhotoPath: 'u/p.jpg', location: { lat: 1, lng: 2 }, offers: [{ ...offer, id: id1 }], schedule: openDay([], 1), approval: 'approved', online: true };
    const s = run(initialVendorState(T0), { type: 'adopt_server', shop: server });
    expect(s).toMatchObject({ shopName: 'Saved', approval: 'approved', online: true, profilePhotoUri: null });
    expect(run(initialVendorState(T0), { type: 'adopt_server', shop: { ...server, approval: 'pending' } }).online).toBe(false);
  });
  it('follows the server decision: approval turns on, rejection forces offline', () => {
    const s = run(complete(), { type: 'submit_for_approval' }, { type: 'server_status', approval: 'approved', online: false });
    expect(s).toMatchObject({ approval: 'approved', online: false });
    expect(run(s, { type: 'server_status', approval: 'approved', online: true }).online).toBe(true);
    expect(run(s, { type: 'server_status', approval: 'rejected', online: true })).toMatchObject({ approval: 'rejected', online: false });
  });
});
''')

p.replace_once("packages/vendor-core/src/store.ts", r'''
export const initialVendorState = (nowMs: number): VendorState => ({
  shopName: '', categoryId: null, profilePhotoUri: null, offers: [], schedule: [],
  approval: 'draft', online: false, lastActiveAtMs: nowMs, notice: null,
});

export type VendorAction =
''', r'''
export const initialVendorState = (nowMs: number): VendorState => ({
  shopName: '', categoryId: null, profilePhotoUri: null, profilePhotoPath: null, location: null, offers: [], schedule: [],
  approval: 'draft', online: false, lastActiveAtMs: nowMs, notice: null,
});

/** What the server holds for this vendor (offers carry their ids). */
export type ServerShop = Pick<ShopDraft, 'shopName' | 'categoryId' | 'profilePhotoPath' | 'location' | 'offers' | 'schedule'> & { approval: ApprovalState; online: boolean };

/** True while nothing has been entered yet, so the server copy can be adopted without losing work. */
export const isBlankShop = (s: ShopDraft): boolean =>
  s.shopName.trim() === '' && s.categoryId === null && !s.profilePhotoUri && !s.profilePhotoPath && !s.location && s.offers.length === 0 && s.schedule.length === 0;

export type VendorAction =
''')
p.replace_once("packages/vendor-core/src/store.ts", r'''  | { type: 'set_category'; categoryId: string }
  | { type: 'set_photo'; uri: string }
  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'toggle_offer'; index: number }
''', r'''  | { type: 'set_category'; categoryId: string }
  | { type: 'set_photo'; uri: string }
  | { type: 'set_location'; lat: number; lng: number }
  | { type: 'photo_uploaded'; path: string }
  | { type: 'offers_saved'; ids: readonly string[] } // server ids, in the order sent
  | { type: 'server_status'; approval: ApprovalState; online: boolean } // the server's current answer
  | { type: 'adopt_server'; shop: ServerShop } // load what is saved online into an empty shop
  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'toggle_offer'; index: number }
''')
p.replace_once("packages/vendor-core/src/store.ts", r'''    case 'set_name': return { ...state, shopName: action.name };
    case 'set_category': return { ...state, categoryId: action.categoryId };
    case 'set_photo': return { ...state, profilePhotoUri: action.uri };
    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'toggle_offer':
''', r'''    case 'set_name': return { ...state, shopName: action.name };
    case 'set_category': return { ...state, categoryId: action.categoryId };
    case 'set_photo': return { ...state, profilePhotoUri: action.uri, profilePhotoPath: null };
    case 'set_location': return { ...state, location: { lat: action.lat, lng: action.lng } };
    case 'photo_uploaded': return { ...state, profilePhotoPath: action.path };
    case 'offers_saved':
      // Ignore a late answer for a list that has since changed length.
      return action.ids.length === state.offers.length ? { ...state, offers: state.offers.map((o, i) => ({ ...o, id: action.ids[i] ?? o.id })) } : state;
    case 'server_status': return { ...state, approval: action.approval, online: action.approval === 'approved' && action.online, notice: state.notice };
    case 'adopt_server':
      return { ...state, ...action.shop, profilePhotoUri: null, notice: null, online: action.shop.approval === 'approved' && action.shop.online };
    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'toggle_offer':
''')

p.replace_once("packages/vendor-core/src/vendor.test.ts", r'''
const goodOffer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 30000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const ready: ShopDraft = { shopName: 'Somchai', categoryId: 'c1', profilePhotoUri: 'file://p.jpg', offers: [goodOffer], schedule: openDay([], 1) };

describe('publish readiness', () => {
''', r'''
const goodOffer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 30000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const ready: ShopDraft = { shopName: 'Somchai', categoryId: 'c1', profilePhotoUri: 'file://p.jpg', location: { lat: 13.75, lng: 100.5 }, offers: [goodOffer], schedule: openDay([], 1) };

describe('publish readiness', () => {
''')
p.replace_once("packages/vendor-core/src/vendor.test.ts", r'''  it('lists every missing piece, photo included', () => {
    expect(publishBlockers({ shopName: ' ', categoryId: null, profilePhotoUri: null, offers: [], schedule: [] }))
      .toEqual(['shop_name', 'category', 'profile_photo', 'offer', 'schedule']);
  });
  it('inactive offers do not count', () => {
''', r'''  it('lists every missing piece, photo included', () => {
    expect(publishBlockers({ shopName: ' ', categoryId: null, profilePhotoUri: null, offers: [], schedule: [] }))
      .toEqual(['shop_name', 'category', 'profile_photo', 'location', 'offer', 'schedule']);
  });
  it('an uploaded photo counts even when the local file is gone (new phone)', () => {
    expect(publishBlockers({ ...ready, profilePhotoUri: null, profilePhotoPath: 'u/p.jpg' })).toEqual([]);
  });
  it('a shop without a location is blocked: it could never appear on the map', () => {
    expect(publishBlockers({ ...ready, location: null })).toEqual(['location']);
    expect(publishBlockers({ ...ready, location: undefined })).toEqual(['location']);
  });
  it('inactive offers do not count', () => {
''')

p.create("supabase/migrations/0005_vendor_shop_sync.sql", r'''-- 0005: vendor shop sync (Phase 3b). A vendor's shop, hours, offers and profile photo live in Supabase.
-- Follows docs/MASTER_PLAN.md section 6 (Offer, Category) and section 7 (Vendors).
-- Tested by packages/db-tests (in-process Postgres). The storage part is skipped when the storage schema does not exist.

-- ===== Columns =====
create type app.approval_status as enum ('draft','pending','approved','rejected');

alter table vendors alter column shop_name set default '';
alter table vendors
  add column approval_status app.approval_status not null default 'draft',
  add column profile_photo_path text;
update vendors set approval_status = 'approved' where approved;

alter table offers
  add column price_is_from boolean not null default false,
  add column payment_methods app.payment_method[] not null default '{cash}',
  add constraint offers_payment_methods_nonempty check (cardinality(payment_methods) >= 1);

-- ===== Starting categories (admin can add more; same ids as packages/types/src/seed.ts) =====
insert into categories (id, group_name, name, instant_request) values
  ('00000000-0000-4000-8000-000000000101', 'Home services', 'Plumbing', true),
  ('00000000-0000-4000-8000-000000000102', 'Home services', 'Cleaning', false),
  ('00000000-0000-4000-8000-000000000103', 'Home services', 'Electrician', true),
  ('00000000-0000-4000-8000-000000000104', 'Health', 'Dentist', false)
on conflict (id) do nothing;

-- ===== Sign-up also creates the (empty) shop row for vendors =====
create or replace function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  if chosen = 'vendor' and fid is not null then
    insert into vendors (id, franchise_id) values (new.id, fid) on conflict (id) do nothing;
  end if;
  return new;
end $$;

-- Vendors who signed up before this migration.
insert into vendors (id, franchise_id)
select p.id, p.franchise_id from profiles p
where p.role = 'vendor' and p.franchise_id is not null and not exists (select 1 from vendors v where v.id = p.id);

-- ===== Rules on the shop row =====
-- approved always follows approval_status. Only the franchise staff or Master may approve; a vendor may only
-- send a ready shop for approval (draft/rejected -> pending) or take it back (pending -> draft), and can only go
-- online once approved.
create function app.enforce_vendor_rules() returns trigger language plpgsql as $$
declare
  caller uuid := auth.uid();
  privileged boolean := caller is null or app.is_master() or (tg_op = 'UPDATE' and app.is_staff_of(old.franchise_id));
  missing text;
begin
  if tg_op = 'INSERT' then
    if new.approved and new.approval_status = 'draft' then new.approval_status := 'approved'; end if;
  elsif new.approved is distinct from old.approved and new.approval_status = old.approval_status then
    new.approval_status := case when new.approved then 'approved' else 'pending' end;
  end if;
  new.approved := (new.approval_status = 'approved');

  if tg_op = 'UPDATE' and not privileged then
    if new.franchise_id <> old.franchise_id then raise exception 'cannot change franchise'; end if;
    if new.approval_status is distinct from old.approval_status then
      if not (old.approval_status in ('draft','rejected','pending') and new.approval_status in ('draft','pending')) then
        raise exception 'only the franchise can approve a shop';
      end if;
    end if;
  end if;

  if new.approval_status = 'pending' and (tg_op = 'INSERT' or old.approval_status <> 'pending') then
    missing := case
      when btrim(new.shop_name) = '' then 'shop name'
      when new.category_id is null then 'category'
      when new.profile_photo_path is null then 'profile photo'
      when new.lat is null or new.lng is null then 'shop location'
      when jsonb_typeof(new.schedule) <> 'array' or jsonb_array_length(new.schedule) = 0 then 'weekly hours'
      when not exists (select 1 from offers o where o.vendor_id = new.id and o.active) then 'a service or product'
      else null end;
    if missing is not null then raise exception 'shop is not ready: add your %', missing; end if;
  end if;

  if tg_op = 'UPDATE' and not privileged and new.online and not old.online and not new.approved then
    raise exception 'shop must be approved before going online';
  end if;
  return new;
end $$;

create trigger vendors_rules before insert or update on vendors for each row execute function app.enforce_vendor_rules();

-- ===== Save the whole shop in one step =====
-- p_shop: { shopName, categoryId, lat, lng, schedule: [{weekday,start,end}],
--           offers: [{ id?, title, priceMinor, priceIsFrom, durationMinutes?, serviceLocation, paymentMethods[], active }] }
-- Offers that are no longer listed are hidden, never deleted, because old orders point to them.
-- Returns { offerIds: [...] } in the order sent.
create function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  oid uuid; kept uuid[] := '{}';
  pays app.payment_method[];
  dur integer;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if not found or me.role <> 'vendor' then raise exception 'only vendors can save a shop'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if jsonb_typeof(sched) <> 'array' or jsonb_typeof(offs) <> 'array' then raise exception 'invalid shop data'; end if;
  if jsonb_array_length(offs) > 200 then raise exception 'too many offers'; end if;
  if cat is not null and not exists (select 1 from categories where id = cat and active) then raise exception 'unknown category'; end if;
  if jsonb_array_length(offs) > 0 and cat is null then raise exception 'choose a category first'; end if;

  for slot in select * from jsonb_array_elements(sched) loop
    if (slot->>'weekday') !~ '^[0-6]$'
       or (slot->>'start') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'end') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'start') >= (slot->>'end') then
      raise exception 'invalid weekly hours';
    end if;
  end loop;

  insert into vendors (id, franchise_id, shop_name, category_id, lat, lng, schedule, published)
  values (caller, me.franchise_id, btrim(coalesce(p_shop->>'shopName', '')), cat,
          nullif(p_shop->>'lat', '')::double precision, nullif(p_shop->>'lng', '')::double precision, sched, true)
  on conflict (id) do update set
    shop_name = excluded.shop_name, category_id = excluded.category_id,
    lat = excluded.lat, lng = excluded.lng, schedule = excluded.schedule, published = true;

  for o in select * from jsonb_array_elements(offs) loop
    if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
    if (o->>'priceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
    select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
    if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
    dur := nullif(o->>'durationMinutes', '')::integer;
    oid := nullif(o->>'id', '')::uuid;
    if oid is not null then
      update offers set title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
        price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
        service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
        active = coalesce((o->>'active')::boolean, true), category_id = cat
      where id = oid and vendor_id = caller;
      if not found then raise exception 'unknown offer'; end if;
    else
      insert into offers (franchise_id, vendor_id, category_id, title, price_minor, price_is_from, duration_minutes, service_location, payment_methods, active)
      values (me.franchise_id, caller, cat, btrim(o->>'title'), (o->>'priceMinor')::integer,
              coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
              coalesce((o->>'active')::boolean, true))
      returning id into oid;
    end if;
    kept := kept || oid;
  end loop;

  update offers set active = false where vendor_id = caller and active and not (id = any(kept));
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

revoke all on function public.save_vendor_shop(jsonb) from public, anon;
grant execute on function public.save_vendor_shop(jsonb) to authenticated;

-- The photo path may only point inside the vendor's own folder of the vendor-photos bucket.
create function public.set_vendor_photo(p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can set a shop photo'; end if;
  if p_path is null or p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  update vendors set profile_photo_path = p_path where id = auth.uid();
end $$;
revoke all on function public.set_vendor_photo(text) from public, anon;
grant execute on function public.set_vendor_photo(text) to authenticated;

-- A vendor may no longer set the photo path directly (it must pass set_vendor_photo).
revoke update on vendors from authenticated;
grant update (shop_name, category_id, lat, lng, schedule, published, online, approved, approval_status) on vendors to authenticated;

-- ===== Storage: public profile photos, each vendor writes only inside their own folder =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('vendor-photos', 'vendor-photos', true) on conflict (id) do nothing;
    execute $p$create policy vendor_photos_read on storage.objects for select to anon, authenticated using (bucket_id = 'vendor-photos')$p$;
    execute $p$create policy vendor_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_update on storage.objects for update to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_delete on storage.objects for delete to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;
''')

p.apply()
