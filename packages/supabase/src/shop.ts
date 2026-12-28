import type { SupabaseClient } from '@supabase/supabase-js';
import { getContentLanguage, translate } from '@lelelolo/i18n';
import { z } from 'zod';
import { isUuid, nameFrom, PaymentMethodSchema, ServiceLocationSchema, type CategoryInfo } from '@lelelolo/types';
import { createContentTextsApi } from './contentTexts';
import type { ApprovalState, OfferDraft, ServerShop, ShopDraft } from '@lelelolo/vendor-core';
import { failed, ok, unexpected, type ApiResult } from './result';

export const PHOTO_BUCKET = 'vendor-photos';

const ScheduleRow = z.array(z.object({ weekday: z.number().int().min(0).max(6), start: z.string(), end: z.string() }));
const VendorRow = z.object({
  shop_name: z.string(), category_id: z.string().uuid().nullable(), lat: z.number().nullable(), lng: z.number().nullable(),
  schedule: ScheduleRow, approval_status: z.enum(['draft', 'pending', 'approved', 'rejected']), online: z.boolean(), profile_photo_path: z.string().nullable(),
});
const OfferRow = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const SaveResult = z.object({ offerIds: z.array(z.string().uuid()) });

/** The exact JSON the save_vendor_shop function expects (see 0005). Nothing else about the shop is sent. */
export const shopPayload = (shop: ShopDraft) => ({
  shopName: shop.shopName.trim(),
  categoryId: shop.categoryId,
  lat: shop.location?.lat ?? null,
  lng: shop.location?.lng ?? null,
  schedule: shop.schedule.map((s) => ({ weekday: s.weekday, start: s.start, end: s.end })),
  offers: shop.offers.map((o) => ({
    id: o.id ?? null, title: o.title, priceMinor: o.priceMinor, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom, durationMinutes: o.durationMinutes ?? null,
    serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  })),
});

import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';

export type ShopStatus = { approval: ApprovalState; online: boolean };

export const createShopApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => ({
  async listCategories(): Promise<ApiResult<CategoryInfo[]>> {
    const { data, error } = await client.from('categories').select('id, name, instant_request').order('sort_order');
    if (error) return failed(error);
    const rows = z.array(CategoryRow).safeParse(data);
    if (!rows.success) return unexpected();
    // Names in the person's language when the Master wrote them; a failed lookup keeps the English names.
    const names = await createContentTextsApi(client).categoryNames(getContentLanguage());
    return ok(rows.data.map((r) => ({ id: r.id, name: nameFrom(r.name, names.ok ? names.data.get(r.id) : undefined), instant: r.instant_request })));
  },

  /** The shop saved online, or null when this account has none yet. */
  async loadShop(userId: string): Promise<ApiResult<ServerShop | null>> {
    const [v, o] = await Promise.all([
      client.from('vendors').select('shop_name, category_id, lat, lng, schedule, approval_status, online, profile_photo_path').eq('id', userId).maybeSingle(),
      client.from('offers').select('id, title, price_minor, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, photo_path').eq('vendor_id', userId).order('title'),
    ]);
    if (v.error) return failed(v.error);
    if (o.error) return failed(o.error);
    if (v.data === null) return ok(null);
    const vendor = VendorRow.safeParse(v.data);
    const offers = z.array(OfferRow).safeParse(o.data);
    if (!vendor.success || !offers.success) return unexpected();
    const r = vendor.data;
    return ok({
      shopName: r.shop_name, categoryId: r.category_id, profilePhotoPath: r.profile_photo_path,
      location: r.lat !== null && r.lng !== null ? { lat: r.lat, lng: r.lng } : null,
      schedule: r.schedule, approval: r.approval_status, online: r.online,
      offers: offers.data.map<OfferDraft>((x) => ({
        id: x.id, title: x.title, priceMinor: x.price_minor, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
        serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, photoPath: x.photo_path ?? null,
      })),
    });
  },

  /** Saves the whole shop. Resolves to the server ids of the offers, in the order sent. */
  async saveShop(shop: ShopDraft): Promise<ApiResult<string[]>> {
    if (shop.categoryId !== null && !isUuid(shop.categoryId)) return { ok: false, message: translate('shop.pickCategory') };
    const { data, error } = await client.rpc('save_vendor_shop', { p_shop: shopPayload(shop) });
    if (error) return failed(error);
    const res = SaveResult.safeParse(data);
    return res.success ? ok(res.data.offerIds) : unexpected();
  },

  /** Uploads the picked photo into the vendor's own folder and records it on the shop. Resolves to the stored path. */
  async uploadProfilePhoto(userId: string, uri: string): Promise<ApiResult<string>> {
    let bytes: ArrayBuffer;
    try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
    if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
    if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
    const path = `${userId}/profile-${Date.now()}.jpg`;
    const up = await client.storage.from(PHOTO_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
    if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
    const { error } = await client.rpc('set_vendor_photo', { p_path: path });
    return error ? failed(error) : ok(path);
  },

  /** The picture the Master uploaded for a category. */
  categoryIconUrl(path: string): string {
    return client.storage.from('category-icons').getPublicUrl(path).data.publicUrl;
  },

  publicPhotoUrl(path: string): string {
    return client.storage.from(PHOTO_BUCKET).getPublicUrl(path).data.publicUrl;
  },

  /** The server checks the shop is complete and says what is missing if it is not. */
  async submitForApproval(userId: string): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ approval_status: 'pending' }).eq('id', userId);
    return error ? failed(error) : ok(null);
  },

  /** Tells the server this vendor is still around, so they are not set offline for being idle. */
  async heartbeat(): Promise<void> {
    await client.rpc('vendor_heartbeat');
  },

  async setOnline(userId: string, online: boolean): Promise<ApiResult<null>> {
    const { error } = await client.from('vendors').update({ online }).eq('id', userId);
    return error ? failed(error) : ok(null);
  },

  /** Current approval and online state, so a decision made by the franchise shows up in the app. */
  async fetchStatus(userId: string): Promise<ApiResult<ShopStatus | null>> {
    const { data, error } = await client.from('vendors').select('approval_status, online').eq('id', userId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = z.object({ approval_status: z.enum(['draft', 'pending', 'approved', 'rejected']), online: z.boolean() }).safeParse(data);
    return row.success ? ok({ approval: row.data.approval_status, online: row.data.online }) : unexpected();
  },
});
export type ShopApi = ReturnType<typeof createShopApi>;
