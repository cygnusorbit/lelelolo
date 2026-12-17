import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { isShopId } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { followShop, savePendingNameCard } from '../../src/state/nameCard';
import { useApis, useAuth } from '../../src/state/session';

/** Opened from a Name card link (lelelolo://shop/<id>) by the phone camera. Signed in: the shop is added to Favourites and opens. Not signed in: it is remembered and added after sign-in. */
export default function ShopLink() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { id } = useLocalSearchParams<{ id?: string }>();
  const [message, setMessage] = useState<string | null>(null);
  const valid = isShopId(id);
  useEffect(() => {
    if (!valid || !apis || status === 'loading') return;
    if (status !== 'signed_in') { void savePendingNameCard(id); return; }
    let alive = true;
    void followShop(apis, id).then((r) => {
      if (!alive) return;
      if (r.ok) router.replace({ pathname: '/order/[vendorId]', params: { vendorId: id } });
      else setMessage(r.outsideArea ? t('scan.notInArea') : r.message);
    });
    return () => { alive = false; };
  }, [valid, id, apis, status, router, t]);
  if (!valid) return <Screen><EmptyState title={t('scan.badTitle')} help={t('scan.badHelp')} actionLabel={t('scan.home')} onAction={() => router.replace('/')} /></Screen>;
  if (message !== null) return <Screen><EmptyState title={t('scan.title')} help={message} actionLabel={t('scan.home')} onAction={() => router.replace('/')} /></Screen>;
  if (status === 'signed_in' || status === 'loading') return <Screen><EmptyState title={t('scan.working')} help="" /></Screen>;
  return <Screen><EmptyState title={t('scan.linkTitle')} help={t('scan.linkSignIn')} actionLabel={t('common.signIn')} onAction={() => router.replace('/sign-in')} /></Screen>;
}
