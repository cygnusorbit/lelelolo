import { useEffect, useState } from 'react';
import { z } from 'zod';
import { BoostSchema } from '@lelelolo/types';
import { CategoryRowSchema, OfferPriceRowSchema, RankRowSchema, RatingRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
import { useAuth } from '../state/session';
import { categories as seedCategories, seedVendors, type CategoryInfo } from './seed';

export type Catalog = { vendors: readonly VendorListing[]; categories: readonly CategoryInfo[]; source: 'live' | 'sample' };

/** Real vendors and categories from Supabase when it is configured; the built-in sample list otherwise (or if loading fails). */
export const useCatalog = (): Catalog => {
  const { client } = useAuth();
  const [live, setLive] = useState<{ vendors: VendorListing[]; categories: CategoryInfo[] } | null>(null);

  useEffect(() => {
    if (!client) return;
    let alive = true;
    (async () => {
      const [v, o, c, r, b, k] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, verified, founding_at, schedule, profile_photo_path'),
        client.from('offers').select('vendor_id, price_minor, type').eq('active', true),
        client.from('categories').select('id, name, icon, icon_path').order('sort_order'),
        client.from('vendor_rating_stats').select('vendor_id, review_count, rating_average'),
        client.rpc('search_boost'),
        client.rpc('search_ranks'),
      ]);
      if (v.error || o.error || c.error) return; // keep the sample list rather than showing an empty map by mistake
      const vendors = z.array(VendorRowSchema).safeParse(v.data);
      const offers = z.array(OfferPriceRowSchema).safeParse(o.data);
      const cats = z.array(CategoryRowSchema).safeParse(c.data);
      // Ratings are a bonus: if they cannot load, the shops still show (without stars) instead of an empty map.
      const ratingRows = z.array(RatingRowSchema).safeParse(r.data);
      if (!alive || !vendors.success || !offers.success || !cats.success) return;
      // The boost is a bonus too: without it the list is simply not boosted.
      const rankRows = z.array(RankRowSchema).safeParse(k.data);
      const boostRow = BoostSchema.safeParse(b.data);
      const boost = !b.error && boostRow.success ? { percent: boostRow.data.percent, ids: boostRow.data.vendor_ids } : { percent: 0, ids: [] };
      setLive({ vendors: listingsFromRows(vendors.data, offers.data, !r.error && ratingRows.success ? ratingRows.data : [], boost, !k.error && rankRows.success ? rankRows.data : []), categories: cats.data.map((c) => ({ id: c.id, name: c.name, icon: c.icon ?? null, iconPath: c.icon_path ?? null })) });
    })().catch(() => { /* offline: the sample list stays */ });
    return () => { alive = false; };
  }, [client]);

  return live ? { ...live, source: 'live' } : { vendors: seedVendors, categories: seedCategories, source: 'sample' };
};
