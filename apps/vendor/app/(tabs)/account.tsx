import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { useT } from '@lelelolo/i18n';
import type { MyProfile } from '@lelelolo/types';
import { LanguageToggle, MenuGroup, MenuRow, ProfileHeader, Screen, SectionHeader, SignOutButton } from '@lelelolo/ui';
import { useApis, useAuth, useNotifications } from '../../src/state/AuthProvider';
import { useSignOut } from '../../src/state/PushRegistration';

/** Account tab: your own details, everything about the shop (profile, shop front, services, hours, reviews), rewards, help, safety, settings, language, sign out. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const signOut = useSignOut();
  const apis = useApis();
  const { unread, reload } = useNotifications();
  const [profile, setProfile] = useState<MyProfile | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn) return undefined;
    let alive = true;
    void reload();
    if (apis) void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    return () => { alive = false; };
  }, [signedIn, apis, reload]));
  return (
    <Screen scroll>
      {signedIn ? <ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} /> : null}
      <SectionHeader title={t('account.shop')} />
      <MenuGroup>
        <MenuRow icon="person-outline" label={t('vh.shopProfile')} onPress={() => router.push('/profile')} />
        <MenuRow icon="storefront-outline" label={t('shop.front.title')} onPress={() => router.push('/shopfront')} />
        <MenuRow icon="pricetags-outline" label={t('vh.services')} onPress={() => router.push('/catalog')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
        <MenuRow icon="star-outline" label={t('review.title')} onPress={() => router.push('/reviews')} />
      </MenuGroup>
      <SectionHeader title={t('account.more')} />
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} onPress={() => router.push('/rewards')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={signedIn ? unread : 0} onPress={() => router.push('/notifications')} />
        <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
      </MenuGroup>
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
      </MenuGroup>
      <LanguageToggle />
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
