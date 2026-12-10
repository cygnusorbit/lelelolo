import { useEffect, useState } from 'react';
import { z } from 'zod';
import { CategoryRowSchema, OfferPriceRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
import { useAuth } from '../state/session';
import { categories as seedCategories, seedVendors, type CategoryInfo } from './seed';

export type Catalog = { vendors: readonly VendorListing[]; categories: readonly CategoryInfo[]; source: 'live' | 'sample' };

/** Real providers and categories from Supabase when it is configured; the built-in sample list otherwise (or if loading fails). */
export const useCatalog = (): Catalog => {
  const { client } = useAuth();
  const [live, setLive] = useState<{ vendors: VendorListing[]; categories: CategoryInfo[] } | null>(null);

  useEffect(() => {
    if (!client) return;
    let alive = true;
    (async () => {
      const [v, o, c] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, schedule'),
        client.from('offers').select('vendor_id, price_minor').eq('active', true),
        client.from('categories').select('id, name').order('name'),
      ]);
      if (v.error || o.error || c.error) return; // keep the sample list rather than showing an empty map by mistake
      const vendors = z.array(VendorRowSchema).safeParse(v.data);
      const offers = z.array(OfferPriceRowSchema).safeParse(o.data);
      const cats = z.array(CategoryRowSchema).safeParse(c.data);
      if (!alive || !vendors.success || !offers.success || !cats.success) return;
      setLive({ vendors: listingsFromRows(vendors.data, offers.data), categories: cats.data });
    })().catch(() => { /* offline: the sample list stays */ });
    return () => { alive = false; };
  }, [client]);

  return live ? { ...live, source: 'live' } : { vendors: seedVendors, categories: seedCategories, source: 'sample' };
};
