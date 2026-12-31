import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Image, Pressable, ScrollView, Text, View, type ImageSourcePropType } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { displayRating, type SearchResult } from '@lelelolo/discovery';
import { colors, currentLook, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { formatDistance, formatMoney, sortOrdersForInbox, type CustomerWidget, type GeoPoint, type OfferCard, type Progress, type PromoView } from '@lelelolo/types';
import { usePromoOpen } from '../state/usePromoOpen';
import { AppIcon, Banner, Button, CountryBanner, cardBoxStyle, EmptyState, OfferTag, OrderListItem, PriceTag, ProgressCard, PromoCarousel, PromoRow, ServiceTile, SectionHeader, ShortcutCard, TileGrid, TranslatedText, WalletStrip } from '@lelelolo/ui';
import { useCatalog, type Catalog } from '../data/useCatalog';
import { useApis, useAuth, useOrders } from '../state/session';
import { useLookAround } from '../state/useLookAround';
import { useNotificationPrompt } from '../state/PushRegistration';
import { useRouteByPosition } from '../state/useRouteByPosition';
import { useSearchCenter } from '../state/useSearchCenter';
import { formatPrice } from '../components/VendorCard';
import { bannerArt, bellArt, photoArt, serviceArt } from './art';
import { categoryIcon } from './categoryIcon';
import { useCountry } from '../state/country';
import { useShopsWithOffers } from '../state/useShopsWithOffers';

const NEARBY_COUNT = 8; // two columns of four
const FEED_PHOTO_RATIO = 1;
const OFFER_PHOTO_RATIO = 16 / 9;
const RECENT_ORDERS = 3;

export type HomeData = { catalog: Catalog; nearby: readonly SearchResult[]; signedIn: boolean; categoryName: (id: string) => string; categoryIconName: (id: string) => ReturnType<typeof categoryIcon>; categoryEnglish: (id: string) => string; categoryPicture: (id: string) => ImageSourcePropType | null; lookPicture: (path: string | null) => ImageSourcePropType | null; openShop: (v: SearchResult) => void; photoUrl: (path: string) => string | null; iconUrl: (path: string) => string | null; progress: Progress | null; center: GeoPoint; openVendor: (id: string, name: string) => void };

/** Loaded once for the whole home screen, so the widgets share one catalog and one location fix. */
export const useHomeData = (): HomeData => {
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const catalog = useCatalog();
  const { center, source } = useSearchCenter();
  const la = useLookAround(catalog.vendors, center);
  const signedIn = status === 'signed_in';
  useRouteByPosition(signedIn, source, center);
  const progress = useProgress(signedIn);
  const openVendor = (id: string, name: string) => {
    if (!signedIn) { router.push('/sign-in'); return; }
    router.push({ pathname: '/order/[vendorId]', params: { vendorId: id, name } });
  };
  const names = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c.name])), [catalog.categories]);
  const byId = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c])), [catalog.categories]);
  const icons = useMemo(() => new Map(catalog.categories.map((c) => [c.id, categoryIcon(c.name, c.icon)])), [catalog.categories]);
  return {
    catalog,
    nearby: la.results.slice(0, NEARBY_COUNT),
    signedIn,
    categoryName: (id) => names.get(id) ?? '',
    categoryIconName: (id) => icons.get(id) ?? categoryIcon(''),
    categoryEnglish: (id) => { const c = byId.get(id); return c?.nameEn ?? c?.name ?? ''; },
    // The admin's own service picture, else the coloured starting picture (unless the admin chose line icons).
    categoryPicture: (id) => {
      const c = byId.get(id);
      const own = c?.iconPath && apis ? apis.shop.categoryIconUrl(c.iconPath) : null;
      return own ? { uri: own } : c && currentLook().serviceIcons === 'coloured' ? serviceArt(c.nameEn ?? c.name) : null;
    },
    lookPicture: (path) => (path && apis ? { uri: apis.appearance.lookPictureUrl(path) } : null),
    openShop: (v) => openVendor(v.id, v.name),
    openVendor,
    center,
    photoUrl: (path) => (apis ? apis.shop.publicPhotoUrl(path) : null),
    iconUrl: (path) => (apis ? apis.shop.categoryIconUrl(path) : null),
    progress,
  };
};

