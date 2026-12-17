import { useRouter } from 'expo-router';
import { useEffect } from 'react';
import { Alert } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { clearPendingNameCard, followShop, loadPendingNameCard } from '../state/nameCard';
import { useApis, useAuth } from '../state/session';

/** A Name card opened before sign-in is added to Favourites as soon as the person has signed in, and its shop opens. Renders nothing. */
export const NameCardGate = () => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  useEffect(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void (async () => {
      const id = await loadPendingNameCard();
      if (id === null || !alive) return;
      await clearPendingNameCard();
      const r = await followShop(apis, id);
      if (!alive) return;
      if (r.ok) router.push({ pathname: '/order/[vendorId]', params: { vendorId: id } });
      else Alert.alert(t('scan.title'), r.outsideArea ? t('scan.notInArea') : r.message);
    })();
    return () => { alive = false; };
  }, [apis, status, router, t]);
  return null;
};
