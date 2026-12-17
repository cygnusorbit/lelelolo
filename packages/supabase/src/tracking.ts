import type { SupabaseClient } from '@supabase/supabase-js';
import { translate } from '@lelelolo/i18n';
import { RoadRouteSchema, type GeoPoint, type RoadRoute } from '@lelelolo/types';
import { z } from 'zod';
import { failed, ok, unexpected, type ApiResult } from './result';

export type LiveLocation = { lat: number; lng: number; updatedAtMs: number };
const Row = z.object({ lat: z.number(), lng: z.number(), updated_at: z.string() });
const toLive = (r: z.infer<typeof Row>): LiveLocation => ({ lat: r.lat, lng: r.lng, updatedAtMs: Date.parse(r.updated_at) });

/**
 * The vendor's live location for one order. The database only accepts and shows it while the order is "on the way"
 * and deletes it the moment the order moves on, so nothing here needs to enforce that again.
 */
export const createTrackingApi = (client: SupabaseClient) => ({
  async pushLocation(orderId: string, lat: number, lng: number): Promise<ApiResult<null>> {
    if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return { ok: false, message: translate('err.invalidLocation') };
    const { error } = await client.from('vendor_live_location').upsert({ order_id: orderId, lat, lng, updated_at: new Date().toISOString() }, { onConflict: 'order_id' });
    return error ? failed(error) : ok(null);
  },

  /** The latest position, or null when none is shared (not on the way yet, or already arrived). */
  async getLocation(orderId: string): Promise<ApiResult<LiveLocation | null>> {
    const { data, error } = await client.from('vendor_live_location').select('lat, lng, updated_at').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = Row.safeParse(data);
    return row.success ? ok(toLive(row.data)) : unexpected();
  },

  /** The road route from the Vendor to the Customer's own position (sent only to ask, never stored). Null when it is not available: switched off, no key, limit reached or no answer. The order page then keeps the straight line. */
  async roadRoute(orderId: string, mine: GeoPoint): Promise<ApiResult<RoadRoute | null>> {
    const { data, error } = await client.functions.invoke('route-eta', { body: { orderId, lat: mine.lat, lng: mine.lng } });
    if (error) return ok(null);
    const parsed = RoadRouteSchema.safeParse(data);
    return ok(parsed.success ? parsed.data : null);
  },

  subscribe(orderId: string, onLocation: (l: LiveLocation | null) => void): () => void {
    const channel = client
      .channel(`track-${orderId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'vendor_live_location', filter: `order_id=eq.${orderId}` }, (payload) => {
        if (payload.eventType === 'DELETE') { onLocation(null); return; }
        const row = Row.safeParse(payload.new);
        if (row.success) onLocation(toLive(row.data));
      })
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type TrackingApi = ReturnType<typeof createTrackingApi>;