/** Coins, value and level for the wallet strip and the coins card (one request for both). Reloaded each time Home comes back into view. */
const useProgress = (signedIn: boolean): Progress | null => {
  const apis = useApis();
  const [progress, setProgress] = useState<Progress | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || !signedIn) return undefined;
    let alive = true;
    void apis.rewards.progress().then((r) => { if (alive && r.ok) setProgress(r.data); });
    return () => { alive = false; };
  }, [apis, signedIn]));
  return signedIn ? progress : null;
};

/** Grab-style wallet strip under the search bar: coins, their value and the level. Hidden for guests (the coins card asks them to sign in). */
const Wallet = ({ data }: { data: HomeData }) => {
  const router = useRouter();
  const progress = data.progress;
  if (!progress) return null;
  return <WalletStrip coins={progress.coins} valueMinor={progress.coinsValueMinor} level={progress.level} onPress={() => router.push('/rewards')} />;
};

/**
 * The Country banner (website: Promos, Hero banner) with the other promos as a row of cards on it. The banner of the person's franchise comes first, then their
 * Country's, then the one for everyone; with none of these, the starting banner of the Country. A Country without any keeps the swipeable cards.
 */
const Promos = ({ data }: { data: HomeData }) => {
  const apis = useApis();
  const t = useT();
  const router = useRouter();
  const { current, visitorCountry } = useCountry();
  const [promos, setPromos] = useState<PromoView[]>([]);
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos(visitorCountry).then((r) => { if (alive && r.ok) setPromos(r.data); });
    return () => { alive = false; };
  }, [apis, visitorCountry]));
  const open = usePromoOpen(data.signedIn);
  const pictureUrl = (path: string) => (apis ? apis.account.promoPictureUrl(path) : null);
  const heroes = promos.filter((x) => x.placement === 'hero' && x.picturePath !== null);
  const hero = heroes.find((x) => x.audience === 'franchise') ?? heroes.find((x) => x.audience === 'country') ?? heroes[0] ?? null;
  const cards = promos.filter((x) => x !== hero);
  const row = cards.length > 0 ? <PromoRow promos={cards} onOpen={open} pictureUrl={pictureUrl} /> : null;
  const own = hero?.picturePath ? pictureUrl(hero.picturePath) : null;
  if (hero && own) return <CountryBanner picture={{ uri: own }} background={hero.background ?? colors.primarySoft} title={hero.title} body={hero.body} onPress={() => open(hero)}>{row}</CountryBanner>;
  const starting = bannerArt(current?.code ?? null);
  if (starting && current) return <CountryBanner {...starting} title={t('home.banner.title', { country: current.name })} body={t('home.banner.body')} onPress={() => router.push('/look-around')}>{row}</CountryBanner>;
  return <PromoCarousel promos={cards} onOpen={open} pictureUrl={pictureUrl} />;
};

/** Offer cards: services with a live Discount price near the Customer, a sideways row. The Master's switch and limit are on the Country settings page; nothing is drawn when there are none. */
const OfferCards = ({ data }: { data: HomeData }) => {
  const t = useT();
  const apis = useApis();
  const { visitorCountry } = useCountry();
  const [cards, setCards] = useState<OfferCard[]>([]);
  const { lat, lng } = data.center;
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.offerCards({ lat, lng }, visitorCountry).then((r) => { if (alive && r.ok) setCards(r.data); });
    return () => { alive = false; };
  }, [apis, lat, lng, visitorCountry]));
  if (cards.length === 0) return null;
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('msg.offers')} />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }}>
        {cards.map((c) => (
          <Pressable key={c.offerId} accessibilityRole="button" accessibilityLabel={`${c.title}, ${c.shopName}`} onPress={() => data.openVendor(c.vendorId, c.shopName)} style={({ pressed }) => ({ width: sizes.railCard, gap: spacing.xs, opacity: pressed ? 0.85 : 1 })}>
            <View style={{ width: '100%', aspectRatio: OFFER_PHOTO_RATIO, borderRadius: radius.lg, overflow: 'hidden', backgroundColor: colors.primarySoft }}>
              <Picture source={apis && c.photoPath ? { uri: apis.shopFront.imageUrl(c.photoPath) } : pictureWithout(data, c.categoryId)} />
              {c.discountPercent ? <OfferTag label={t('price.off', { n: c.discountPercent })} /> : null}
            </View>
            <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={c.title} />
            <PriceTag pay={formatMoney(c.payMinor, c.currency)} normal={formatMoney(c.priceMinor, c.currency)} />
            <Text numberOfLines={1} style={{ ...nativeText.caption }}>{c.shopName}{c.distanceM !== null ? ` · ${formatDistance(c.distanceM)}` : ''}</Text>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );
};

const Services = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { visitorCountry } = useCountry();
  const [percents, setPercents] = useState<Record<string, number>>({});
  // Service badge: the biggest live discount in that service, in the Customer's Country (nothing is drawn when there is none).
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.categoryPercents(visitorCountry).then((r) => { if (alive && r.ok) setPercents(r.data); });
    return () => { alive = false; };
  }, [apis, visitorCountry]));
  return (
    <TileGrid>
      {data.catalog.categories.map((c) => (
        <ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} art={serviceArt(c.nameEn ?? c.name)} imageUrl={c.iconPath ? data.iconUrl(c.iconPath) : null} label={c.name} badge={percents[c.id] ? t('price.off', { n: percents[c.id] ?? 0 }) : undefined} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
      ))}
      <ServiceTile icon="grid-outline" label={t('home.allServices')} onPress={() => router.push('/look-around')} />
    </TileGrid>
  );
};

