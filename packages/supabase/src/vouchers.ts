import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  ClaimRowSchema, VoucherRowSchema, WayRowSchema, toClaimView, toVoucherView, toWayToEarn, voucherProblem, wholeNumber,
  type ClaimView, type VoucherDraft, type VoucherView, type WayToEarn,
} from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

const VOUCHER_COLUMNS = 'id, vendor_id, title, coin_price, stock, per_customer_limit, valid_days, ends_at, active, vendors(shop_name)';

/** Coin vouchers: a Vendor makes them, a Customer claims them with coins, the Vendor redeems the code in store (migration 0054). Ways to earn (0055). */
export const createVouchersApi = (client: SupabaseClient, getUserId: () => string | null) => ({
  /** Live vouchers for the Catalogue. */
  async catalogue(): Promise<ApiResult<VoucherView[]>> {
    const { data, error } = await client.from('vouchers').select(VOUCHER_COLUMNS).eq('active', true).order('created_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const parsed = z.array(VoucherRowSchema).safeParse(data);
    if (!parsed.success) return unexpected();
    const now = Date.now();
    return ok(parsed.data.map(toVoucherView).filter((v) => v.endsAtMs === null || v.endsAtMs > now));
  },
  /** The signed-in Vendor's own vouchers, switched-off ones included. */
  async mine(): Promise<ApiResult<VoucherView[]>> {
    const userId = getUserId();
    if (!userId) return unexpected();
    const { data, error } = await client.from('vouchers').select(VOUCHER_COLUMNS).eq('vendor_id', userId).order('created_at', { ascending: false });
    if (error) return failed(error);
    const parsed = z.array(VoucherRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toVoucherView)) : unexpected();
  },
  async save(d: VoucherDraft): Promise<ApiResult<string>> {
    const problem = voucherProblem(d);
    if (problem) return { ok: false, message: translate(problem) };
    const { data, error } = await client.rpc('save_voucher', {
      p_id: d.id, p_title: d.title.trim(), p_price: wholeNumber(d.coinPrice), p_stock: d.stock.trim() === '' ? null : wholeNumber(d.stock),
      p_limit: 1, p_valid_days: wholeNumber(d.validDays), p_ends_at: null, p_active: d.active,
    });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },
  async claim(voucherId: string): Promise<ApiResult<{ code: string }>> {
    const { data, error } = await client.rpc('claim_voucher', { p_voucher: voucherId });
    if (error) return failed(error);
    const parsed = z.object({ code: z.string() }).safeParse(data);
    return parsed.success ? ok({ code: parsed.data.code }) : unexpected();
  },
  /** The Customer's claimed vouchers, newest first. */
  async myClaims(): Promise<ApiResult<ClaimView[]>> {
    const { data, error } = await client.from('voucher_claims').select('id, code, status, coin_price, expires_at, redeemed_at, vouchers(title, vendors(shop_name))').order('claimed_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const parsed = z.array(ClaimRowSchema).safeParse(data);
    if (!parsed.success) return unexpected();
    const now = Date.now();
    return ok(parsed.data.map((r) => toClaimView(r, now)));
  },
  /** The Vendor enters the code in store. */
  async redeem(code: string): Promise<ApiResult<{ title: string }>> {
    const { data, error } = await client.rpc('redeem_voucher', { p_code: code });
    if (error) return failed(error);
    const parsed = z.object({ title: z.string() }).safeParse(data);
    return parsed.success ? ok({ title: parsed.data.title }) : unexpected();
  },
  async waysToEarn(): Promise<ApiResult<WayToEarn[]>> {
    const { data, error } = await client.rpc('ways_to_earn');
    if (error) return failed(error);
    const parsed = z.array(WayRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toWayToEarn)) : unexpected();
  },
});
export type VouchersApi = ReturnType<typeof createVouchersApi>;
