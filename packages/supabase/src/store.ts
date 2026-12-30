import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { ShopInviteRowSchema, ShopStaffRowSchema, StoreBoardRowSchema, toShopInvite, toShopStaffView, toStoreBoard, type ShopInviteView, type ShopStaffView, type StoreBoardView } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Kitchen / BackStore and Shop staff (migration 0113). Everything goes through database functions, which decide who may do what. */
export const createStoreApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** The orders and drivers of the shop this person works for, or null when they have none. */
    async board(): Promise<ApiResult<StoreBoardView | null>> {
      const { data, error } = await client.rpc('store_board');
      if (error) return failed(error);
      const parsed = StoreBoardRowSchema.safeParse(data);
      return parsed.success ? ok(toStoreBoard(parsed.data)) : unexpected();
    },
    answer: (orderId: string, accept: boolean): Promise<ApiResult<null>> => call('store_answer', { p_order: orderId, p_accept: accept }),
    setReady: (orderId: string, ready: boolean): Promise<ApiResult<null>> => call('store_ready', { p_order: orderId, p_ready: ready }),

    /** Vendor: the Shop staff and the invitations still open. */
    async shopStaff(): Promise<ApiResult<ShopStaffView>> {
      const { data, error } = await client.rpc('my_shop_staff');
      if (error) return failed(error);
      const parsed = ShopStaffRowSchema.safeParse(data);
      return parsed.success ? ok(toShopStaffView(parsed.data)) : unexpected();
    },
    inviteStaff: (phone: string): Promise<ApiResult<null>> => call('invite_shop_staff', { p_phone: phone.trim() }),
    cancelInvite: (inviteId: string): Promise<ApiResult<null>> => call('cancel_shop_staff_invite', { p_invite: inviteId }),
    removeStaff: (staffId: string): Promise<ApiResult<null>> => call('remove_shop_staff', { p_staff: staffId }),

    /** Shop staff: the invitations written for this phone number. */
    async invitesForMe(): Promise<ApiResult<ShopInviteView[]>> {
      const { data, error } = await client.rpc('my_shop_invites');
      if (error) return failed(error);
      const parsed = z.array(ShopInviteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toShopInvite)) : unexpected();
    },
    join: (inviteId: string): Promise<ApiResult<null>> => call('join_shop', { p_invite: inviteId }),
    leave: (): Promise<ApiResult<null>> => call('leave_shop'),
  };
};
export type StoreApi = ReturnType<typeof createStoreApi>;
