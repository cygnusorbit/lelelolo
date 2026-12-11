import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { useT } from '@lelelolo/i18n';
import { EmptyState, LanguageToggle, MenuGroup, MenuRow, Screen, SignOutButton } from '@lelelolo/ui';
import { useSignOut } from '../../src/state/PushRegistration';
import { useAuth, useNotifications } from '../../src/state/session';

/** Account tab: the menu that used to sit under My orders (requests, notifications, settings), the language switch and sign out. */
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
      {!signedIn ? <EmptyState title={t('account.guest')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
      {signedIn ? (
        <MenuGroup>
          <MenuRow icon="flash-outline" label={t('orders.myRequests')} onPress={() => router.push('/requests')} />
          <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={unread} onPress={() => router.push('/notifications')} />
          <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
          <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        </MenuGroup>
      ) : null}
      <LanguageToggle />
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
