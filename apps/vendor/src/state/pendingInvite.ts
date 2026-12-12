import AsyncStorage from '@react-native-async-storage/async-storage';
import { INVITE_TOKEN, parsePendingInvite, type PendingInvite } from '@lelelolo/types';

const KEY = 'vendor.pendingInvite.v1';
export { MAX_INVITE_TRIES } from '@lelelolo/types';
/** Remembers an invitation opened from a link until the provider has signed in and set up their shop. */
export const savePendingInvite = async (token: string): Promise<boolean> => {
  if (!INVITE_TOKEN.test(token)) return false;
  await AsyncStorage.setItem(KEY, JSON.stringify({ token, tries: 0 } satisfies PendingInvite));
  return true;
};
export const loadPendingInvite = async (): Promise<PendingInvite | null> => parsePendingInvite(await AsyncStorage.getItem(KEY));
export const countInviteTry = async (p: PendingInvite): Promise<void> => AsyncStorage.setItem(KEY, JSON.stringify({ token: p.token, tries: p.tries + 1 } satisfies PendingInvite));
export const clearPendingInvite = async (): Promise<void> => AsyncStorage.removeItem(KEY);
