import { useEffect, useState } from 'react';
import { useCountry } from './country';
import { useApis } from './session';

/** The shops with a usable coupon or a live discount right now, for the Offer tag: shop id to the biggest discount percent (null when it has only a coupon). Empty until loaded or when signed out of a Country. */
export const useShopsWithOffers = (): ReadonlyMap<string, number | null> => {
  const apis = useApis();
  const { visitorCountry } = useCountry();
  const [shops, setShops] = useState<ReadonlyMap<string, number | null>>(new Map());
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void Promise.all([apis.shopFront.shopsWithOffers(), apis.shopFront.offerPercents(visitorCountry)]).then(([coupons, percents]) => {
      if (!alive) return;
      const next = new Map<string, number | null>();
      if (coupons.ok) for (const id of coupons.data) next.set(id, null);
      if (percents.ok) for (const [id, pct] of Object.entries(percents.data)) next.set(id, pct);
      setShops(next);
    });
    return () => { alive = false; };
  }, [apis, visitorCountry]);
  return shops;
};
