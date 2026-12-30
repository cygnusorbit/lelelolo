import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Image, Pressable, ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { displayRating, type SearchResult } from '@lelelolo/discovery';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { formatDistance, formatMoney, sortOrdersForInbox, type CustomerWidget, type GeoPoint, type OfferCard, type Progress, type PromoView } from '@lelelolo/types';
import { usePromoOpen } from '../state/usePromoOpen';
import { AppIcon, Banner, Button, cardBoxStyle, EmptyState, OrderListItem, PriceTag, ProgressCard, PromoCarousel, PromoRow, ServiceTile, SectionHeader, ShortcutCard, TileGrid, TranslatedText, WalletStrip } from '@lelelolo/ui';
import { useCatalog, type Catalog } from '../data/useCatalog';
import { useApis, useAuth, useOrders } from '../state/session';
import { useLookAround } from '../state/useLookAround';
import { useNotificationPrompt } from '../state/PushRegistration';
import { useRouteByPosition } from '../state/useRouteByPosition';
import { useSearchCenter } from '../state/useSearchCenter';
import { formatPrice } from '../components/VendorCard';
import { categoryIcon } from './categoryIcon';

const NEARBY_COUNT = 8; // two columns of four
const FEED_PHOTO_RATIO = 4 / 3;
const RECENT_ORDERS = 3;

export type HomeData = { catalog: Catalog; nearby: readonly SearchResult[]; signedIn: boolean; categoryName: (id: string) => string; categoryIconName: (id: string) => ReturnType<typeof categoryIcon>; openShop: (v: SearchResult) => void; photoUrl: (path: string) => string | null; iconUrl: (path: string) => string | null; progress: Progress | null; center: GeoPoint; openVendor: (id: string, name: string) => void };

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
  const icons = useMemo(() => new Map(catalog.categories.map((c) => [c.id, categoryIcon(c.name, c.icon)])), [catalog.categories]);
  return {
    catalog,
    nearby: la.results.slice(0, NEARBY_COUNT),
    signedIn,
    categoryName: (id) => names.get(id) ?? '',
    categoryIconName: (id) => icons.get(id) ?? categoryIcon(''),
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

/** The admin's promotions (website: Promos), swipeable. Nothing is drawn when there are none. */
const Promos = ({ data }: { data: HomeData }) => {
  const apis = useApis();
  const [promos, setPromos] = useState<PromoView[]>([]);
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos().then((r) => { if (alive && r.ok) setPromos(r.data); });
    return () => { alive = false; };
  }, [apis]));
  const open = usePromoOpen(data.signedIn);
  const pictureUrl = (path: string) => (apis ? apis.account.promoPictureUrl(path) : null);
  // Hero banners (with a picture) sit in the big spot first; every other promo goes in the carousel below.
  const heroes = promos.filter((x) => x.placement === 'hero' && x.picturePath !== null);
  const cards = promos.filter((x) => !heroes.includes(x));
  return (
    <>
      <PromoCarousel promos={heroes} onOpen={open} pictureUrl={pictureUrl} hero />
      {heroes.length > 0 ? <PromoRow promos={cards} onOpen={open} pictureUrl={pictureUrl} /> : <PromoCarousel promos={cards} onOpen={open} pictureUrl={pictureUrl} />}
    </>
  );
};

/** Offer cards: services with a live Discount price near the Customer, a sideways row. The Master's switch and limit are on the Country settings page; nothing is drawn when there are none. */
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
            <PriceTag pay={formatMoney(c.payMinor, c.currency)} normal={formatMoney(c.priceMinor, c.currency)} percent={c.discountPercent} />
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
  const [percents, setPercents] = useState<Record<string, number>>({});
  // Service badge: the biggest live discount in that service, in the Customer's Country (nothing is drawn when there is none).
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.categoryPercents().then((r) => { if (alive && r.ok) setPercents(r.data); });
    return () => { alive = false; };
  }, [apis]));
  return (
    <TileGrid>
      {data.catalog.categories.map((c) => (
        <ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} imageUrl={c.iconPath ? data.iconUrl(c.iconPath) : null} label={c.name} badge={percents[c.id] ? t('price.off', { n: percents[c.id] ?? 0 }) : undefined} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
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
const NotificationPrompt = () => {
  const t = useT();
  const { show, turnOn } = useNotificationPrompt();
  if (!show) return null;
  return <Banner icon="notifications-outline" title={t('home.notify.title')} body={t('home.notify.body')} actionLabel={t('home.notify.action')} onPress={() => { void turnOn(); }} />;
};

const PromoInvite = () => {
  const t = useT();
  const router = useRouter();
  return <Banner icon="gift-outline" title={t('home.promo.title')} body={t('home.promo.body')} actionLabel={t('home.seeRewards')} onPress={() => router.push('/rewards')} />;
};

const NearbyCard = ({ vendor, categoryName, iconName, photoUrl, onPress }: { vendor: SearchResult; categoryName: string; iconName: ReturnType<typeof categoryIcon>; photoUrl: string | null; onPress: () => void }) => {
  const t = useT();
  const rating = displayRating(vendor);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${vendor.name}, ${categoryName}, ${formatDistance(vendor.distanceM)}`}
      onPress={onPress}
      style={({ pressed }) => ({ ...cardBoxStyle(), width: '48%', padding: spacing.sm, gap: spacing.xs, opacity: pressed ? 0.85 : 1 })}
    >
      {photoUrl ? (
        <Image accessibilityIgnoresInvertColors source={{ uri: photoUrl }} style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
      ) : (
        <View style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={iconName} size={sizes.serviceIcon} color={colors.primaryInk} />
        </View>
      )}
      {vendor.sponsored ? <Text style={{ ...nativeText.label, color: colors.textMuted }}>{t('v.sponsored')}</Text> : null}
      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor)}</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
        <AppIcon name={iconName} size={sizes.icon} color={colors.textMuted} />
        <Text numberOfLines={1} style={{ ...nativeText.caption, flex: 1 }}>{categoryName} · {formatDistance(vendor.distanceM)}</Text>
      </View>
    </Pressable>
  );
};

const Nearby = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.nearby')} actionLabel={t('home.seeAll')} onAction={() => router.push('/look-around')} />
      {data.nearby.length === 0 ? <EmptyState title={t('home.nearbyEmpty')} /> : (
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: spacing.md }}>
          {data.nearby.map((v) => <NearbyCard key={v.id} vendor={v} categoryName={data.categoryName(v.categoryId)} iconName={data.categoryIconName(v.categoryId)} photoUrl={v.photoPath ? data.photoUrl(v.photoPath) : null} onPress={() => data.openShop(v)} />)}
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
    case 'notification_prompt': return <NotificationPrompt />;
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
