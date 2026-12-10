// Admin-controlled values arrive from Supabase later. Until then they come from env, with a safe default.
const parsed = Number(process.env.EXPO_PUBLIC_INACTIVITY_LIMIT_MINUTES);
export const INACTIVITY_LIMIT_MINUTES = Number.isFinite(parsed) && parsed >= 0 && process.env.EXPO_PUBLIC_INACTIVITY_LIMIT_MINUTES ? parsed : 30;
export const INACTIVITY_CHECK_MS = 60_000;
