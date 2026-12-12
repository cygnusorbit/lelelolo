import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { PlaceAlertRowSchema, toPlaceAlert, type PlaceAlert } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Alerts a customer asks for: new providers of a category near a saved place (Phase 23). Favourite-shop alerts are in the shop front API. */
export const createAlertsApi = (client: SupabaseClient) => ({
  async placeAlerts(): Promise<ApiResult<PlaceAlert[]>> {
    const { data, error } = await client.from('place_alerts').select('id, place_id, category_id, radius_m').order('created_at');
    if (error) return failed(error);
    const parsed = z.array(PlaceAlertRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toPlaceAlert)) : unexpected();
  },
  /** Turns the alert for one place and category on (with a distance in metres) or off. */
  async setPlaceAlert(placeId: string, categoryId: string, radiusM: number, on: boolean): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_place_alert', { p_place: placeId, p_category: categoryId, p_radius: radiusM, p_on: on });
    return error ? failed(error) : ok(null);
  },
});
export type AlertsApi = ReturnType<typeof createAlertsApi>;
