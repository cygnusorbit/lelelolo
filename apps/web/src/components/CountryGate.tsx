'use client';
import { useEffect, useState, type ReactNode } from 'react';
import { spacing } from '@lelelolo/tokens';
import { parseCountrySettings, setCountrySettings } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { Muted } from './ui';

/** How long a page waits for the Country before it shows amounts without a currency sign. */
const WAIT_MS = 4000;

/** Loads the person's Country settings (currency, time zone) before any page draws an amount; loads again after a sign-in or sign-out. */
export const CountryGate = ({ children }: { children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const [signature, setSignature] = useState('none');
  useEffect(() => {
    const client = getClient();
    if (!client) { setReady(true); return undefined; }
    let alive = true;
    const load = async () => {
      const { data, error } = await client.rpc('my_country_settings');
      const settings = error ? null : parseCountrySettings(data);
      if (!alive) return;
      if (settings) { setCountrySettings(settings); setSignature(`${settings.code}|${settings.currency}|${settings.timeZone}`); }
      setReady(true);
    };
    const timer = setTimeout(() => { if (alive) setReady(true); }, WAIT_MS);
    void client.auth.getSession().then(load, () => { if (alive) setReady(true); });
    const { data: sub } = client.auth.onAuthStateChange((event) => { if (event === 'SIGNED_IN' || event === 'SIGNED_OUT') void load(); });
    return () => { alive = false; clearTimeout(timer); sub.subscription.unsubscribe(); };
  }, []);
  if (!ready) return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
  return <div key={signature} style={{ display: 'contents' }}>{children}</div>;
};
