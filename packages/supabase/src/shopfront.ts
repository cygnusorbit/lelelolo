import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  CouponRowSchema, OfferFrontRowSchema, PublicInfoRowSchema, toShopPublicInfo, type ShopPublicInfo, PublicShopSchema, SectionRowSchema, couponProblem, toCouponView, toOfferFront, toSectionView,
  FavouriteRowSchema, toFavouriteView, type FavouriteAlerts, type FavouriteView,
  CategoryPercentRowSchema, OfferCardRowSchema, OfferPercentRowSchema, toOfferCard, type OfferCard,
  type CouponDraft, type CouponView, type OfferFront, type PublicShop, type SectionView,
} from '@lelelolo/types';
import { getContentLanguage, translate } from '@lelelolo/i18n';
import { majorToMinor, OPTION_COLUMNS } from '@lelelolo/types';
import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';
import { createContentTextsApi } from './contentTexts';
import { failed, ok, unexpected, type ApiResult } from './result';

const OFFER_COLUMNS = 'id, type, title, price_minor, currency, discount_price_minor, discount_ends_on, duration_minutes, section_id, stock, available, photo_path, ' + OPTION_COLUMNS;

/** The shop front: description and address, sections, stock, coupons, favourites and the public page data. */
export const SHOP_IMAGE_BUCKET = 'vendor-photos';
export type ShopImageKind = 'logo' | 'banner';

