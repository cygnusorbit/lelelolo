"""Patch 224: member tiers, Member's benefits, Track progress and Star rank (migration 0064)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("224_member_rank")
T = "packages/types/src/rewardView.ts"
p.replace_once(T, "export const ProgressRowSchema = z.object({", """export const MemberTierSchema = z.object({ from_level: z.number().int(), name_en: z.string(), name_th: z.string(), benefits_en: z.string(), benefits_th: z.string() });
/** my_member() (migration 0064): the tier, the next tier and the Star rank (null until there are enough ratings or when the Master switched it off). */
export const MemberRowSchema = z.object({
  level: z.number().int(), tier: MemberTierSchema, next_tier: MemberTierSchema.nullable(),
  star_rank_on: z.boolean(), star_rank_min: z.number().int(), star_count: z.number().int(), star_rank: z.coerce.number().nullable(),
});
export type MemberTier = z.infer<typeof MemberTierSchema>;
export type Member = z.infer<typeof MemberRowSchema>;
/** The name or benefits text in the person's language. */
export const tierText = (tier: MemberTier, locale: string): { name: string; benefits: string } =>
  locale === 'th' ? { name: tier.name_th, benefits: tier.benefits_th } : { name: tier.name_en, benefits: tier.benefits_en };

export const ProgressRowSchema = z.object({""")
R = "packages/supabase/src/rewards.ts"
p.replace_once(R, "HandymanInviteRowSchema, ProgressRowSchema,", "HandymanInviteRowSchema, MemberRowSchema, MemberTierSchema, ProgressRowSchema,")
p.replace_once(R, "type HandymanDraft, type HandymanInviteView, type Progress,", "type HandymanDraft, type HandymanInviteView, type Member, type MemberTier, type Progress,")
p.replace_once(R, "    async history(limit = 50)", """    async member(): Promise<ApiResult<Member>> {
      const { data, error } = await client.rpc('my_member');
      if (error) return failed(error);
      const parsed = MemberRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async tiers(): Promise<ApiResult<MemberTier[]>> {
      const { data, error } = await client.from('member_tiers').select('from_level, name_en, name_th, benefits_en, benefits_th').order('from_level');
      if (error) return failed(error);
      const parsed = z.array(MemberTierSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async history(limit = 50)""")
E, H = "packages/i18n/src/messages/en.ts", "packages/i18n/src/messages/th.ts"
p.replace_once(E, "  'rewards.title': 'Rewards',", """  'rewards.title': 'Rewards',
  'member.title': "Member's benefits",
  'member.track': 'Track progress',
  'member.yourTier': 'Your tier: {{name}}',
  'member.fromLevel': 'From Level {{n}}',
  'member.next': 'Next tier: {{name}}, from Level {{n}}',
  'member.top': 'You are at the highest tier.',
  'member.noBenefits': 'No benefits listed for this tier yet.',
  'member.tiers': 'All tiers',
  'member.starRank': 'Star rank',
  'member.starRankDetail': 'The average of the stars vendors gave you after finished jobs. Only you can see it, and vendors do not see each other\\'s ratings.',
  'member.starRankNeeds': 'Shown after {{n}} ratings. You have {{have}} so far.',
  'member.starRankOff': 'Star rank is switched off.',""")
p.replace_once(H, "  'rewards.title': 'รางวัล',", """  'rewards.title': 'รางวัล',
  'member.title': 'สิทธิประโยชน์สมาชิก',
  'member.track': 'ติดตามความคืบหน้า',
  'member.yourTier': 'ระดับของคุณ: {{name}}',
  'member.fromLevel': 'ตั้งแต่เลเวล {{n}}',
  'member.next': 'ระดับถัดไป: {{name}} ตั้งแต่เลเวล {{n}}',
  'member.top': 'คุณอยู่ระดับสูงสุดแล้ว',
  'member.noBenefits': 'ระดับนี้ยังไม่มีสิทธิประโยชน์ที่แจ้งไว้',
  'member.tiers': 'ทุกระดับ',
  'member.starRank': 'คะแนนดาว',
  'member.starRankDetail': 'ค่าเฉลี่ยดาวที่ผู้ให้บริการให้คุณหลังงานเสร็จ มีเพียงคุณที่เห็น และผู้ให้บริการไม่เห็นคะแนนที่รายอื่นให้',
  'member.starRankNeeds': 'จะแสดงเมื่อมี {{n}} คะแนน ตอนนี้คุณมี {{have}}',
  'member.starRankOff': 'ปิดการแสดงคะแนนดาวอยู่',""")
p.create("apps/customer/app/member.tsx", """import { useRouter } from 'expo-router';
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
""")
p.replace_once("apps/customer/app/_layout.tsx", "        <Stack.Screen name=\"edit-profile\" options={{ title: t('acct.editProfile') }} />", "        <Stack.Screen name=\"edit-profile\" options={{ title: t('acct.editProfile') }} />\n        <Stack.Screen name=\"member\" options={{ title: t('member.title') }} />")
A = "apps/customer/app/(tabs)/account.tsx"
p.replace_once(A, "import { paymentLabel, type Brand, type MyProfile } from '@lelelolo/types';", "import { paymentLabel, tierText, type Brand, type Member, type MyProfile } from '@lelelolo/types';")
p.replace_once(A, "  const [level, setLevel] = useState<number | null>(null);", "  const [level, setLevel] = useState<number | null>(null);\n  const [member, setMember] = useState<Member | null>(null);")
p.replace_once(A, "    void apis.rewards.progress()", "    void apis.rewards.member().then((r) => { if (alive && r.ok) setMember(r.data); });\n    void apis.rewards.progress()")
p.replace_once(A, "          <PillButton icon=\"star-outline\" label={t('rewards.level', { n: level })} onPress={() => router.push('/rewards')} />", "          <PillButton icon=\"star-outline\" label={t('rewards.level', { n: level })} onPress={() => router.push('/rewards')} />\n          {member ? <PillButton icon=\"ribbon-outline\" label={tierText(member.tier, locale).name} onPress={() => router.push('/member')} /> : null}\n          {member?.star_rank != null ? <PillButton icon=\"star-half-outline\" label={`${t('member.starRank')} ★ ${member.star_rank}`} onPress={() => router.push('/member')} /> : null}\n          <PillButton icon=\"trending-up-outline\" label={t('member.track')} onPress={() => router.push('/rewards')} />")
p.replace_once(A, "        <MenuRow icon=\"gift-outline\" label={t('rewards.title')}", "        <MenuRow icon=\"ribbon-outline\" label={t('member.title')} detail={member ? tierText(member.tier, locale).name : undefined} onPress={() => router.push('/member')} />\n        <MenuRow icon=\"gift-outline\" label={t('rewards.title')}")
p.replace_once("apps/web/src/lib/nav.ts", "  { href: '/admin/plans',", "  { href: '/admin/member', label: 'Member tiers', area: 'master', group: 'Catalogue and pricing' },\n  { href: '/admin/plans',")
p.create("apps/web/src/app/admin/member/page.tsx", """'use client';
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Area, Button, Card, Field, Muted, Notice, Row, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Tier = { from_level: number; name_en: string; name_th: string; benefits_en: string; benefits_th: string };
type Settings = { star_rank_enabled: boolean; star_rank_min_ratings: number };

/** The Master's member tiers: names, the Level each tier starts at, the benefits text, and the Star rank switch. */
export default function MemberTiers() {
  const client = getClient();
  const tiers = useLoad<Tier[]>(async () => (client ? client.from('member_tiers').select('from_level, name_en, name_th, benefits_en, benefits_th').order('from_level') : { data: null, error: { message: 'not connected' } }));
  const settings = useLoad<Settings>(async () => (client ? client.from('member_settings').select('star_rank_enabled, star_rank_min_ratings').single() : { data: null, error: { message: 'not connected' } }));
  const [rows, setRows] = useState<Tier[]>([]);
  const [on, setOn] = useState(true);
  const [min, setMin] = useState('5');
  const { busy, message, run } = useAction();
  useEffect(() => { if (tiers.data) setRows(tiers.data); }, [tiers.data]);
  useEffect(() => { if (settings.data) { setOn(settings.data.star_rank_enabled); setMin(String(settings.data.star_rank_min_ratings)); } }, [settings.data]);
  const edit = (level: number, patch: Partial<Tier>) => setRows(rows.map((r) => (r.from_level === level ? { ...r, ...patch } : r)));
  const save = (r: Tier) => { if (client) void run(async () => client.from('member_tiers').update({ name_en: r.name_en.trim(), name_th: r.name_th.trim(), benefits_en: r.benefits_en, benefits_th: r.benefits_th }).eq('from_level', r.from_level), `${r.name_en} saved`, tiers.reload); };
  const saveSettings = () => { if (client) void run(async () => client.rpc('set_member_settings', { p_enabled: on, p_min: Number(min) }), 'Star rank saved', settings.reload); };

  return (
    <Shell area="master" title="Member tiers">
      <Card title="Star rank">
        <Muted>The Star rank is the average of the stars vendors gave a customer after finished jobs. A customer sees only their own average, never who rated them or any single rating, and only after the number of ratings below. Switch it off to hide it for everyone.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Switch label="Show Star rank to customers" value={on} onChange={setOn} disabled={busy} />
        <Row>
          <Field label="Ratings needed before it shows" value={min} onChange={(x) => setMin(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={3} />
          <Button label="Save Star rank" onClick={saveSettings} disabled={busy || !client} />
        </Row>
      </Card>
      {rows.map((r) => (
        <Card key={r.from_level} title={`From Level ${r.from_level}`}>
          <Row>
            <Field label="Name in English" value={r.name_en} onChange={(x) => edit(r.from_level, { name_en: x })} maxLength={30} />
            <Field label="Name in Thai" value={r.name_th} onChange={(x) => edit(r.from_level, { name_th: x })} maxLength={30} />
          </Row>
          <Row>
            <Area label="Benefits in English" value={r.benefits_en} onChange={(x) => edit(r.from_level, { benefits_en: x })} maxLength={600} rows={3} />
            <Area label="Benefits in Thai" value={r.benefits_th} onChange={(x) => edit(r.from_level, { benefits_th: x })} maxLength={600} rows={3} />
          </Row>
          <Row><Button label={`Save ${r.name_en}`} onClick={() => save(r)} disabled={busy || r.name_en.trim() === '' || r.name_th.trim() === ''} /></Row>
        </Card>
      ))}
      <Muted>The benefits text is shown on the customer's Member's benefits page. It is a description only: nothing here changes prices or rewards by itself.</Muted>
    </Shell>
  );
}
""")
p.apply()
