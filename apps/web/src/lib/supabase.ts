import { createClient, type SupabaseClient } from '@supabase/supabase-js';

let client: SupabaseClient | null = null;

/** The browser client. Null when the two public settings are missing (the pages then say how to set them). */
export const getClient = (): SupabaseClient | null => {
  if (client) return client;
  // Next inlines NEXT_PUBLIC_* only when written out in full like this.
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) return null;
  client = createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true } });
  return client;
};
