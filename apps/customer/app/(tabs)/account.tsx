import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { View } from 'react-native';
import { spacing } from '@lelelolo/tokens';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import { paymentLabel, tierText, type Brand, type Member, type MyProfile } from '@lelelolo/types';
import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, PillButton, ProfileHeader, Screen, SectionHeader, SignOutButton } from '@lelelolo/ui';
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
  const [coins, setCoins] = useState<number | null>(null);
  const [level, setLevel] = useState<number | null>(null);
  const [member, setMember] = useState<Member | null>(null);
  const [brand, setBrand] = useState<(Brand & { logoUrl: string | null }) | null>(null);
  const signedIn = status === 'signed_in';
  useFocusEffect(useCallback(() => {
    if (!signedIn || !apis) return undefined;
    let alive = true;
    void reload();
    void apis.account.profile().then((r) => { if (alive && r.ok) setProfile(r.data); });
    void apis.account.brand().then((r) => { if (alive && r.ok) setBrand(r.data); });
    void apis.rewards.member().then((r) => { if (alive && r.ok) setMember(r.data); });
    void apis.rewards.progress().then((r) => { if (alive && r.ok) { setCoins(r.data.coins); setLevel(r.data.level); } });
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
      <ProfileHeader profile={profile} avatarUrl={profile?.avatarPath && apis ? apis.account.avatarUrl(profile.avatarPath) : null} onEdit={() => router.push('/edit-profile')} />
      {coins !== null && level !== null ? (
        <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' }}>
          <PillButton icon="gift-outline" label={t('rewards.coins', { n: coins })} onPress={() => router.push('/rewards')} />
          <PillButton icon="star-outline" label={t('rewards.level', { n: level })} onPress={() => router.push('/rewards')} />
          {member ? <PillButton icon="ribbon-outline" label={tierText(member.tier, locale).name} onPress={() => router.push('/member')} /> : null}
          {member?.star_rank != null ? <PillButton icon="star-half-outline" label={`${t('member.starRank')} ★ ${member.star_rank}`} onPress={() => router.push('/member')} /> : null}
          <PillButton icon="trending-up-outline" label={t('member.track')} onPress={() => router.push('/rewards')} />
        </View>
      ) : null}
      <BrandBadge brand={brand} />
      <BetaNote info={beta} />
      <SectionHeader title={t('acct.general')} />
      <MenuGroup>
        <MenuRow icon="heart-outline" label={t('fav.title')} onPress={() => router.push('/favourites')} />
        <MenuRow icon="location-outline" label={t('place.title')} detail={t('place.detail')} onPress={() => router.push('/places')} />
        <MenuRow icon="card-outline" label={t('acct.payment')} detail={profile?.preferredPayment ? paymentLabel[profile.preferredPayment] : t('acct.noPreference')} onPress={() => router.push('/edit-profile')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
      </MenuGroup>
      <SectionHeader title={t('acct.support')} />
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
      </MenuGroup>
      <SectionHeader title={t('account.more')} />
      <MenuGroup>
        <MenuRow icon="trophy-outline" label={t('leaderboard.title')} onPress={() => router.push('/leaderboard')} />
        <MenuRow icon="ribbon-outline" label={t('member.title')} detail={member ? tierText(member.tier, locale).name : undefined} onPress={() => router.push('/member')} />
        <MenuRow icon="gift-outline" label={t('rewards.title')} detail={coins === null ? undefined : t('rewards.coins', { n: coins })} onPress={() => router.push('/rewards')} />
        <MenuRow icon="flash-outline" label={t('orders.myRequests')} onPress={() => router.push('/requests')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={unread} onPress={() => router.push('/notifications')} />
        <MenuRow icon="scan-outline" label={t('scan.title')} detail={t('scan.detail')} onPress={() => router.push('/scan')} />
        <MenuRow icon="notifications-outline" label={t('palert.title')} onPress={() => router.push('/place-alerts')} />
        <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
      </MenuGroup>
      <SignOutButton onSignOut={signOut} />
    </Screen>
  );
}
