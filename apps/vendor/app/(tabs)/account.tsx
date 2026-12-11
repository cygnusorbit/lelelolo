import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { useT } from '@lelelolo/i18n';
import { LanguageToggle, MenuGroup, MenuRow, Screen, SectionHeader, SignOutButton } from '@lelelolo/ui';
import { useAuth, useNotifications } from '../../src/state/AuthProvider';
import { useSignOut } from '../../src/state/PushRegistration';

/** Account tab: everything about the shop (profile, shop front, services, hours, reviews), rewards, notifications, settings, language, sign out. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const signOut = useSignOut();
  const { unread, reload } = useNotifications();
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => { if (signedIn) void reload(); }, [signedIn, reload]));
  return (
    <Screen scroll>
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
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
      </MenuGroup>
      <LanguageToggle />
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
