import type { SupabaseClient } from '@supabase/supabase-js';

/** Calls a billing Edge Function and returns its answer, or a plain-words problem (the function's own message when it sent one). */
export const callBillingFunction = async <T,>(client: SupabaseClient, name: string, body: Record<string, unknown>): Promise<{ data: T | null; error: string | null }> => {
  const { data, error } = await client.functions.invoke(name, { body });
  if (!error) return { data: data as T, error: null };
  const context = (error as { context?: { json?: () => Promise<unknown> } }).context;
  const detail = context?.json ? ((await context.json().catch(() => null)) as { error?: unknown } | null) : null;
  return { data: null, error: typeof detail?.error === 'string' ? detail.error : 'Billing could not be reached. Try again in a moment.' };
};
