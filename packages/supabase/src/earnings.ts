import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  BoostSchema, CustomerRowSchema, EarningsRowSchema, MyProSchema, toCustomerView, toMyPro,
  type CustomerView, type Earnings, type MyPro,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Earnings, customers, rebook reminders, shop visits and the provider's Pro plan (Phase 22). */
export const createEarningsApi = (client: SupabaseClient) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    async earnings(days = 30): Promise<ApiResult<Earnings>> {
      const { data, error } = await client.rpc('my_earnings', { p_days: days });
      if (error) return failed(error);
      const parsed = EarningsRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async customers(): Promise<ApiResult<CustomerView[]>> {
      const { data, error } = await client.rpc('my_customers');
      if (error) return failed(error);
      const parsed = z.array(CustomerRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toCustomerView)) : unexpected();
    },
    remind: (customerId: string): Promise<ApiResult<null>> => call('send_rebook_reminder', { p_customer: customerId }),
    /** Counts one visit to a shop. Failures are ignored on purpose: a visit counter must never get in the way of a page. */
    async recordVisit(vendorId: string): Promise<void> { await client.rpc('record_shop_visit', { p_vendor: vendorId }); },
    async myPro(): Promise<ApiResult<MyPro>> {
      const { data, error } = await client.rpc('my_pro');
      if (error) return failed(error);
      const parsed = MyProSchema.safeParse(data);
      return parsed.success ? ok(toMyPro(parsed.data)) : unexpected();
    },
    /** null clears the colour. */
    setTheme: (color: string | null): Promise<ApiResult<null>> => call('set_shop_theme', { p_color: color }),
    /** The colour customers see on a shop, or null. */
    async shopTheme(vendorId: string): Promise<string | null> {
      const { data, error } = await client.rpc('shop_theme', { p_vendor: vendorId });
      return error || typeof data !== 'string' ? null : data;
    },
    async searchBoost(): Promise<{ percent: number; ids: string[] }> {
      const { data, error } = await client.rpc('search_boost');
      const parsed = BoostSchema.safeParse(data);
      return error || !parsed.success ? { percent: 0, ids: [] } : { percent: parsed.data.percent, ids: parsed.data.vendor_ids };
    },
  };
};
export type EarningsApi = ReturnType<typeof createEarningsApi>;
