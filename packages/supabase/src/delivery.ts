import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { deliveryPayload, DeliveryQuoteSchema, DeliveryRowSchema, toDeliveryQuote, toDeliverySettings, type DeliveryQuote, type DeliverySettings, type GeoPoint } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** settings null = never set (delivery is free). mayChange false = the franchise sets it. */
export type MyDelivery = { currency: string; mayChange: boolean; hasLocation: boolean; settings: DeliverySettings | null };
const MyDeliveryRow = z.object({ currency: z.string().length(3), may_change: z.boolean(), has_location: z.boolean(), delivery: DeliveryRowSchema.nullable() });

/** Delivery fee and Minimum order (migration 0112). The database decides who may change them and works out every fee. */
export const createDeliveryApi = (client: SupabaseClient) => ({
  /** The signed-in vendor's own settings, or null when this account has no shop yet. */
  async mine(): Promise<ApiResult<MyDelivery | null>> {
    const { data, error } = await client.rpc('my_shop_delivery');
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = MyDeliveryRow.safeParse(data);
    return row.success ? ok({ currency: row.data.currency, mayChange: row.data.may_change, hasLocation: row.data.has_location, settings: row.data.delivery === null ? null : toDeliverySettings(row.data.delivery) }) : unexpected();
  },
  async save(settings: DeliverySettings): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_shop_delivery', { p_delivery: deliveryPayload(settings) });
    return error ? failed(error) : ok(null);
  },
  /** The fee for one order. `totalMinor` is the items before any coupon. */
  async quote(vendorId: string, totalMinor: number, location: GeoPoint | null): Promise<ApiResult<DeliveryQuote>> {
    const { data, error } = await client.rpc('delivery_quote', { p_vendor: vendorId, p_total: totalMinor, p_lat: location?.lat ?? null, p_lng: location?.lng ?? null });
    if (error) return failed(error);
    const row = DeliveryQuoteSchema.safeParse(data);
    return row.success ? ok(toDeliveryQuote(row.data)) : unexpected();
  },
});
export type DeliveryApi = ReturnType<typeof createDeliveryApi>;
