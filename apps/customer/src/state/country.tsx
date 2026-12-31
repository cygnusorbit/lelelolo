import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useLanguage } from '@lelelolo/i18n';
import { createAppearanceApi } from '@lelelolo/supabase';
import { applyLook, applyPalette } from '@lelelolo/tokens';
import type { CountryOption, GeoPoint } from '@lelelolo/types';
import { client, useAuth } from './session';

const STORAGE_KEY = 'lelelolo.country.v1';
export type PickResult = 'done' | 'blocked' | 'failed';
type CountryState = {
  countries: readonly CountryOption[];
  current: CountryOption | null;
  /** The Country a visitor picked, sent with what they load. null for a signed-in person: the server knows theirs. */
  visitorCountry: string | null;
  /** Where Look Around starts when the person picked this Country themselves. */
  pickedCenter: GeoPoint | null;
  /** Goes up when the Country changed, so everything that depends on it is loaded again. */
  version: number;
  pick: (id: string) => Promise<PickResult>;
};
const CountryContext = createContext<CountryState>({ countries: [], current: null, visitorCountry: null, pickedCenter: null, version: 0, pick: async () => 'failed' });
export const useCountry = (): CountryState => useContext(CountryContext);

/**
 * The Country button on Home. A signed-in customer's pick is kept on the server (they move to a territory there); a visitor's is kept on the phone and used at
 * their sign-in. Without a pick the Country follows the person's territory.
 */
export const CountryProvider = ({ children }: { children: ReactNode }) => {
  const { status } = useAuth();
  const { language } = useLanguage();
  const api = useMemo(() => (client ? createAppearanceApi(client) : null), []);
  const [countries, setCountries] = useState<readonly CountryOption[]>([]);
  const [pickedId, setPickedId] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const signedIn = status === 'signed_in';

  useEffect(() => { AsyncStorage.getItem(STORAGE_KEY).then(setPickedId, () => { /* a visitor without a saved pick */ }).finally(() => setLoaded(true)); }, []);
  useEffect(() => {
    if (!api || status === 'loading') return undefined;
    let alive = true;
    void api.countries(language).then((r) => { if (alive && r.ok) setCountries(r.data); });
    return () => { alive = false; };
  }, [api, status, language, version]);

  const mine = countries.find((c) => c.mine) ?? null;
  const picked = countries.find((c) => c.id === pickedId) ?? null;
  const current = signedIn ? mine : picked ?? mine;

  /** Colours and look of the Country, put in place before the screens are drawn again. */
  const refreshTheme = useCallback(async (visitor: string | null) => {
    if (!api) return;
    const [palette, look] = await Promise.all([api.palette(visitor), api.look(visitor)]);
    if (palette.ok && palette.data) applyPalette(palette.data);
    if (look.ok && look.data) applyLook(look.data);
  }, [api]);

  const pick = useCallback(async (id: string): Promise<PickResult> => {
    if (!api) return 'failed';
    if (signedIn) {
      const r = await api.pickCountry(id);
      if (!r.ok) return 'failed';
      if (r.data.blocked) return 'blocked';
    }
    setPickedId(id);
    await AsyncStorage.setItem(STORAGE_KEY, id).catch(() => { /* it still counts until the app is closed */ });
    await refreshTheme(signedIn ? null : id);
    setVersion((v) => v + 1);
    return 'done';
  }, [api, signedIn, refreshTheme]);

  // A Country picked before signing in goes with the person once they are signed in.
  const pending = signedIn && picked !== null && mine !== null && picked.id !== mine.id ? picked.id : null;
  useEffect(() => {
    if (!pending) return;
    void pick(pending).then((r) => { if (r === 'blocked' || r === 'failed') { setPickedId(null); void AsyncStorage.removeItem(STORAGE_KEY); } });
  }, [pending, pick]);
  // A visitor who comes back gets the colours of the Country they picked last time.
  useEffect(() => { if (loaded && status === 'signed_out' && pickedId) void refreshTheme(pickedId).then(() => setVersion((v) => v + 1)); }, [loaded, status]); // eslint-disable-line react-hooks/exhaustive-deps

  const value = useMemo<CountryState>(() => ({
    countries, current, visitorCountry: signedIn ? null : pickedId, pickedCenter: picked && current?.id === picked.id ? picked.center : null, version, pick,
  }), [countries, current, signedIn, pickedId, picked, version, pick]);
  return loaded ? <CountryContext.Provider value={value}>{children}</CountryContext.Provider> : null;
};
