"""Phase 11 (client): shop front, sections, stock, pickup/delivery, coupons, favourites.
Follows: trust.ts / platform.ts patterns, the existing order screen (apps/customer/app/order/[vendorId].tsx) and catalog screen of the vendor app.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_63_shopfront-client.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_63_shopfront-client")

TYPES = r'''import { z } from 'zod';
import { labelMap } from '@lelelolo/i18n';

export const fulfilments = ['at_my_place', 'pickup', 'delivery'] as const;
export type Fulfilment = (typeof fulfilments)[number];
export const fulfilLabel: Readonly<Record<Fulfilment, string>> = labelMap({ at_my_place: 'shop.fulfil.at_my_place', pickup: 'shop.fulfil.pickup', delivery: 'shop.fulfil.delivery' });

// ----- Rows and views -----
export const SectionRowSchema = z.object({ id: z.string().uuid(), title: z.string(), sort: z.number().int() });
export type SectionView = { id: string; title: string; sort: number };
export const toSectionView = (r: z.infer<typeof SectionRowSchema>): SectionView => ({ id: r.id, title: r.title, sort: r.sort });

export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),
  section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),
});
export type OfferFront = { id: string; title: string; priceMinor: number; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
export const isSoldOut = (available: boolean, stock: number | null): boolean => !available || (stock !== null && stock <= 0);
export const toOfferFront = (r: z.infer<typeof OfferFrontRowSchema>): OfferFront => {
  const stock = r.stock ?? null;
  const available = r.available ?? true;
  return { id: r.id, title: r.title, priceMinor: r.price_minor, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock) };
};

/** Offers in the order of the shop's sections; items without a section come last. */
export const sortBySection = <T extends { sectionId: string | null; title: string }>(offers: readonly T[], sections: readonly SectionView[]): T[] => {
  const rank = (id: string | null): number => { const i = sections.findIndex((s) => s.id === id); return i === -1 ? sections.length : i; };
  return [...offers].sort((a, b) => rank(a.sectionId) - rank(b.sectionId) || a.title.localeCompare(b.title));
};

export const CouponRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), percent_off: z.number().int().nullable(), amount_off_minor: z.number().int().nullable(),
  min_total_minor: z.number().int(), max_uses: z.number().int().nullable(), used_count: z.number().int(), expires_at: z.string().nullable(), active: z.boolean(),
});
export type CouponView = { id: string; code: string; percentOff: number | null; amountOffMinor: number | null; minTotalMinor: number; maxUses: number | null; usedCount: number; expiresAtMs: number | null; active: boolean };
export const toCouponView = (r: z.infer<typeof CouponRowSchema>): CouponView => ({
  id: r.id, code: r.code, percentOff: r.percent_off, amountOffMinor: r.amount_off_minor, minTotalMinor: r.min_total_minor,
  maxUses: r.max_uses, usedCount: r.used_count, expiresAtMs: r.expires_at === null ? null : Date.parse(r.expires_at), active: r.active,
});

export type CouponDraft = { code: string; kind: 'percent' | 'amount'; value: string; minTotalBaht: string; maxUses: string };
export const emptyCouponDraft: CouponDraft = { code: '', kind: 'percent', value: '', minTotalBaht: '', maxUses: '' };
/** Key of the problem with a coupon form, or null when it can be saved. */
export const couponProblem = (d: CouponDraft): 'shop.err.couponCode' | 'shop.err.couponValue' | 'shop.err.couponMin' | 'shop.err.couponUses' | null => {
  if (!/^[A-Za-z0-9]{3,16}$/.test(d.code.trim())) return 'shop.err.couponCode';
  const n = Number(d.value);
  if (!Number.isInteger(n) || n <= 0 || (d.kind === 'percent' && n > 90)) return 'shop.err.couponValue';
  if (d.minTotalBaht.trim() !== '' && !(Number.isInteger(Number(d.minTotalBaht)) && Number(d.minTotalBaht) >= 0)) return 'shop.err.couponMin';
  if (d.maxUses.trim() !== '' && !(Number.isInteger(Number(d.maxUses)) && Number(d.maxUses) > 0)) return 'shop.err.couponUses';
  return null;
};

/** The public shop page (what anyone on the web may see). */
export const PublicShopSchema = z.object({
  id: z.string().uuid(), shop_name: z.string(), description: z.string().nullable(), address: z.string().nullable(), comes_to_you: z.boolean(), online: z.boolean(),
  schedule: z.array(z.object({ weekday: z.number().int(), start: z.string(), end: z.string() })),
  profile_photo_path: z.string().nullable(),
  rating: z.object({ average: z.number().nullable(), count: z.number().int() }).nullable(),
  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), section_id: z.string().uuid().nullable(), sold_out: z.boolean() })),
});
export type PublicShop = z.infer<typeof PublicShopSchema>;
'''
p.create("packages/types/src/shopfront.ts", TYPES)
p.create("packages/types/src/shopfront.test.ts", r'''import { describe, expect, it } from 'vitest';
import { PublicShopSchema, couponProblem, emptyCouponDraft, isSoldOut, sortBySection, toOfferFront, placeOrderRpcArgs, PlaceOrderInputSchema } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const ID2 = '123e4567-e89b-12d3-a456-426614174002';

describe('shop front helpers', () => {
  it('sold out means switched off or no stock left; uncounted items never run out', () => {
    expect(isSoldOut(true, null)).toBe(false);
    expect(isSoldOut(true, 2)).toBe(false);
    expect(isSoldOut(true, 0)).toBe(true);
    expect(isSoldOut(false, 5)).toBe(true);
  });
  it('reads offers from an older database', () => {
    expect(toOfferFront({ id: ID, title: 'Tap', price_minor: 100 })).toMatchObject({ sectionId: null, stock: null, available: true, soldOut: false });
  });
  it('orders offers by section, then name, with unsectioned items last', () => {
    const sections = [{ id: ID, title: 'A', sort: 1 }, { id: ID2, title: 'B', sort: 2 }];
    const offers = [{ sectionId: null, title: 'z' }, { sectionId: ID2, title: 'b' }, { sectionId: ID, title: 'y' }, { sectionId: ID, title: 'x' }];
    expect(sortBySection(offers, sections).map((o) => o.title)).toEqual(['x', 'y', 'b', 'z']);
  });
  it('checks the coupon form', () => {
    expect(couponProblem(emptyCouponDraft)).toBe('shop.err.couponCode');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '95' })).toBe('shop.err.couponValue');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '10', maxUses: '0' })).toBe('shop.err.couponUses');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '10', minTotalBaht: '-5' })).toBe('shop.err.couponMin');
    expect(couponProblem({ code: 'SAVE10', kind: 'amount', value: '50', minTotalBaht: '300', maxUses: '20' })).toBeNull();
  });
  it('sends fulfilment and coupon with the order', () => {
    const parsed = PlaceOrderInputSchema.parse({ vendorId: ID, items: [{ offerId: ID2, quantity: 1 }], startMs: null, paymentMethod: 'cash', fulfilment: 'pickup', coupon: ' save10 ' });
    expect(placeOrderRpcArgs(parsed)).toMatchObject({ p_fulfilment: 'pickup', p_coupon: 'save10' });
    const plain = PlaceOrderInputSchema.parse({ vendorId: ID, items: [{ offerId: ID2, quantity: 1 }], startMs: null, paymentMethod: 'cash' });
    expect(placeOrderRpcArgs(plain)).toMatchObject({ p_fulfilment: 'at_my_place', p_coupon: null });
  });
  it('validates the public shop shape', () => {
    const shop = { id: ID, shop_name: 'Shop', description: null, address: null, comes_to_you: true, online: true, schedule: [], profile_photo_path: null, rating: null, sections: [], offers: [] };
    expect(PublicShopSchema.safeParse(shop).success).toBe(true);
    expect(PublicShopSchema.safeParse({ ...shop, offers: [{ id: 'x' }] }).success).toBe(false);
  });
});
''')
p.replace_once("packages/types/src/index.ts", "export * from './trust';\n", "export * from './trust';\nexport * from './shopfront';\n")

# place order input
B = "packages/types/src/booking.ts"
p.replace_once(B, "import { z } from 'zod';", "import { z } from 'zod';") if False else None
p.replace_once(B, "  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }).nullable().default(null),\n});\nexport type PlaceOrderInput = z.infer<typeof PlaceOrderInputSchema>;",
 "  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }).nullable().default(null),\n  fulfilment: z.enum(['at_my_place', 'pickup', 'delivery']).default('at_my_place'),\n  coupon: z.string().trim().max(16).nullable().default(null),\n});\nexport type PlaceOrderInput = z.input<typeof PlaceOrderInputSchema>;")
p.replace_once(B, "export const placeOrderRpcArgs = (input: PlaceOrderInput) => ({", "export const placeOrderRpcArgs = (input: z.infer<typeof PlaceOrderInputSchema>) => ({")
p.replace_once(B, "  p_lng: input.location?.lng ?? null,\n});", "  p_lng: input.location?.lng ?? null,\n  p_fulfilment: input.fulfilment,\n  p_coupon: input.coupon === null || input.coupon === '' ? null : input.coupon,\n});")

API = r'''import type { SupabaseClient } from '@supabase/supabase-js';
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
'''
p.create("packages/supabase/src/shopfront.ts", API)
p.create("packages/supabase/src/shopfront.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createShopFrontApi } from './shopfront';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } | null }) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }),
  };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc: (n: string, a: unknown) => { spy('rpc', n, a); return Promise.resolve(done); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('shop front api', () => {
  it('saves the front and reads it back with blanks for empty fields', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).updateFront('Fast', '12 Road', false);
    expect(spy).toHaveBeenCalledWith('rpc', 'update_shop_front', { p_description: 'Fast', p_address: '12 Road', p_comes_to_you: false });
    expect(await createShopFrontApi(fake({ data: { description: null, address: null, comes_to_you: true } }).client).getFront(ID)).toEqual({ ok: true, data: { description: '', address: '', comesToYou: true } });
  });
  it('turns baht into satang and keeps the percent as it is', async () => {
    const { client, spy } = fake({});
    const api = createShopFrontApi(client);
    await api.saveCoupon(null, { code: ' save10 ', kind: 'percent', value: '10', minTotalBaht: '300', maxUses: '5' });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'save10', p_percent: 10, p_amount: null, p_min: 30000, p_max_uses: 5, p_expires: null, p_active: true });
    await api.saveCoupon(null, { code: 'FLAT', kind: 'amount', value: '50', minTotalBaht: '', maxUses: '' }, false);
    expect(spy).toHaveBeenLastCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'FLAT', p_percent: null, p_amount: 5000, p_min: 0, p_max_uses: null, p_expires: null, p_active: false });
  });
  it('does not call the server for a bad coupon or an empty section name', async () => {
    const { client, spy } = fake({});
    const api = createShopFrontApi(client);
    expect((await api.saveCoupon(null, { code: 'x', kind: 'percent', value: '10', minTotalBaht: '', maxUses: '' })).ok).toBe(false);
    expect((await api.saveSection(null, '   ', 0)).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('lists offers with stock and the sold out flag', async () => {
    const r = await createShopFrontApi(fake({ data: [{ id: ID, title: 'Tap', price_minor: 100, duration_minutes: 30, section_id: null, stock: 0, available: true }] }).client).listOffers(ID);
    expect(r.ok && r.data[0]).toMatchObject({ stock: 0, soldOut: true, durationMinutes: 30 });
  });
  it('favourites and the public page', async () => {
    const { client, spy } = fake({ data: null });
    const api = createShopFrontApi(client);
    await api.setFavourite(ID, true, true);
    expect(spy).toHaveBeenCalledWith('rpc', 'set_favourite', { p_vendor: ID, p_on: true, p_notify: true });
    expect(await api.publicShop(ID)).toEqual({ ok: true, data: null });
    expect((await createShopFrontApi(fake({ data: { id: 'bad' } }).client).publicShop(ID)).ok).toBe(false);
  });
});
''')
p.replace_once("packages/supabase/src/index.ts", "export * from './trust';\n", "export * from './trust';\nexport * from './shopfront';\n")
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createTrustApi, type TrustApi } from './trust';", "import { createTrustApi, type TrustApi } from './trust';\nimport { createShopFrontApi, type ShopFrontApi } from './shopfront';")
p.replace_once(H, "trust: TrustApi };", "trust: TrustApi; shopFront: ShopFrontApi };")
p.replace_once(H, "trust: createTrustApi(client) } : null)", "trust: createTrustApi(client), shopFront: createShopFrontApi(client) } : null)")

# error wording
p.replace_once("packages/types/src/orderView.ts", "    [/^not allowed$/i, 'err.noAccess'],", """    [/not enough stock/i, 'err.noStock'],
    [/not available today/i, 'err.notToday'],
    [/coupon cannot be used/i, 'err.badCoupon'],
    [/pickup is not available/i, 'err.noPickup'],
    [/already have a coupon/i, 'err.couponExists'],
    [/too many (sections|coupons)/i, 'err.tooMany'],
    [/section not found|offer not found|coupon not found/i, 'err.targetGone'],
    [/^not allowed$/i, 'err.noAccess'],""")

rows = [
 ('err.noStock','Not enough in stock','มีสินค้าไม่พอ'),('err.notToday','This item is not available today','สินค้านี้ไม่มีให้บริการวันนี้'),
 ('err.badCoupon','This coupon cannot be used','ไม่สามารถใช้คูปองนี้ได้'),('err.noPickup','Pickup is not available at this shop','ร้านนี้ไม่มีบริการรับเอง'),
 ('err.couponExists','You already have a coupon with that code','คุณมีคูปองรหัสนี้แล้ว'),('err.tooMany','You have reached the limit','ถึงจำนวนสูงสุดแล้ว'),
 ('shop.err.sectionName','Give the section a name','ตั้งชื่อหมวดหมู่'),
 ('shop.err.couponCode','The coupon code needs 3 to 16 letters or numbers','รหัสคูปองต้องมี 3 ถึง 16 ตัวอักษรหรือตัวเลข'),
 ('shop.err.couponValue','Enter a whole number (a percentage up to 90)','ใส่จำนวนเต็ม (เปอร์เซ็นต์ไม่เกิน 90)'),
 ('shop.err.couponMin','The minimum order must be a whole number of baht','ยอดสั่งขั้นต่ำต้องเป็นจำนวนเต็มบาท'),
 ('shop.err.couponUses','The number of uses must be a whole number above 0','จำนวนครั้งที่ใช้ได้ต้องเป็นจำนวนเต็มมากกว่า 0'),
 ('shop.fulfil.at_my_place','Provider comes to me','ผู้ให้บริการมาหาฉัน'),('shop.fulfil.pickup','I pick it up','ฉันไปรับเอง'),('shop.fulfil.delivery','Deliver to me','ให้จัดส่ง'),
 ('shop.fulfil.title','How do you want it?','รับบริการแบบไหน'),
 ('shop.coupon','Coupon code (optional)','รหัสคูปอง (ถ้ามี)'),
 ('shop.soldOut','Sold out','หมดแล้ว'),('shop.left','{{n}} left','เหลือ {{n}}'),
 ('shop.favourite','Follow this shop','ติดตามร้านนี้'),('shop.favourite.notify','Tell me when it opens','แจ้งเมื่อร้านเปิด'),
 ('shop.about','About the shop','เกี่ยวกับร้าน'),('shop.description','Description','รายละเอียดร้าน'),('shop.address','Shop address (for pickup)','ที่อยู่ร้าน (สำหรับรับเอง)'),
 ('shop.comesToYou','I travel to customers','ฉันเดินทางไปหาลูกค้า'),('shop.saveFront','Save shop details','บันทึกข้อมูลร้าน'),('shop.saved','Saved.','บันทึกแล้ว'),
 ('shop.front.title','Shop front','หน้าร้าน'),
 ('shop.sections','Sections','หมวดหมู่'),('shop.sections.new','New section name','ชื่อหมวดหมู่ใหม่'),('shop.sections.add','Add section','เพิ่มหมวดหมู่'),
 ('shop.sections.none','No section','ไม่มีหมวดหมู่'),('shop.sections.delete','Delete section','ลบหมวดหมู่'),
 ('shop.stock','Stock','จำนวนสินค้า'),('shop.stock.hint','Leave empty if you do not count it','เว้นว่างถ้าไม่นับจำนวน'),
 ('shop.available','Available today','มีให้บริการวันนี้'),('shop.saveItem','Save item','บันทึกรายการ'),
 ('shop.items','Items','รายการ'),
 ('shop.coupons','Coupons','คูปอง'),('shop.coupons.none','No coupons yet.','ยังไม่มีคูปอง'),
 ('shop.coupons.code','Code','รหัส'),('shop.coupons.percent','Percent off','ลดเป็นเปอร์เซ็นต์'),('shop.coupons.amount','Baht off','ลดเป็นบาท'),
 ('shop.coupons.value','Discount','ส่วนลด'),('shop.coupons.min','Minimum order (baht, optional)','ยอดสั่งขั้นต่ำ (บาท ถ้ามี)'),('shop.coupons.max','Number of uses (optional)','จำนวนครั้งที่ใช้ได้ (ถ้ามี)'),
 ('shop.coupons.add','Add coupon','เพิ่มคูปอง'),('shop.coupons.on','On','เปิดใช้'),
 ('shop.coupons.line','{{code}}: {{what}}, used {{used}}','{{code}}: {{what}} ใช้ไปแล้ว {{used}}'),
 ('shop.coupons.pct','{{n}}% off','ลด {{n}}%'),('shop.coupons.baht','{{n}} baht off','ลด {{n}} บาท'),
 ('shop.discount','Coupon {{code}}: -{{amount}}','คูปอง {{code}}: -{{amount}}'),
]
for k, en, th in rows: p.add(k, en, th)
p.finish()
print("\n".join(p.notes))
