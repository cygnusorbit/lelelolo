import AsyncStorage from '@react-native-async-storage/async-storage';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';

const KEY = 'vendor.pendingTeamInvite.v1';
/** Remembers a Team invitation opened from a link or QR code until the person has signed in and can tap Join Team. */
export const savePendingTeamInvite = async (token: string): Promise<boolean> => {
  if (!TEAM_INVITE_TOKEN.test(token)) return false;
  await AsyncStorage.setItem(KEY, token);
  return true;
};
export const loadPendingTeamInvite = async (): Promise<string | null> => {
  const raw = await AsyncStorage.getItem(KEY);
  return raw !== null && TEAM_INVITE_TOKEN.test(raw) ? raw : null;
};
export const clearPendingTeamInvite = async (): Promise<void> => AsyncStorage.removeItem(KEY);
