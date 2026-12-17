import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import type { Member, MemberTier } from '@lelelolo/types';
import { tierText } from '@lelelolo/types';
import { useLocale, useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { Button, Card, EmptyState, Screen, SectionHeader } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/session';

/** Member's benefits (Grab IMG_5781): the tier from the rewards Level, what it gives, the other tiers, the Star rank, and Track progress (the Rewards screen). */
export default function MemberScreen() {
  const t = useT();
  const { locale } = useLocale();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const [member, setMember] = useState<Member | null>(null);
  const [tiers, setTiers] = useState<MemberTier[]>([]);
  useEffect(() => {
    if (!apis || status !== 'signed_in') return;
    void apis.rewards.member().then((r) => { if (r.ok) setMember(r.data); });
    void apis.rewards.tiers().then((r) => { if (r.ok) setTiers(r.data); });
  }, [apis, status]);
  if (status !== 'signed_in' || !apis) return <Screen><EmptyState title={t('member.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /></Screen>;
  if (!member) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  const current = tierText(member.tier, locale);
  const next = member.next_tier ? tierText(member.next_tier, locale) : null;
  return (
    <Screen scroll>
      <Card>
        <View style={{ gap: spacing.sm }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h1 }}>{t('member.yourTier', { name: current.name })}</Text>
          <Text style={{ ...nativeText.body }}>{current.benefits || t('member.noBenefits')}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{next && member.next_tier ? t('member.next', { name: next.name, n: member.next_tier.from_level }) : t('member.top')}</Text>
        </View>
      </Card>
      <Button label={t('member.track')} onPress={() => router.push('/rewards')} />
      <SectionHeader title={t('member.starRank')} />
      <Card>
        <View style={{ gap: spacing.xs }}>
          {member.star_rank !== null ? <Text style={{ ...nativeText.h1, color: colors.primaryInk }}>{`★ ${member.star_rank}`}</Text> : null}
          <Text style={{ ...nativeText.bodyMuted }}>
            {!member.star_rank_on ? t('member.starRankOff') : member.star_rank === null ? t('member.starRankNeeds', { n: member.star_rank_min, have: member.star_count }) : t('member.starRankDetail')}
          </Text>
        </View>
      </Card>
      <SectionHeader title={t('member.tiers')} />
      {tiers.map((tier) => {
        const text = tierText(tier, locale);
        return (
          <Card key={tier.from_level}>
            <View style={{ gap: spacing.xs }}>
              <Text style={{ ...nativeText.h2 }}>{text.name}</Text>
              <Text style={{ ...nativeText.bodyMuted }}>{t('member.fromLevel', { n: tier.from_level })}</Text>
              {text.benefits ? <Text style={{ ...nativeText.body }}>{text.benefits}</Text> : null}
            </View>
          </Card>
        );
      })}
    </Screen>
  );
}
