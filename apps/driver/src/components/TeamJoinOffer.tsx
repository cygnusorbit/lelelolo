import { useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Button, Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { clearPendingTeamInvite, loadPendingTeamInvite } from '../state/pendingTeamInvite';

type Offer = { token: string; shopName: string };
const CHECK_EVERY_MS = 15_000;

/**
 * On Home: a Team invitation waiting for this person, from a link or QR code they opened (remembered on the phone) or one written for their phone
 * number. They choose Join Team. Nothing is joined without that tap. Lookups that fail stay quiet (no invitation is the normal case).
 */
export const TeamJoinOffer = ({ onJoined }: { onJoined: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [offers, setOffers] = useState<Offer[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refused = useRef(new Set<string>()); // Not now: stays away until the app is opened again
  const load = useCallback(async () => {
    if (!apis) return;
    const list: Offer[] = [];
    const forMe = await apis.team.invitesForMe();
    if (forMe.ok) forMe.data.forEach((o) => list.push({ token: o.token, shopName: o.shopName }));
    const pending = await loadPendingTeamInvite();
    if (pending !== null && !list.some((o) => o.token === pending)) {
      const shop = await apis.team.preview(pending);
      if (shop.ok && shop.data !== null) list.push({ token: pending, shopName: shop.data });
      else if (shop.ok) await clearPendingTeamInvite(); // used, cancelled or expired
    }
    setOffers(list.filter((o) => !refused.current.has(o.token)));
  }, [apis]);
  useFocusEffect(useCallback(() => {
    void load();
    const timer = setInterval(() => { void load(); }, CHECK_EVERY_MS);
    return () => clearInterval(timer);
  }, [load]));

  const join = async (offer: Offer) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.team.accept(offer.token);
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    await clearPendingTeamInvite();
    await onJoined();
  };
  const notNow = async (offer: Offer) => {
    refused.current.add(offer.token);
    const pending = await loadPendingTeamInvite();
    if (pending === offer.token) await clearPendingTeamInvite();
    setOffers((cur) => cur.filter((o) => o.token !== offer.token));
  };

  return (
    <>
      {offers.map((o) => (
        <Card key={o.token}>
          <Text style={{ ...nativeText.h2 }}>{t('team.offer.title', { shop: o.shopName.trim() === '' ? t('team.thisShop') : o.shopName })}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('team.offer.help')}</Text>
          <Button label={t('team.offer.join')} disabled={busy} onPress={() => { void join(o); }} />
          <Button label={t('team.offer.notNow')} variant="secondary" disabled={busy} onPress={() => { void notNow(o); }} />
        </Card>
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </>
  );
};
