import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import type { MyProfile } from '@lelelolo/types';
import { MenuGroup, MenuRow, ProfileHeader, Screen, SignOutButton } from '@lelelolo/ui';
import { useApis, useAuth, useNotifications } from '../src/state/AuthProvider';
import { useSignOut } from '../src/state/PushRegistration';

/** Account of a driver: own details, rewards, notifications, help, safety, settings, language, sign out. */
export default function Account() {
  const router = useRouter();
  const t = useT();
  const { locale } = useLocale();
  const { status } = useAuth();
  const signOut = useSignOut();
  const apis = useApis();
  const { unread, reload } = useNotifications();
  const [profile, setProfile] = useState<MyProfile | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn || !apis) return undefined;
    let alive = true;
    void reload();
    void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    return () => { alive = false; };
  }, [signedIn, apis, reload]));
  return (
    <Screen scroll>
      {signedIn ? <ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} /> : null}
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} onPress={() => router.push('/rewards')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={signedIn ? unread : 0} onPress={() => router.push('/notifications')} />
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
