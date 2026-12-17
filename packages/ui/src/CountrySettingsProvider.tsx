import { Fragment, useEffect, useState, useSyncExternalStore, type ReactNode } from 'react';
import { getCountrySettings, setCountrySettings, subscribeCountrySettings, type CountrySettings } from '@lelelolo/types';

/** How long the app waits for the Country before it shows amounts without a currency sign (offline start). */
export const COUNTRY_SETTINGS_WAIT_MS = 4000;

/**
 * Loads the person's Country settings (currency, time zone, distance unit) and keeps them where every formatter reads them.
 * The screens wait for the first answer (or 4 seconds) so no amount is drawn without its currency. They are drawn again only
 * when the Country really changes, for example after a sign-in in another Country. `reloadKey` asks for a new load (the sign-in state).
 */
export const CountrySettingsProvider = ({ load, reloadKey, children }: { load: (() => Promise<CountrySettings | null>) | null; reloadKey: string; children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const current = useSyncExternalStore(subscribeCountrySettings, getCountrySettings, getCountrySettings);
  useEffect(() => {
    if (!load) { setReady(true); return undefined; }
    let alive = true;
    const timer = setTimeout(() => { if (alive) setReady(true); }, COUNTRY_SETTINGS_WAIT_MS);
    void load().then((settings) => { if (!alive) return; if (settings) setCountrySettings(settings); setReady(true); }, () => { if (alive) setReady(true); });
    return () => { alive = false; clearTimeout(timer); };
  }, [load, reloadKey]);
  if (!ready) return null;
  const signature = current ? `${current.code}|${current.currency}|${current.timeZone}|${current.distanceUnit}|${current.dateFormat}` : 'none';
  return <Fragment key={signature}>{children}</Fragment>;
};
