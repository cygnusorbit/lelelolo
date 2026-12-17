import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import type { FavouriteView } from '@lelelolo/types';
import { EmptyState, PictureCard, Screen, SectionHeader } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { useApis, useAuth } from '../src/state/session';

/** Favourites: the shops the person follows (heart on the shop page). Tap one to open the shop. */
export default function Favourites() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const catalog = useCatalog();
  const [ids, setIds] = useState<FavouriteView[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.shopFront.listFavourites().then((r) => { if (!alive) return; if (r.ok) { setIds(r.data); setError(null); } else setError(r.message); });
    return () => { alive = false; };
  }, [apis, status]));
  const shops = useMemo(() => new Map(catalog.vendors.map((v) => [v.id, v])), [catalog.vendors]);
  const names = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c.name])), [catalog.categories]);
  if (status !== 'signed_in') return <Screen><EmptyState title={t('fav.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /></Screen>;
  // A favourite whose shop is not listed any more (closed or hidden) is left out rather than shown without a name.
  const listed = (ids ?? []).flatMap((f) => { const v = shops.get(f.vendorId); return v ? [{ ...f, shop: v }] : []; });
  // One group per service (Category), in the order the services first appear.
  const groups = listed.reduce<{ categoryId: string; rows: typeof listed }[]>((acc, f) => {
    const g = acc.find((x) => x.categoryId === f.shop.categoryId);
    if (g) g.rows.push(f); else acc.push({ categoryId: f.shop.categoryId, rows: [f] });
    return acc;
  }, []);
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {ids === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {ids !== null && listed.length === 0 ? <EmptyState title={t('fav.empty')} help={t('fav.emptyHelp')} actionLabel={t('home.seeAll')} onAction={() => router.push('/look-around')} /> : null}
      {groups.map((g) => {
        const category = names.get(g.categoryId) ?? '';
        return (
          <View key={g.categoryId} style={{ gap: spacing.sm }}>
            <SectionHeader title={category} actionLabel={t('home.seeAll')} onAction={() => router.push({ pathname: '/look-around', params: { category: g.categoryId } })} />
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
              {g.rows.map((f) => (
                <PictureCard
                  key={f.vendorId}
                  uri={f.shop.photoPath && apis ? apis.shop.publicPhotoUrl(f.shop.photoPath) : null}
                  title={f.shop.name}
                  line={f.alerts.online || f.alerts.offer || f.alerts.coupon ? t('fav.notifyOn') : category}
                  onPress={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: f.vendorId, name: f.shop.name } })}
                />
              ))}
            </View>
          </View>
        );
      })}
    </Screen>
  );
}