const RequestNow = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return (
    <View style={{ flexDirection: 'row', gap: spacing.md }}>
      <ShortcutCard icon="flash" line={t('home.requestNow.title')} title={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} />
      <ShortcutCard icon="map-outline" line={t('home.lookAround.line')} title={t('c.home.title')} onPress={() => router.push('/look-around')} />
    </View>
  );
};

/** Shown to a signed-in customer while phone notifications are off (website: Home widgets, Notification prompt). */
const NotificationPrompt = ({ data }: { data: HomeData }) => {
  const t = useT();
  const { show, turnOn } = useNotificationPrompt();
  if (!show) return null;
  return <Banner icon="notifications-outline" picture={data.lookPicture(currentLook().bellPath) ?? bellArt} title={t('home.notify.title')} body={t('home.notify.body')} actionLabel={t('home.notify.action')} onPress={() => { void turnOn(); }} />;
};

const PromoInvite = () => {
  const t = useT();
  const router = useRouter();
  return <Banner icon="gift-outline" title={t('home.promo.title')} body={t('home.promo.body')} actionLabel={t('home.seeRewards')} onPress={() => router.push('/rewards')} />;
};

/** The picture for something without its own photo: the admin's (Appearance), else the starting picture of the service, else its icon. */
const pictureWithout = (data: HomeData, categoryId: string | null): ImageSourcePropType | null => data.lookPicture(currentLook().noPhotoPath) ?? (categoryId ? photoArt(data.categoryEnglish(categoryId)) : null);
const Picture = ({ source }: { source: ImageSourcePropType | null }) => (source ? <Image accessibilityIgnoresInvertColors source={source} resizeMode="cover" style={{ width: '100%', height: '100%' }} /> : null);

