import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import { paymentLabel, type Brand, type MyProfile } from '@lelelolo/types';
import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, ProfileHeader, Screen, SignOutButton } from '@lelelolo/ui';
import { useSignOut } from '../../src/state/PushRegistration';
import { useApis, useAuth, useBetaInfo, useNotifications } from '../../src/state/session';

/** Account tab, laid out like Grab's: profile card, then Favourites / Saved places / Payment, rewards and activity, help, safety and settings. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { locale } = useLocale();
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const { unread, reload } = useNotifications();
  const beta = useBetaInfo();
  const [profile, setProfile] = useState<MyProfile | null>(null);
  const [brand, setBrand] = useState<(Brand & { logoUrl: string | null }) | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn || !apis) return undefined;
    let alive = true;
    void reload();
    void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    void apis.account.brand().then((r) => { if (alive && r.ok) setBrand(r.data); });
    return () => { alive = false; };
  }, [signedIn, apis, reload]));
  if (!signedIn) {
    return (
      <Screen scroll>
        <EmptyState title={t('account.guest')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} />
        <MenuGroup>
          <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
          <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
        </MenuGroup>
      </Screen>
    );
  }
  return (
    <Screen scroll>
      <ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} />
      <BrandBadge brand={brand} />
      <BetaNote info={beta} />
      <MenuGroup>
        <MenuRow icon="heart-outline" label={t('fav.title')} onPress={() => router.push('/favourites')} />
        <MenuRow icon="location-outline" label={t('place.title')} detail={t('place.detail')} onPress={() => router.push('/places')} />
        <MenuRow icon="notifications-outline" label={t('palert.title')} onPress={() => router.push('/place-alerts')} />
        <MenuRow icon="card-outline" label={t('acct.payment')} detail={profile?.preferredPayment ? paymentLabel[profile.preferredPayment] : t('acct.noPreference')} onPress={() => router.push('/edit-profile')} />
      </MenuGroup>
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} onPress={() => router.push('/rewards')} />
        <MenuRow icon="flash-outline" label={t('orders.myRequests')} onPress={() => router.push('/requests')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={unread} onPress={() => router.push('/notifications')} />
        <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
      </MenuGroup>
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
      </MenuGroup>
      <SignOutButton onSignOut={signOut} />
    </Screen>
  );
}
