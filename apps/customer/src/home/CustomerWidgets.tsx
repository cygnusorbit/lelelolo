import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { displayRating, type SearchResult } from '@lelelolo/discovery';
import { colors, fontSizes, fontWeights, radius, sizes, spacing } from '@lelelolo/tokens';
import { formatDistance, sortOrdersForInbox, type CustomerWidget, type Progress } from '@lelelolo/types';
import { AppIcon, Banner, Button, EmptyState, OrderListItem, ProgressCard, SectionHeader, ServiceTile, TileGrid } from '@lelelolo/ui';
import { useCatalog, type Catalog } from '../data/useCatalog';
import { useApis, useAuth, useOrders } from '../state/session';
import { useLookAround } from '../state/useLookAround';
import { useSearchCenter } from '../state/useSearchCenter';
import { formatPrice } from '../components/VendorCard';
import { categoryIcon } from './categoryIcon';

const SERVICE_TILES = 7; // plus "All": two rows of four
const NEARBY_COUNT = 8;
const RECENT_ORDERS = 3;

export type HomeData = { catalog: Catalog; nearby: readonly SearchResult[]; signedIn: boolean; categoryName: (id: string) => string; openShop: (v: SearchResult) => void };

/** Loaded once for the whole home screen, so the widgets share one catalog and one location fix. */
export const useHomeData = (): HomeData => {
  const router = useRouter();
  const { status } = useAuth();
  const catalog = useCatalog();
  const { center } = useSearchCenter();
  const la = useLookAround(catalog.vendors, center);
  const signedIn = status === 'signed_in';
  const names = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c.name])), [catalog.categories]);
  return {
    catalog,
    nearby: la.results.slice(0, NEARBY_COUNT),
    signedIn,
    categoryName: (id) => names.get(id) ?? '',
    openShop: (v) => {
      if (!signedIn) { router.push('/sign-in'); return; }
      router.push({ pathname: '/order/[vendorId]', params: { vendorId: v.id, name: v.name } });
    },
  };
};

const Services = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.services')} />
      <TileGrid>
        {data.catalog.categories.slice(0, SERVICE_TILES).map((c) => (
          <ServiceTile key={c.id} icon={categoryIcon(c.name)} label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
        ))}
        <ServiceTile icon="grid-outline" label={t('home.allServices')} onPress={() => router.push('/look-around')} />
      </TileGrid>
    </View>
  );
};

const RequestNow = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return <Banner tone="strong" icon="flash" title={t('home.requestNow.title')} body={t('home.requestNow.body')} actionLabel={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} />;
};

const PromoInvite = () => {
  const t = useT();
  const router = useRouter();
  return <Banner icon="gift-outline" title={t('home.promo.title')} body={t('home.promo.body')} actionLabel={t('home.seeRewards')} onPress={() => router.push('/rewards')} />;
};

const NearbyCard = ({ vendor, categoryName, onPress }: { vendor: SearchResult; categoryName: string; onPress: () => void }) => {
  const t = useT();
  const rating = displayRating(vendor);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${vendor.name}, ${categoryName}, ${formatDistance(vendor.distanceM)}`}
      onPress={onPress}
      style={({ pressed }) => ({ width: sizes.railCard, backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.85 : 1 })}
    >
      <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
        <AppIcon name={categoryIcon(categoryName)} color={colors.primaryInk} />
      </View>
      <Text numberOfLines={1} style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{vendor.name}</Text>
      <Text numberOfLines={1} style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{categoryName} · {formatDistance(vendor.distanceM)}</Text>
      <Text numberOfLines={1} style={{ color: colors.text, fontSize: fontSizes.caption }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}</Text>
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
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }} style={{ marginHorizontal: -spacing.lg }}>
          <View style={{ width: spacing.lg - spacing.md }} />
          {data.nearby.map((v) => <NearbyCard key={v.id} vendor={v} categoryName={data.categoryName(v.categoryId)} onPress={() => data.openShop(v)} />)}
          <View style={{ width: spacing.lg - spacing.md }} />
        </ScrollView>
      )}
    </View>
  );
};

const MapPreview = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={t('home.map.open')} onPress={() => router.push('/look-around')}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.lg, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name="map-outline" size={sizes.tileIcon} color={colors.primaryInk} />
        </View>
        <View style={{ flex: 1, gap: spacing.xs }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t('c.home.title')}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('home.map.body', { n: data.nearby.length })}</Text>
        </View>
        <AppIcon name="chevron-forward" color={colors.textMuted} />
      </View>
    </Pressable>
  );
};

const Coins = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const [progress, setProgress] = useState<Progress | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || !data.signedIn) return undefined;
    let alive = true;
    void apis.rewards.progress().then((r) => { if (alive && r.ok) setProgress(r.data); });
    return () => { alive = false; };
  }, [apis, data.signedIn]));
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
    case 'services': return <Services data={data} />;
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
