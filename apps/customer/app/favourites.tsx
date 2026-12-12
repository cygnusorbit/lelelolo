import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import type { FavouriteView } from '@lelelolo/types';
import { EmptyState, MenuGroup, MenuRow, Screen } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { categoryIcon } from '../src/home/categoryIcon';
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
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {ids === null && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      {ids !== null && listed.length === 0 ? <EmptyState title={t('fav.empty')} help={t('fav.emptyHelp')} actionLabel={t('home.seeAll')} onAction={() => router.push('/look-around')} /> : null}
      {listed.length > 0 ? (
        <MenuGroup>
          {listed.map((f) => {
            const category = names.get(f.shop.categoryId) ?? '';
            return (
              <MenuRow
                key={f.vendorId}
                icon={categoryIcon(category)}
                label={f.shop.name}
                detail={f.alerts.online || f.alerts.offer || f.alerts.coupon ? `${category} · ${t('fav.notifyOn')}` : category}
                onPress={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: f.vendorId, name: f.shop.name } })}
              />
            );
          })}
        </MenuGroup>
      ) : null}
    </Screen>
  );
}
