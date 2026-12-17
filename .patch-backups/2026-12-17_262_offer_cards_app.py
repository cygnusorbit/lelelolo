"""Patch 262 (Offer cards, phase 2): types, supabase calls, the Home row "Offer cards" and the percent in the Offer tag on Vendor cards.
Follows: CustomerWidgets.tsx (Nearby, Promos widgets), PictureCard / cardBoxStyle / SectionHeader in packages/ui, and the shops_with_offers hook pattern."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("262_offer_cards_app")

# ---- types ----
S = "packages/types/src/shopfront.ts"
p.replace_once(S, "export const fulfilments =", r"""// ----- Offer cards (migration 0074): services on sale near the Customer -----
export const OfferCardRowSchema = z.object({
  offer_id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string().nullable().optional(), title: z.string(),
  price_minor: z.number().int(), discount_price_minor: z.number().int(), discount_ends_on: z.string().nullable().optional(),
  photo_path: z.string().nullable().optional(), discount_percent: z.number().int().nullable().optional(), distance_m: z.number().nullable().optional(),
});
/** priceMinor is the Normal price, payMinor the live Discount price. */
export type OfferCard = { offerId: string; vendorId: string; shopName: string; title: string; priceMinor: number; payMinor: number; discountPercent: number | null; photoPath: string | null; distanceM: number | null };
export const toOfferCard = (r: z.infer<typeof OfferCardRowSchema>): OfferCard => ({
  offerId: r.offer_id, vendorId: r.vendor_id, shopName: r.shop_name ?? '', title: r.title, priceMinor: r.price_minor, payMinor: r.discount_price_minor,
  discountPercent: r.discount_percent ?? null, photoPath: r.photo_path ?? null, distanceM: r.distance_m ?? null,
});
export const OfferPercentRowSchema = z.object({ vendor_id: z.string().uuid(), percent: z.number().int().nullable() });

