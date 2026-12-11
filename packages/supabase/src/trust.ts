import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { CodeRowSchema, OrderRulesRowSchema, ReliabilityRowSchema, defaultOrderRules, isCompletionCode, toOrderRules, toReliability, type OrderRules, type Reliability } from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Rescheduling, the shows-up guarantee, completion confirmation and payment confirmation. All changes go through database functions. */
export const createTrustApi = (client: SupabaseClient) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    reschedule: (orderId: string, startMs: number): Promise<ApiResult<null>> => call('reschedule_order', { p_order: orderId, p_start: new Date(startMs).toISOString() }),
    reportNoShow: (orderId: string): Promise<ApiResult<null>> => call('report_no_show', { p_order: orderId }),
    /** The customer confirms "Job done" (no code), or the provider types the 4-digit code the customer reads out. */
    async confirmCompletion(orderId: string, code?: string): Promise<ApiResult<null>> {
      if (code !== undefined && !isCompletionCode(code)) return { ok: false, message: translate('err.wrongCode') };
      return call('confirm_completion', { p_order: orderId, p_code: code === undefined ? null : code.trim() });
    },
    markPaid: (orderId: string): Promise<ApiResult<null>> => call('mark_paid', { p_order: orderId }),
    confirmPayment: (orderId: string): Promise<ApiResult<null>> => call('confirm_payment', { p_order: orderId }),

    /** Only the customer who placed the order can read its code. */
    async completionCode(orderId: string): Promise<ApiResult<string | null>> {
      const { data, error } = await client.from('order_completion_codes').select('code').eq('order_id', orderId).maybeSingle();
      if (error) return failed(error);
      const parsed = CodeRowSchema.nullable().safeParse(data);
      return parsed.success ? ok(parsed.data?.code ?? null) : unexpected();
    },
    async reliability(vendorIds: readonly string[]): Promise<ApiResult<Reliability[]>> {
      if (vendorIds.length === 0) return ok([]);
      const { data, error } = await client.from('vendor_reliability').select('vendor_id, done_count, strike_count, score').in('vendor_id', [...vendorIds]);
      if (error) return failed(error);
      const parsed = z.array(ReliabilityRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toReliability)) : unexpected();
    },
    async orderRules(franchiseId?: string): Promise<ApiResult<OrderRules>> {
      const q = client.from('franchises').select('reschedule_window_minutes, no_show_grace_minutes, late_cancel_minutes');
      const { data, error } = await (franchiseId ? q.eq('id', franchiseId) : q).limit(1).maybeSingle();
      if (error) return failed(error);
      if (data === null) return ok(defaultOrderRules);
      const parsed = OrderRulesRowSchema.safeParse(data);
      return parsed.success ? ok(toOrderRules(parsed.data)) : unexpected();
    },
  };
};
export type TrustApi = ReturnType<typeof createTrustApi>;
