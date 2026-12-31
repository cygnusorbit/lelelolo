import { useEffect, useSyncExternalStore } from 'react';
import { useApis, useAuth } from './AuthProvider';

/**
 * Whether the signed-in person is a driver on a Team. Drivers work in the Driver app (apps/driver); the vendor app only needs to know, so it saves no
 * shop for them and sends them there. One shared value for the shop sync, the tabs and Home: undefined = not known yet.
 * A failed lookup counts as "not a driver" so a vendor is never locked out of their own shop.
 */
let current: boolean | undefined;
const listeners = new Set<() => void>();
const publish = (next: boolean | undefined): void => { current = next; listeners.forEach((l) => l()); };
const subscribe = (l: () => void): (() => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const useIsDriver = (): boolean | undefined => useSyncExternalStore(subscribe, () => current, () => current);

/** Keeps the shared value up to date while someone is signed in. Mount once (the shop sync does). */
export const useIsDriverLoader = (): void => {
  const { status } = useAuth();
  const apis = useApis();
  const signedIn = status === 'signed_in';
  useEffect(() => {
    if (!signedIn || !apis) { publish(undefined); return; }
    void apis.team.myDriverInfo().then((r) => publish(r.ok && r.data !== null));
  }, [signedIn, apis]);
};