export const fulfilments =""")

# ---- supabase calls ----
F = "packages/supabase/src/shopfront.ts"
p.replace_once(F, "FavouriteRowSchema, toFavouriteView, type FavouriteAlerts, type FavouriteView,", "FavouriteRowSchema, toFavouriteView, type FavouriteAlerts, type FavouriteView,\n  OfferCardRowSchema, OfferPercentRowSchema, toOfferCard, type OfferCard,")
p.replace_once(F, "    setFavourite: (vendorId: string, on: boolean, notify = false)", r"""    /** Offer cards: services with a live Discount price in the person's Country. The place only sorts by distance and is not stored. */
    async offerCards(center: { lat: number; lng: number } | null, limit?: number): Promise<ApiResult<OfferCard[]>> {
      const { data, error } = await client.rpc('offer_cards', { p_lat: center?.lat ?? null, p_lng: center?.lng ?? null, p_limit: limit ?? null });
      if (error) return failed(error);
      const parsed = z.array(OfferCardRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toOfferCard)) : unexpected();
    },
    /** The biggest live discount percent per Vendor, for the Offer tag on Vendor cards. */
    async offerPercents(): Promise<ApiResult<Record<string, number>>> {
      const { data, error } = await client.rpc('vendor_offer_percents');
      if (error) return failed(error);
      const parsed = z.array(OfferPercentRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(Object.fromEntries(parsed.data.filter((r) => r.percent !== null).map((r) => [r.vendor_id, r.percent as number])));
    },
    setFavourite: (vendorId: string, on: boolean, notify = false)""")

# ---- texts ----
E = "packages/i18n/src/messages/en.ts"
T = "packages/i18n/src/messages/th.ts"
p.replace_once(E, "  'v.offerTag': 'Offer',", "  'v.offerTag': 'Offer',\n  'v.offerTagPercent': 'Offer · {{n}}% off',\n  'home.offerCards': 'Offer cards',")
p.replace_once(T, "  'v.offerTag': 'ข้อเสนอ',", "  'v.offerTag': 'ข้อเสนอ',\n  'v.offerTagPercent': 'ข้อเสนอ · ลด {{n}}%',\n  'home.offerCards': 'การ์ดข้อเสนอ',")

# ---- Offer tag: coupon shops plus the discount percent ----
H = "apps/customer/src/state/useShopsWithOffers.ts"
p.rewrite(H, r"""import { useEffect, useState } from 'react';
import { useApis } from './session';

/** The shops with a usable coupon or a live discount right now, for the Offer tag: shop id to the biggest discount percent (null when it has only a coupon). Empty until loaded or when signed out of a Country. */
export const useShopsWithOffers = (): ReadonlyMap<string, number | null> => {
  const apis = useApis();
  const [shops, setShops] = useState<ReadonlyMap<string, number | null>>(new Map());
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void Promise.all([apis.shopFront.shopsWithOffers(), apis.shopFront.offerPercents()]).then(([coupons, percents]) => {
      if (!alive) return;
      const next = new Map<string, number | null>();
      if (coupons.ok) for (const id of coupons.data) next.set(id, null);
      if (percents.ok) for (const [id, pct] of Object.entries(percents.data)) next.set(id, pct);
      setShops(next);
    });
    return () => { alive = false; };
  }, [apis]);
  return shops;
};
""", "14052277468605d72e90bfe07387320f908fc2e5")
V = "apps/customer/src/components/VendorGrid.tsx"
p.replace_once(V, "offerShops?: ReadonlySet<string>;", "offerShops?: ReadonlyMap<string, number | null>;")
p.replace_once(V, "tag={offerShops?.has(item.id) ? translate('v.offerTag') : undefined}", "tag={offerShops?.has(item.id) ? (offerShops.get(item.id) ? translate('v.offerTagPercent', { n: offerShops.get(item.id) }) : translate('v.offerTag')) : undefined}")
L = "apps/customer/app/look-around.tsx"
p.replace_once(L, "tag={offerShops.has(selected.id) ? t('v.offerTag') : undefined}", "tag={offerShops.has(selected.id) ? (offerShops.get(selected.id) ? t('v.offerTagPercent', { n: offerShops.get(selected.id) }) : t('v.offerTag')) : undefined}")

# ---- Home row ----
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "import { Image, Pressable, Text, View } from 'react-native';", "import { Image, Pressable, ScrollView, Text, View } from 'react-native';")
p.replace_once(W, "import { formatDistance, sortOrdersForInbox, type CustomerWidget, type Progress, type PromoView } from '@lelelolo/types';", "import { formatDistance, formatMoney, sortOrdersForInbox, type CustomerWidget, type GeoPoint, type OfferCard, type Progress, type PromoView } from '@lelelolo/types';")
p.replace_once(W, "OrderListItem, ProgressCard, PromoCarousel,", "OrderListItem, PriceTag, ProgressCard, PromoCarousel,")
p.replace_once(W, "progress: Progress | null };\n", "progress: Progress | null; center: GeoPoint; openVendor: (id: string, name: string) => void };\n")
p.replace_once(W, "    openShop: (v) => {\n      if (!signedIn) { router.push('/sign-in'); return; }\n      router.push({ pathname: '/order/[vendorId]', params: { vendorId: v.id, name: v.name } });\n    },",
"    openShop: (v) => openVendor(v.id, v.name),\n    openVendor,\n    center,")
p.replace_once(W, "  const names = useMemo(() => new Map(catalog.categories", "  const openVendor = (id: string, name: string) => {\n    if (!signedIn) { router.push('/sign-in'); return; }\n    router.push({ pathname: '/order/[vendorId]', params: { vendorId: id, name } });\n  };\n  const names = useMemo(() => new Map(catalog.categories")
p.replace_once(W, "const Services = ({ data }: { data: HomeData }) => {", r"""/** Offer cards: services with a live Discount price near the Customer, a sideways row. The Master's switch and limit are on the Country settings page; nothing is drawn when there are none. */
const OfferCards = ({ data }: { data: HomeData }) => {
  const t = useT();
  const apis = useApis();
  const [cards, setCards] = useState<OfferCard[]>([]);
  const { lat, lng } = data.center;
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.offerCards({ lat, lng }).then((r) => { if (alive && r.ok) setCards(r.data); });
    return () => { alive = false; };
  }, [apis, lat, lng]));
  if (cards.length === 0) return null;
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.offerCards')} />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }}>
        {cards.map((c) => (
          <Pressable key={c.offerId} accessibilityRole="button" accessibilityLabel={`${c.title}, ${c.shopName}`} onPress={() => data.openVendor(c.vendorId, c.shopName)} style={({ pressed }) => ({ ...cardBoxStyle(), width: sizes.railCard, padding: spacing.sm, gap: spacing.xs, opacity: pressed ? 0.85 : 1 })}>
            {apis && c.photoPath ? (
              <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(c.photoPath) }} style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
            ) : (
              <View style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
            )}
            <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={c.title} />
            <PriceTag pay={formatMoney(c.payMinor)} normal={formatMoney(c.priceMinor)} percent={c.discountPercent} />
            <Text numberOfLines={1} style={{ ...nativeText.caption }}>{c.shopName}{c.distanceM !== null ? ` · ${formatDistance(c.distanceM)}` : ''}</Text>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );
};

const Services = ({ data }: { data: HomeData }) => {""")
p.replace_once(W, "    case 'offer_cards': return null; // the row itself comes in the next phase", "    case 'offer_cards': return <OfferCards data={data} />;")
p.apply()