const NearbyCard = ({ vendor, data, offer }: { vendor: SearchResult; data: HomeData; /** undefined: no offer; null: a coupon; a number: the biggest discount percent. */ offer: number | null | undefined }) => {
  const t = useT();
  const categoryName = data.categoryName(vendor.categoryId);
  const iconName = data.categoryIconName(vendor.categoryId);
  const small = data.categoryPicture(vendor.categoryId);
  const photoUrl = vendor.photoPath ? data.photoUrl(vendor.photoPath) : null;
  const picture = photoUrl ? { uri: photoUrl } : pictureWithout(data, vendor.categoryId);
  const onPress = () => data.openShop(vendor);
  const rating = displayRating(vendor);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${vendor.name}, ${categoryName}, ${formatDistance(vendor.distanceM)}`}
      onPress={onPress}
      style={({ pressed }) => ({ ...cardBoxStyle(), width: '48%', padding: 0, gap: 0, opacity: pressed ? 0.85 : 1 })}
    >
      <View style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg, overflow: 'hidden', backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
        {picture ? <Picture source={picture} /> : small ? <Image accessibilityIgnoresInvertColors source={small} resizeMode="contain" style={{ width: sizes.avatarSmall, height: sizes.avatarSmall }} /> : <AppIcon name={iconName} size={sizes.serviceIcon} color={colors.primaryInk} />}
        {offer !== undefined ? <OfferTag label={offer ? t('v.offerTagPercent', { n: offer }) : t('v.offerTag')} /> : null}
      </View>
      <View style={{ padding: spacing.md, gap: spacing.xs }}>
      {vendor.sponsored ? <Text style={{ ...nativeText.label, color: colors.textMuted }}>{t('v.sponsored')}</Text> : null}
      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor)}</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
        {small ? <Image accessibilityIgnoresInvertColors source={small} resizeMode="contain" style={{ width: sizes.icon, height: sizes.icon }} /> : <AppIcon name={iconName} size={sizes.icon} color={colors.textMuted} />}
        <Text numberOfLines={1} style={{ ...nativeText.caption, flex: 1 }}>{categoryName} · {formatDistance(vendor.distanceM)}</Text>
      </View>
      </View>
    </Pressable>
  );
};

const Nearby = ({ data }: { data: HomeData }) => {
  const t = useT();
  const offers = useShopsWithOffers();
  const router = useRouter();
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.nearby')} actionLabel={t('home.seeAll')} onAction={() => router.push('/look-around')} />
      {data.nearby.length === 0 ? <EmptyState title={t('home.nearbyEmpty')} /> : (
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: spacing.md }}>
          {data.nearby.map((v) => <NearbyCard key={v.id} vendor={v} data={data} offer={offers.has(v.id) ? offers.get(v.id) ?? null : undefined} />)}
        </View>
      )}
    </View>
  );
};

const MapPreview = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={t('home.map.open')} onPress={() => router.push('/look-around')}>
      <View style={{ ...cardBoxStyle(), flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
        <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.lg, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name="map-outline" size={sizes.tileIcon} color={colors.primaryInk} />
        </View>
        <View style={{ flex: 1, gap: spacing.xs }}>
          <Text style={{ ...nativeText.h2 }}>{t('c.home.title')}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('home.map.body', { n: data.nearby.length })}</Text>
        </View>
        <AppIcon name="chevron-forward" color={colors.textMuted} />
      </View>
    </Pressable>
  );
};

const Coins = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  const progress = data.progress;
  if (!data.signedIn) return <EmptyState title={t('home.signInTitle')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} />;
  if (!progress) return null;
  return (
    <View style={{ gap: spacing.sm }}>
      <ProgressCard progress={progress} />
      <Button label={t('home.seeRewards')} variant="secondary" onPress={() => router.push('/rewards')} />
    </View>
  );
};

const RecentOrders = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  const { orders, reload } = useOrders();
  useEffect(() => { if (data.signedIn) void reload(); }, [data.signedIn, reload]);
  const shopNames = useMemo(() => new Map(data.catalog.vendors.map((v) => [v.id, v.name])), [data.catalog.vendors]);
  if (!data.signedIn || !orders || orders.length === 0) return null;
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.recent')} actionLabel={t('home.seeAll')} onAction={() => router.push('/activity')} />
      {sortOrdersForInbox(orders).slice(0, RECENT_ORDERS).map((o) => (
        <OrderListItem key={o.id} order={o} title={shopNames.get(o.vendorId) ?? t('orders.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
      ))}
    </View>
  );
};

/** One home-screen widget. The list and order come from the admin (website: Widgets). */
export const CustomerWidgetView = ({ kind, data }: { kind: CustomerWidget; data: HomeData }) => {
  switch (kind) {
    case 'wallet': return <Wallet data={data} />;
    case 'services': return <Services data={data} />;
    case 'promos': return <Promos data={data} />;
    case 'offer_cards': return <OfferCards data={data} />;
    case 'notification_prompt': return <NotificationPrompt data={data} />;
    case 'request_now': return <RequestNow data={data} />;
    case 'promo_invite': return <PromoInvite />;
    case 'nearby': return <Nearby data={data} />;
    case 'map_preview': return <MapPreview data={data} />;
    case 'coins': return <Coins data={data} />;
    case 'recent_orders': return <RecentOrders data={data} />;
    default: {
      const unknown: never = kind;
      return unknown;
    }
  }
};
