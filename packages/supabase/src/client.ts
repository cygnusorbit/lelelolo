import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import type { SupabaseConfig } from './config';

export type KeyValueStorage = { getItem: (k: string) => Promise<string | null>; setItem: (k: string, v: string) => Promise<void>; removeItem: (k: string) => Promise<void> };

/** Pass AsyncStorage on mobile so the session survives restarts. Use only the TEST project during development. */
export const createSupabase = (config: SupabaseConfig, storage?: KeyValueStorage): SupabaseClient =>
  createClient(config.url, config.anonKey, { auth: { storage, autoRefreshToken: true, persistSession: true, detectSessionInUrl: false } });
