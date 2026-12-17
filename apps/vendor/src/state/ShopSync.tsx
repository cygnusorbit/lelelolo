import { useCallback, useEffect, useRef, useState } from 'react';
import { translate } from '@lelelolo/i18n';
import { AppState } from 'react-native';
import { shopPayload } from '@lelelolo/supabase';
import { isBlankShop, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useApis, useAuth } from './AuthProvider';
import { useDriverMode, useDriverModeLoader } from './driverMode';

const SAVE_DELAY_MS = 1500;
const STATUS_POLL_MS = 30_000;
const HEARTBEAT_MS = 60_000;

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
  useDriverModeLoader();
  const driverMode = useDriverMode(); // null = not a driver. A driver has no shop of their own, so nothing is saved for them.
  const enabled = status === 'signed_in' && apis !== null && userId !== null && driverMode === null;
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

  // While online and the app is open, tell the server this vendor is still around (idle vendors are set offline).
  useEffect(() => {
    if (!enabled || !apis || !state.online) return undefined;
    void apis.shop.heartbeat();
    const timer = setInterval(() => { void apis.shop.heartbeat(); }, HEARTBEAT_MS);
    const sub = AppState.addEventListener('change', (next) => { if (next === 'active') void apis.shop.heartbeat(); });
    return () => { clearInterval(timer); sub.remove(); };
  }, [enabled, apis, state.online]);

  // Going offline here (switch or automatic after inactivity) must reach the server too.
  const wasOnline = useRef(false);
  useEffect(() => {
    if (enabled && apis && userId && initialised.current === userId && wasOnline.current && !state.online) void apis.shop.setOnline(userId, false);
    wasOnline.current = state.online;
  }, [enabled, apis, userId, state.online]);

  const submit = useCallback(async (): Promise<string | null> => {
    if (!enabled || !apis || !userId) { dispatch({ type: 'submit_for_approval' }); return null; }
    if (initialised.current !== userId) return translate('shop.stillLoading');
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
