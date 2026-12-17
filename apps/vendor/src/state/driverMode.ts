import { useEffect, useSyncExternalStore } from 'react';
import type { TeamApi } from '@lelelolo/supabase';
import type { DriverInfoView } from '@lelelolo/types';
import { useApis, useAuth } from './AuthProvider';

/**
 * Whether the signed-in person works as a driver for a vendor's Team (Driver mode). One shared value, because the shop sync, the Home screen
 * and the join offer all need it: undefined = not known yet, null = not a driver, otherwise the vendor they drive for.
 * A failed lookup counts as "not a driver" so a vendor is never locked out of their own shop.
 */
let current: DriverInfoView | null | undefined;
const listeners = new Set<() => void>();
const publish = (next: DriverInfoView | null | undefined): void => { current = next; listeners.forEach((l) => l()); };
const subscribe = (l: () => void): (() => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const useDriverMode = (): DriverInfoView | null | undefined => useSyncExternalStore(subscribe, () => current, () => current);

/** Ask the database again (after joining or leaving a Team). */
export const refreshDriverMode = async (team: Pick<TeamApi, 'myDriverInfo'>): Promise<void> => {
  const r = await team.myDriverInfo();
  publish(r.ok ? r.data : null);
};

/** Keeps the shared value up to date while someone is signed in. Mount once (the shop sync does). */
export const useDriverModeLoader = (): void => {
  const { status } = useAuth();
  const apis = useApis();
  const signedIn = status === 'signed_in';
  useEffect(() => {
    if (!signedIn || !apis) { publish(undefined); return; }
    void refreshDriverMode(apis.team);
  }, [signedIn, apis]);
};
