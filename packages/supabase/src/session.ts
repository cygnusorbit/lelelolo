import { createContext, createElement, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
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
