import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { MyBillingSchema, toMyBilling, type MyBilling } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The Edge Function answers with { error } and a status; the text is turned into plain words like any database message. */
const functionError = async (error: unknown): Promise<string> => {
  try {
    const body: unknown = await (error as { context?: Response }).context?.json();
    const parsed = z.object({ error: z.string() }).safeParse(body);
    if (parsed.success) return parsed.data.error;
  } catch { /* no readable answer: the generic message is used */ }
  return '';
};

/** The provider's plan: what they have, and a link to Stripe's own page to start Pro or manage it. No card details ever pass through the app. */
export const createBillingApi = (client: SupabaseClient) => {
  const open = async (mode: 'checkout' | 'portal'): Promise<ApiResult<string>> => {
    const { data, error } = await client.functions.invoke('billing-checkout', { body: { mode } });
    if (error) return failed({ message: await functionError(error) });
    const parsed = z.object({ url: z.string().url() }).safeParse(data);
    return parsed.success && parsed.data.url.startsWith('https://') ? ok(parsed.data.url) : unexpected();
  };
  return {
    async mine(): Promise<ApiResult<MyBilling>> {
      const { data, error } = await client.rpc('my_billing');
      if (error) return failed(error);
      const parsed = MyBillingSchema.safeParse(data);
      return parsed.success ? ok(toMyBilling(parsed.data)) : unexpected();
    },
    startPro: () => open('checkout'),
    managePlan: () => open('portal'),
  };
};
export type BillingApi = ReturnType<typeof createBillingApi>;
