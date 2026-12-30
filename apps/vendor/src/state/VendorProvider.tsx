import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useContext, useEffect, useReducer, useRef, useState, type Dispatch, type ReactNode } from 'react';
import { AppState } from 'react-native';
import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { toItemType } from '@lelelolo/types';
import { useShopSync, type ShopSync } from './ShopSync';
import { INACTIVITY_CHECK_MS, INACTIVITY_LIMIT_MINUTES } from '../config/settings';

const KEY = 'vendor.shop.v1';

type Ctx = { state: VendorState; dispatch: Dispatch<VendorAction>; ready: boolean; sync: ShopSync };
const VendorContext = createContext<Ctx | null>(null);

export const useVendor = (): Ctx => {
  const ctx = useContext(VendorContext);
  if (!ctx) throw new Error('useVendor must be used inside VendorProvider');
  return ctx;
};

type Hydrate = { type: 'hydrate'; state: VendorState };
const reducer = (s: VendorState, a: VendorAction | Hydrate): VendorState => (a.type === 'hydrate' ? a.state : vendorReducer(s, a));

/** The shop draft is saved on the phone so a half-finished sign-up survives closing the app. */
export const VendorProvider = ({ children }: { children: ReactNode }) => {
  const [state, dispatch] = useReducer(reducer, undefined, () => initialVendorState(Date.now()));
  const [ready, setReady] = useState(false);
  const loaded = useRef(false);

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => {
        if (!raw) return;
        const saved = JSON.parse(raw) as VendorState;
        // A draft kept by an older version has no type yet.
        dispatch({ type: 'hydrate', state: { ...saved, offers: saved.offers.map((o) => ({ ...o, type: toItemType(o.type) })), lastActiveAtMs: Date.now(), notice: null } });
      })
      .catch(() => { /* unreadable draft: start fresh */ })
      .finally(() => { loaded.current = true; setReady(true); });
  }, []);

  useEffect(() => {
    if (!loaded.current) return;
    AsyncStorage.setItem(KEY, JSON.stringify(state)).catch(() => { /* will save on the next change */ });
  }, [state]);

  useEffect(() => {
    const timer = setInterval(() => dispatch({ type: 'check_inactivity', nowMs: Date.now(), limitMinutes: INACTIVITY_LIMIT_MINUTES }), INACTIVITY_CHECK_MS);
    const sub = AppState.addEventListener('change', (next) => {
      if (next === 'active') dispatch({ type: 'check_inactivity', nowMs: Date.now(), limitMinutes: INACTIVITY_LIMIT_MINUTES });
    });
    return () => { clearInterval(timer); sub.remove(); };
  }, []);

  const sync = useShopSync(state, dispatch as Dispatch<VendorAction>, ready);
  return <VendorContext.Provider value={{ state, dispatch: dispatch as Dispatch<VendorAction>, ready, sync }}>{children}</VendorContext.Provider>;
};
