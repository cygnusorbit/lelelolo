import { useEffect, useMemo, useState } from 'react';
import { useLanguage } from '@lelelolo/i18n';
import { createContentTextsApi } from '@lelelolo/supabase';
import { z } from 'zod';
import { activeCurrency, BoostSchema, ExchangeRateRowSchema, nameFrom, type TranslatedTexts } from '@lelelolo/types';
import { CategoryRowSchema, OfferPriceRowSchema, RankRowSchema, RatingRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
import { useCountry } from '../state/country';
import { useAuth } from '../state/session';
import { categories as seedCategories, seedVendors, type CategoryInfo } from './seed';

export type Catalog = { vendors: readonly VendorListing[]; categories: readonly CategoryInfo[]; source: 'live' | 'sample' };

/** Real vendors and categories from Supabase when it is configured; the built-in sample list otherwise (or if loading fails). */
export const useCatalog = (): Catalog => {
  const { client } = useAuth();
  const { visitorCountry } = useCountry();
  const [live, setLive] = useState<{ vendors: VendorListing[]; categories: CategoryInfo[] } | null>(null);

  useEffect(() => {
    if (!client) return;
    let alive = true;
    (async () => {
      const [v, o, c, r, b, k, x] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, verified, founding_at, schedule, profile_photo_path'),
        client.from('offers').select('vendor_id, price_minor, currency, type').eq('active', true),
        client.from('categories').select('id, name, icon, icon_path').order('sort_order'),
        client.from('vendor_rating_stats').select('vendor_id, review_count, rating_average'),
        client.rpc('search_boost'),
        client.rpc('search_ranks', { p_country: visitorCountry }),
        client.from('exchange_rates').select('currency, per_usd'),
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
      // Exchange rates only compare shops with different currencies; without them such a shop is listed last under Lowest price.
      const rateRows = z.array(ExchangeRateRowSchema).safeParse(x.data);
      const rates = new Map(!x.error && rateRows.success ? rateRows.data.map((q) => [q.currency, q.per_usd] as const) : []);
      setLive({ vendors: listingsFromRows(vendors.data, offers.data, !r.error && ratingRows.success ? ratingRows.data : [], boost, !k.error && rankRows.success ? rankRows.data : [], { currency: activeCurrency(), rates }), categories: cats.data.map((c) => ({ id: c.id, name: c.name, nameEn: c.name, icon: c.icon ?? null, iconPath: c.icon_path ?? null })) });
    })().catch(() => { /* offline: the sample list stays */ });
    return () => { alive = false; };
  }, [client, visitorCountry]);

  // Category names in the person's language (the Master writes them on the website). Until they load, or when a name has none, the English name shows.
  const { language } = useLanguage();
  const [names, setNames] = useState<{ language: string; byId: Map<string, TranslatedTexts> } | null>(null);
  useEffect(() => {
    if (!client || language === 'en') { setNames(null); return; }
    let alive = true;
    void createContentTextsApi(client).categoryNames(language).then((r) => { if (alive && r.ok) setNames({ language, byId: r.data }); });
    return () => { alive = false; };
  }, [client, language]);
  const named = useMemo(() => {
    if (!live) return null;
    const byId = names && names.language === language ? names.byId : null;
    return byId ? { ...live, categories: live.categories.map((c) => ({ ...c, name: nameFrom(c.name, byId.get(c.id)) })) } : live;
  }, [live, names, language]);

  return named ? { ...named, source: 'live' } : { vendors: seedVendors, categories: seedCategories, source: 'sample' };
};
