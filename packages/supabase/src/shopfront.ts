import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  CouponRowSchema, OfferFrontRowSchema, PublicShopSchema, SectionRowSchema, couponProblem, toCouponView, toOfferFront, toSectionView,
  type CouponDraft, type CouponView, type OfferFront, type PublicShop, type SectionView,
} from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

const OFFER_COLUMNS = 'id, title, price_minor, duration_minutes, section_id, stock, available';

/** The shop front: description and address, sections, stock, coupons, favourites and the public page data. */
export const createShopFrontApi = (client: SupabaseClient) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    updateFront: (description: string, address: string, comesToYou: boolean): Promise<ApiResult<null>> =>
      call('update_shop_front', { p_description: description, p_address: address, p_comes_to_you: comesToYou }),
    async getFront(vendorId: string): Promise<ApiResult<{ description: string; address: string; comesToYou: boolean }>> {
      const { data, error } = await client.from('vendors').select('description, address, comes_to_you').eq('id', vendorId).maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ description: z.string().nullable(), address: z.string().nullable(), comes_to_you: z.boolean() }).nullable().safeParse(data);
      if (!parsed.success) return unexpected();
      return ok({ description: parsed.data?.description ?? '', address: parsed.data?.address ?? '', comesToYou: parsed.data?.comes_to_you ?? true });
    },

    async listSections(vendorId: string): Promise<ApiResult<SectionView[]>> {
      const { data, error } = await client.from('shop_sections').select('id, title, sort').eq('vendor_id', vendorId).order('sort').order('created_at');
      if (error) return failed(error);
      const parsed = z.array(SectionRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toSectionView)) : unexpected();
    },
    async saveSection(id: string | null, title: string, sort: number): Promise<ApiResult<null>> {
      if (title.trim() === '') return { ok: false, message: translate('shop.err.sectionName') };
      return call('save_section', { p_id: id, p_title: title.trim(), p_sort: sort });
    },
    deleteSection: (id: string): Promise<ApiResult<null>> => call('delete_section', { p_id: id }),

    async listOffers(vendorId: string): Promise<ApiResult<OfferFront[]>> {
      const { data, error } = await client.from('offers').select(OFFER_COLUMNS).eq('vendor_id', vendorId).eq('active', true).order('title');
      if (error) return failed(error);
      const parsed = z.array(OfferFrontRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toOfferFront)) : unexpected();
    },
    setOfferFront: (offerId: string, sectionId: string | null, stock: number | null, available: boolean): Promise<ApiResult<null>> =>
      call('set_offer_front', { p_offer: offerId, p_section: sectionId, p_stock: stock, p_available: available }),

    async listCoupons(): Promise<ApiResult<CouponView[]>> {
      const { data, error } = await client.from('vendor_coupons').select('id, code, percent_off, amount_off_minor, min_total_minor, max_uses, used_count, expires_at, active').order('created_at', { ascending: false });
      if (error) return failed(error);
      const parsed = z.array(CouponRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toCouponView)) : unexpected();
    },
    async saveCoupon(id: string | null, draft: CouponDraft, active = true): Promise<ApiResult<null>> {
      const problem = couponProblem(draft);
      if (problem) return { ok: false, message: translate(problem) };
      const value = Number(draft.value);
      return call('save_coupon', {
        p_id: id, p_code: draft.code.trim(), p_percent: draft.kind === 'percent' ? value : null, p_amount: draft.kind === 'amount' ? value * 100 : null,
        p_min: draft.minTotalBaht.trim() === '' ? 0 : Number(draft.minTotalBaht) * 100, p_max_uses: draft.maxUses.trim() === '' ? null : Number(draft.maxUses),
        p_expires: null, p_active: active,
      });
    },

    setFavourite: (vendorId: string, on: boolean, notify = false): Promise<ApiResult<null>> => call('set_favourite', { p_vendor: vendorId, p_on: on, p_notify: notify }),
    async listFavourites(): Promise<ApiResult<{ vendorId: string; notify: boolean }[]>> {
      const { data, error } = await client.from('favourites').select('vendor_id, notify');
      if (error) return failed(error);
      const parsed = z.array(z.object({ vendor_id: z.string().uuid(), notify: z.boolean() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => ({ vendorId: r.vendor_id, notify: r.notify }))) : unexpected();
    },

    async publicShop(vendorId: string): Promise<ApiResult<PublicShop | null>> {
      const { data, error } = await client.rpc('public_shop', { p_vendor: vendorId });
      if (error) return failed(error);
      if (data === null) return ok(null);
      const parsed = PublicShopSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
  };
};
export type ShopFrontApi = ReturnType<typeof createShopFrontApi>;
