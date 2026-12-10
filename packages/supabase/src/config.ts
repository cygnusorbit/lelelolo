export type SupabaseConfig = { url: string; anonKey: string };

/** Reads the Expo public env vars. Returns null when not configured so apps can show a setup notice instead of crashing. */
export const readSupabaseConfig = (env: Record<string, string | undefined>): SupabaseConfig | null => {
  const url = env.EXPO_PUBLIC_SUPABASE_URL?.trim();
  const anonKey = env.EXPO_PUBLIC_SUPABASE_ANON_KEY?.trim();
  if (!url || !anonKey) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'https:' && parsed.hostname !== 'localhost' && parsed.hostname !== '127.0.0.1') return null;
  } catch {
    return null;
  }
  return { url, anonKey };
};
