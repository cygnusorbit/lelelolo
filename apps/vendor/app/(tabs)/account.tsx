import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import type { Brand, MyProfile } from '@lelelolo/types';
import { BetaNote, BrandBadge, MenuGroup, MenuRow, ProfileHeader, Screen, SectionHeader, SignOutButton } from '@lelelolo/ui';
import { useApis, useAuth, useBetaInfo, useNotifications } from '../../src/state/AuthProvider';
import { useDriverMode } from '../../src/state/driverMode';
import { useSignOut } from '../../src/state/PushRegistration';

/** Account tab: your own details, everything about the shop (profile, shop front, services, hours, reviews), rewards, help, safety, settings, language, sign out. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { locale } = useLocale();
  const { status } = useAuth();
  const signOut = useSignOut();
  const apis = useApis();
  const { unread, reload } = useNotifications();
  const beta = useBetaInfo();
  const isDriver = Boolean(useDriverMode()); // a driver has no shop, so the shop entries are hidden
  const [founding, setFounding] = useState(false);
  const [profile, setProfile] = useState<MyProfile | null>(null);
  const [brand, setBrand] = useState<(Brand & { logoUrl: string | null }) | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn) return undefined;
    let alive = true;
    void reload();
    if (apis) void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    if (apis) void apis.account.brand().then((r) => { if (alive && r.ok) setBrand(r.data); });
    if (apis) void apis.beta.amFounding().then((r) => { if (alive && r.ok) setFounding(r.data); });
    return () => { alive = false; };
  }, [signedIn, apis, reload]));
  return (
    <Screen scroll>
      {signedIn ? <ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} /> : null}
      {signedIn ? <BrandBadge brand={brand} /> : null}
      {signedIn ? <BetaNote info={beta} founding={founding} /> : null}
      {isDriver ? null : <SectionHeader title={t('account.shop')} />}
      {isDriver ? null : <MenuGroup>
        <MenuRow icon="person-outline" label={t('vh.shopProfile')} onPress={() => router.push('/profile')} />
        <MenuRow icon="storefront-outline" label={t('shop.front.title')} onPress={() => router.push('/shopfront')} />
        <MenuRow icon="qr-code-outline" label={t('nameCard.title')} onPress={() => router.push('/name-card')} />
        <MenuRow icon="cash-outline" label={t('earn.title')} onPress={() => router.push('/earnings')} />
        <MenuRow icon="trophy-outline" label={t('rank.title')} onPress={() => router.push('/my-ranking')} />
        <MenuRow icon="card-outline" label={t('bill.title')} detail={t('bill.menuDetail')} onPress={() => router.push('/billing')} />
        <MenuRow icon="people-outline" label={t('cust.title')} onPress={() => router.push('/customers')} />
        <MenuRow icon="car-outline" label={t('team.title')} onPress={() => router.push('/team')} />
        <MenuRow icon="shield-checkmark-outline" label={t('doc.title')} onPress={() => router.push('/documents')} />
        <MenuRow icon="construct-outline" label={t('vh.services')} onPress={() => router.push('/services')} />
        <MenuRow icon="pricetags-outline" label={t('vh.products')} onPress={() => router.push('/products')} />
        <MenuRow icon="cash-outline" label={t('cur.title')} onPress={() => router.push('/currency')} />
        <MenuRow icon="bicycle-outline" label={t('dlv.title')} onPress={() => router.push('/delivery')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
        <MenuRow icon="star-outline" label={t('review.title')} onPress={() => router.push('/reviews')} />
      </MenuGroup>}
      <SectionHeader title={t('account.more')} />
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} onPress={() => router.push('/rewards')} />
        <MenuRow icon="ticket-outline" label={t('voucher.title')} onPress={() => router.push('/vouchers')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={signedIn ? unread : 0} onPress={() => router.push('/notifications')} />
        <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
      </MenuGroup>
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
      </MenuGroup>
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
