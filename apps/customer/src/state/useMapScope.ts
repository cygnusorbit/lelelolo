import { useEffect, useMemo, useState } from 'react';
import { useApis, useAuth, useOrders } from './session';

/** Which vendors Look Around shows: every vendor, the ones the person follows (Favourites) or the ones they ordered from before. */
export type MapScope = 'all' | 'favourites' | 'ordered';

const NONE: readonly string[] = [];

/** The vendor ids for a scope, or undefined for every vendor. Favourites and orders are read when the scope is picked; until they arrive the list is empty. */
export const useMapScope = (scope: MapScope): readonly string[] | undefined => {
  const apis = useApis();
  const { status } = useAuth();
  const { orders, reload } = useOrders();
  const [favourites, setFavourites] = useState<readonly string[] | null>(null);
  useEffect(() => {
    if (scope !== 'favourites' || !apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.shopFront.listFavourites().then((r) => { if (alive && r.ok) setFavourites(r.data.map((f) => f.vendorId)); });
    return () => { alive = false; };
  }, [scope, apis, status]);
  useEffect(() => { if (scope === 'ordered' && status === 'signed_in') void reload(); }, [scope, status, reload]);
  return useMemo(() => {
    if (scope === 'all') return undefined;
    if (scope === 'favourites') return favourites ?? NONE;
    return orders ? Array.from(new Set(orders.map((o) => o.vendorId))) : NONE;
  }, [scope, favourites, orders]);
};
