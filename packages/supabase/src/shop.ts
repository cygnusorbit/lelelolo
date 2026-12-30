import type { SupabaseClient } from '@supabase/supabase-js';
import { getContentLanguage, translate } from '@lelelolo/i18n';
import { z } from 'zod';
import { isUuid, nameFrom, OPTION_COLUMNS, optionsPayload, OptionRowsSchema, PaymentMethodSchema, ServiceLocationSchema, toItemType, toOptionGroups, type CategoryInfo } from '@lelelolo/types';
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
  id: z.string().uuid(), type: z.string().optional(), stock: z.number().int().nullable().optional(), title: z.string(), price_minor: z.number().int(), currency: z.string().length(3), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(), offer_option_groups: OptionRowsSchema.optional(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const OFFER_COLUMNS = 'id, type, title, price_minor, currency, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, stock, photo_path, ' + OPTION_COLUMNS;
const toOfferDraft = (x: z.infer<typeof OfferRow>): OfferDraft => ({
  id: x.id, type: toItemType(x.type), title: x.title, priceMinor: x.price_minor, currency: x.currency, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
  serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, stock: x.stock ?? null, photoPath: x.photo_path ?? null, options: x.offer_option_groups === undefined ? undefined : toOptionGroups(x.offer_option_groups),
});

/** The shop's own details, as save_vendor_shop expects them (0110). Services and products are saved one by one with save_offer. */
export const shopPayload = (shop: ShopDraft) => ({
  shopName: shop.shopName.trim(),
  categoryId: shop.categoryId,
  lat: shop.location?.lat ?? null,
  lng: shop.location?.lng ?? null,
  schedule: shop.schedule.map((s) => ({ weekday: s.weekday, start: s.start, end: s.end })),
});

/** One service or product for save_offer. The stock is sent only for a new item or when the vendor typed another number, so a sale made meanwhile is never undone. */
export const offerPayload = (o: OfferDraft, before?: OfferDraft) => ({
  id: o.id ?? null, type: o.type, title: o.title, priceMinor: o.priceMinor, currency: o.currency ?? null, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom,
  durationMinutes: o.type === 'product' ? null : o.durationMinutes ?? null, serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  ...(o.id === undefined || (o.stock ?? null) !== (before?.stock ?? null) ? { stock: o.stock ?? null } : {}),
  ...(o.options === undefined ? {} : { options: optionsPayload(o.options) }),
});

import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';

export type ShopCurrency = { currency: string; mayChange: boolean; offered: readonly string[] };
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
      client.from('offers').select(OFFER_COLUMNS).eq('vendor_id', userId).is('removed_at', null).order('title'),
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
      offers: offers.data.map(toOfferDraft),
    });
  },

  /** The vendor's services and products as the server holds them now, hidden ones included, removed ones not. */
  async loadOffers(userId: string): Promise<ApiResult<OfferDraft[]>> {
    const { data, error } = await client.from('offers').select(OFFER_COLUMNS).eq('vendor_id', userId).is('removed_at', null).order('title');
    if (error) return failed(error);
    const rows = z.array(OfferRow).safeParse(data);
    return rows.success ? ok(rows.data.map(toOfferDraft)) : unexpected();
  },

  /** Saves the shop's own details (name, category, place, hours). */
  async saveShop(shop: ShopDraft): Promise<ApiResult<null>> {
    if (shop.categoryId !== null && !isUuid(shop.categoryId)) return { ok: false, message: translate('shop.pickCategory') };
    const { error } = await client.rpc('save_vendor_shop', { p_shop: shopPayload(shop) });
    return error ? failed(error) : ok(null);
  },

  /** Saves one service or product. Resolves to its id. */
  async saveOffer(offer: OfferDraft, before?: OfferDraft): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('save_offer', { p_offer: offerPayload(offer, before) });
    if (error) return failed(error);
    return isUuid(data) ? ok(data) : unexpected();
  },

  async removeOffer(id: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('remove_offer', { p_offer: id });
    return error ? failed(error) : ok(null);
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

  /** The shop's currency, the ones the vendor may pick from, and whether the franchise lets them change it. Null when this account has no shop yet. */
  async shopCurrency(): Promise<ApiResult<ShopCurrency | null>> {
    const { data, error } = await client.rpc('my_shop_currency');
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = z.object({ currency: z.string().length(3), may_change: z.boolean(), offered: z.array(z.string().length(3)) }).safeParse(data);
    return row.success ? ok({ currency: row.data.currency, mayChange: row.data.may_change, offered: row.data.offered }) : unexpected();
  },
  /** Prices are never converted: every item is hidden until its new price is saved. */
  async setShopCurrency(currency: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_shop_currency', { p_currency: currency });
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
