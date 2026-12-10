import 'react-native-url-polyfill/auto';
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