export const createShopFrontApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** Verified flag, logo, banner and the category disclaimer of one shop: what a customer sees before ordering. */
    async publicInfo(vendorId: string): Promise<ApiResult<ShopPublicInfo>> {
      const { data, error } = await client.from('vendors').select('verified, founding_at, logo_path, banner_path, categories(id, disclaimer_en)').eq('id', vendorId).maybeSingle();
      if (error) return failed(error);
      const parsed = PublicInfoRowSchema.safeParse(data);
      if (!parsed.success) return unexpected();
      const info = toShopPublicInfo(parsed.data);
      // Any language but English (Thai included): its disclaimer comes from the translations. A failed lookup keeps the English text.
      if (info.categoryId) {
        const other = await createContentTextsApi(client).categoryTexts([info.categoryId], getContentLanguage());
        const text = other.ok ? other.data.get(info.categoryId)?.body : undefined;
        if (text) return ok({ ...info, disclaimerOther: text });
      }
      return ok(info);
    },
    imageUrl: (path: string): string => client.storage.from(SHOP_IMAGE_BUCKET).getPublicUrl(path).data.publicUrl,
    /** Uploads a logo or banner into the vendor's own folder and records it. Resolves to the stored path. */
    async uploadImage(userId: string, kind: ShopImageKind, uri: string): Promise<ApiResult<string>> {
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
      if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
      const path = `${userId}/${kind}-${Date.now()}.jpg`;
      const up = await client.storage.from(SHOP_IMAGE_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      const { error } = await client.rpc('set_vendor_image', { p_kind: kind, p_path: path });
      return error ? failed(error) : ok(path);
    },
    /** Uploads a picture for one service into the vendor's own folder and records it on that service. Resolves to the stored path. */
    async uploadOfferPhoto(userId: string, offerId: string, uri: string): Promise<ApiResult<string>> {
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
      if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
      const path = `${userId}/offer-${offerId.slice(0, 8)}-${Date.now()}.jpg`;
      const up = await client.storage.from(SHOP_IMAGE_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      const { error } = await client.rpc('set_offer_photo', { p_offer: offerId, p_path: path });
      return error ? failed(error) : ok(path);
    },
    clearOfferPhoto: (offerId: string): Promise<ApiResult<null>> => call('set_offer_photo', { p_offer: offerId, p_path: null }),
    clearImage: (kind: ShopImageKind): Promise<ApiResult<null>> => call('set_vendor_image', { p_kind: kind, p_path: null }),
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
    /** The section and the Available today switch. The stock is changed with the item itself (saveOffer). */
    setOfferSection: (offerId: string, sectionId: string | null, available: boolean): Promise<ApiResult<null>> =>
      call('set_offer_section', { p_offer: offerId, p_section: sectionId, p_available: available }),

    async listCoupons(): Promise<ApiResult<CouponView[]>> {
      const { data, error } = await client.from('vendor_coupons').select('id, code, percent_off, amount_off_minor, currency, min_total_minor, max_uses, used_count, expires_at, active').order('created_at', { ascending: false });
      if (error) return failed(error);
      const parsed = z.array(CouponRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toCouponView)) : unexpected();
    },
    async saveCoupon(id: string | null, draft: CouponDraft, currency: string | null, active = true): Promise<ApiResult<null>> {
      const problem = couponProblem(draft);
      if (problem) return { ok: false, message: translate(problem) };
      const value = Number(draft.value);
      return call('save_coupon', {
        p_id: id, p_code: draft.code.trim(), p_percent: draft.kind === 'percent' ? value : null, p_amount: draft.kind === 'amount' ? majorToMinor(value, currency) : null,
        p_min: draft.minTotalMajor.trim() === '' ? 0 : majorToMinor(Number(draft.minTotalMajor), currency), p_max_uses: draft.maxUses.trim() === '' ? null : Number(draft.maxUses),
        p_expires: null, p_active: active,
      });
    },

    /** The ids of this shop's best-selling services (sold twice or more, at most 3). */
    async popularOffers(vendorId: string): Promise<ApiResult<string[]>> {
      const { data, error } = await client.rpc('popular_offers', { p_vendor: vendorId });
      if (error) return failed(error);
      const parsed = z.array(z.object({ offer_id: z.string().uuid() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => r.offer_id)) : unexpected();
    },
    /** The ids of the shops with a coupon customers can use now (for the Offer tag). */
    async shopsWithOffers(): Promise<ApiResult<string[]>> {
      const { data, error } = await client.rpc('shops_with_offers');
      if (error) return failed(error);
      const parsed = z.array(z.object({ vendor_id: z.string().uuid() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => r.vendor_id)) : unexpected();
    },
    /** Offer cards: services with a live Discount price in the person's Country. The place only sorts by distance and is not stored. */
    async offerCards(center: { lat: number; lng: number } | null, visitorCountry: string | null = null, limit?: number): Promise<ApiResult<OfferCard[]>> {
      const { data, error } = await client.rpc('offer_cards', { p_lat: center?.lat ?? null, p_lng: center?.lng ?? null, p_limit: limit ?? null, p_country: visitorCountry });
      if (error) return failed(error);
      const parsed = z.array(OfferCardRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toOfferCard)) : unexpected();
    },
    /** The biggest live discount percent per Vendor, for the Offer tag on Vendor cards. */
    async offerPercents(visitorCountry: string | null = null): Promise<ApiResult<Record<string, number>>> {
      const { data, error } = await client.rpc('vendor_offer_percents', { p_country: visitorCountry });
      if (error) return failed(error);
      const parsed = z.array(OfferPercentRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(Object.fromEntries(parsed.data.filter((r) => r.percent !== null).map((r) => [r.vendor_id, r.percent as number])));
    },
    /** The biggest live discount percent per service (category), for the Service badge on Home. */
    async categoryPercents(visitorCountry: string | null = null): Promise<ApiResult<Record<string, number>>> {
      const { data, error } = await client.rpc('category_offer_percents', { p_country: visitorCountry });
      if (error) return failed(error);
      const parsed = z.array(CategoryPercentRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(Object.fromEntries(parsed.data.filter((r) => r.percent !== null).map((r) => [r.category_id, r.percent as number])));
    },
    setFavourite: (vendorId: string, on: boolean, notify = false): Promise<ApiResult<null>> => call('set_favourite', { p_vendor: vendorId, p_on: on, p_notify: notify }),
    async listFavourites(): Promise<ApiResult<FavouriteView[]>> {
      const { data, error } = await client.from('favourites').select('vendor_id, notify, notify_offer, notify_coupon');
      if (error) return failed(error);
      const parsed = z.array(FavouriteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toFavouriteView)) : unexpected();
    },
    /** Which news a follower wants about a favourite shop: it opens, a new offer, a new coupon. */
    setFavouriteAlerts: (vendorId: string, alerts: FavouriteAlerts): Promise<ApiResult<null>> =>
      call('set_favourite_alerts', { p_vendor: vendorId, p_online: alerts.online, p_offer: alerts.offer, p_coupon: alerts.coupon }),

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
