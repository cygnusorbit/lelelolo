import AsyncStorage from '@react-native-async-storage/async-storage';
import { isShopId } from '@lelelolo/types';
import type { useApis } from './session';

const KEY = 'customer.pendingNameCard.v1';
type Apis = NonNullable<ReturnType<typeof useApis>>;

/** Remembers a shop opened from a Name card link until the person has signed in. */
export const savePendingNameCard = async (vendorId: string): Promise<boolean> => {
  if (!isShopId(vendorId)) return false;
  await AsyncStorage.setItem(KEY, vendorId);
  return true;
};
export const loadPendingNameCard = async (): Promise<string | null> => {
  const raw = await AsyncStorage.getItem(KEY);
  return isShopId(raw ?? undefined) ? raw : null;
};
export const clearPendingNameCard = async (): Promise<void> => AsyncStorage.removeItem(KEY);

export type FollowResult = { ok: true } | { ok: false; outsideArea: boolean; message: string };
/** Adds the shop to the person's Favourites. The database refuses a shop from another franchise area; that case is reported separately so the screen can say it plainly. */
export const followShop = async (apis: Apis, vendorId: string): Promise<FollowResult> => {
  const r = await apis.shopFront.setFavourite(vendorId, true);
  return r.ok ? { ok: true } : { ok: false, outsideArea: /not in your area/i.test(r.message), message: r.message };
};
