"""Patch 269 (My ranking, phase 2): types, supabase call, the Vendor screen "My ranking", the Account menu row, a Home link on the Rating widget, and the texts.
Follows: apps/vendor/app/earnings.tsx (screen pattern), RewardsApi.leaderboard (call pattern), MenuRow in the Vendor Account, the Rating widget in VendorWidgets.tsx."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("269_my_ranking_app")

# ---- types ----
p.replace_once("packages/types/src/rewardView.ts", "/** leaderboard() (migration 0063)", r"""/** my_ranking() (migration 0076): a Vendor's own score, place, status and the points each part gives. A shop that is not approved and published is not ranked yet. */
const MyRankingPointsSchema = z.object({ stars: z.coerce.number(), replies: z.coerce.number(), finished_jobs: z.coerce.number(), cancellations: z.coerce.number(), new_vendor: z.coerce.number() });
export const MyRankingRowSchema = z.union([
  z.object({ ranked: z.literal(false) }),
  z.object({
    ranked: z.literal(true), score: z.coerce.number(), place: z.number().int(), of: z.number().int(), top_rated: z.boolean(), pinned: z.boolean(), sponsored: z.boolean(),
    stars: z.coerce.number(), review_count: z.number().int(), reply_rate: z.coerce.number(), done: z.number().int(), cancelled: z.number().int(), completed_cap: z.number().int(), points: MyRankingPointsSchema,
  }),
]);
export type MyRanking = z.infer<typeof MyRankingRowSchema>;
/** Points are shown to one decimal. */
export const roundPoints = (n: number): number => Math.round(n * 10) / 10;

/** leaderboard() (migration 0063)""")

# ---- supabase ----
R = "packages/supabase/src/rewards.ts"
p.replace_once(R, "HandymanInviteRowSchema, LeaderRowSchema, MemberRowSchema,", "HandymanInviteRowSchema, LeaderRowSchema, MemberRowSchema, MyRankingRowSchema,")
p.replace_once(R, "type HandymanDraft, type HandymanInviteView, type LeaderEntry, type Member,", "type HandymanDraft, type HandymanInviteView, type LeaderEntry, type Member, type MyRanking,")
p.replace_once(R, "    /** The Leaderboard: best-rated vendors,", """    /** My ranking: the signed-in Vendor's own score, place, status and points per part. */
    async myRanking(): Promise<ApiResult<MyRanking>> {
      const { data, error } = await client.rpc('my_ranking');
      if (error) return failed(error);
      const parsed = MyRankingRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** The Leaderboard: best-rated vendors,""")

# ---- texts ----
E = "packages/i18n/src/messages/en.ts"
T = "packages/i18n/src/messages/th.ts"
p.replace_once(E, "  'earn.title': 'Earnings',", """  'earn.title': 'Earnings',
  'rank.title': 'My ranking',
  'rank.outOf': '{{score}} out of 100',
  'rank.score': 'Score',
  'rank.place': 'Place',
  'rank.placeLine': 'Place {{place}} of {{of}} for your service in your area',
  'rank.notRanked': 'Your shop is not ranked yet. It appears here once it is approved and published.',
  'rank.topRated': 'Top rated',
  'rank.pinned': 'Pinned vendors',
  'rank.sponsored': 'Sponsored',
  'rank.stars': 'Stars',
  'rank.replies': 'Replies',
  'rank.finishedJobs': 'Finished jobs',
  'rank.cancellations': 'Cancellations',
  'rank.newVendor': 'New Vendor bonus',
  'rank.points': '{{n}} points',
  'rank.help.stars': 'Your weighted rating is {{stars}} stars from {{n}} reviews. Recent reviews with text and photos count most.',
  'rank.help.replies': 'You replied to {{pct}}% of your reviews. Replying to reviews raises this.',
  'rank.help.finishedJobs': '{{done}} jobs done. Only the first {{cap}} count.',
  'rank.help.cancellations': '{{n}} jobs cancelled. Cancelling many jobs lowers your score.',
  'rank.help.newVendor': 'A bonus while your shop is new.',
  'rank.note': 'The points add up to your score. Other Vendors are never shown here.',""")
p.replace_once(T, "  'earn.title':", """  'rank.title': 'อันดับของฉัน',
  'rank.outOf': '{{score}} จาก 100',
  'rank.score': 'คะแนน',
  'rank.place': 'อันดับที่',
  'rank.placeLine': 'อันดับที่ {{place}} จาก {{of}} ในบริการของคุณในพื้นที่นี้',
  'rank.notRanked': 'ร้านของคุณยังไม่มีอันดับ จะแสดงที่นี่เมื่อร้านได้รับอนุมัติและเผยแพร่แล้ว',
  'rank.topRated': 'คะแนนสูงสุด',
  'rank.pinned': 'ร้านที่ปักหมุด',
  'rank.sponsored': 'สนับสนุน',
  'rank.stars': 'ดาว',
  'rank.replies': 'การตอบกลับ',
  'rank.finishedJobs': 'งานที่เสร็จ',
  'rank.cancellations': 'การยกเลิก',
  'rank.newVendor': 'โบนัสร้านใหม่',
  'rank.points': '{{n}} คะแนน',
  'rank.help.stars': 'คะแนนถ่วงน้ำหนักของคุณคือ {{stars}} ดาวจาก {{n}} รีวิว รีวิวล่าสุดที่มีข้อความและรูปมีน้ำหนักมากที่สุด',
  'rank.help.replies': 'คุณตอบกลับ {{pct}}% ของรีวิว การตอบรีวิวช่วยเพิ่มคะแนนนี้',
  'rank.help.finishedJobs': 'ทำงานเสร็จ {{done}} งาน นับเฉพาะ {{cap}} งานแรก',
  'rank.help.cancellations': 'ยกเลิก {{n}} งาน การยกเลิกงานมากจะลดคะแนนของคุณ',
  'rank.help.newVendor': 'โบนัสขณะที่ร้านของคุณยังใหม่',
  'rank.note': 'คะแนนรวมกันเป็นคะแนนของคุณ ร้านอื่นจะไม่แสดงที่นี่',
  'earn.title':""")

# ---- the screen ----
p.create("apps/vendor/app/my-ranking.tsx", r"""import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { roundPoints, type MyRanking } from '@lelelolo/types';
import { Card, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

type Ranked = Extract<MyRanking, { ranked: true }>;

/** My ranking: the Vendor's own score out of 100, place, status and how many points each part gives. Only the Vendor's own numbers are shown (migration 0076). */
export default function MyRankingScreen() {
  const t = useT();
  const apis = useApis();
  const [data, setData] = useState<MyRanking | null>(null);
  const [error, setError] = useState<string | null>(null);

  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.rewards.myRanking().then((r) => { if (!alive) return; if (r.ok) { setData(r.data); setError(null); } else setError(r.message); });
    return () => { alive = false; };
  }, [apis]));

  if (!apis || (data === null && !error)) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (error) return <Screen><Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text></Screen>;
  if (data === null || !data.ranked) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('rank.notRanked')}</Text></Screen>;
  return <RankedView r={data} />;
}

const Part = ({ label, points, help }: { label: string; points: number; help: string }) => {
  const t = useT();
  return (
    <Card>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
        <Text style={{ ...nativeText.h3, flexShrink: 1 }}>{label}</Text>
        <Text style={{ ...nativeText.h3, color: points < 0 ? colors.danger : colors.primaryInk }}>{t('rank.points', { n: roundPoints(points) })}</Text>
      </View>
      <Text style={{ ...nativeText.bodyMuted }}>{help}</Text>
    </Card>
  );
};

const RankedView = ({ r }: { r: Ranked }) => {
  const t = useT();
  const status = [r.top_rated ? t('rank.topRated') : null, r.pinned ? t('rank.pinned') : null, r.sponsored ? t('rank.sponsored') : null].filter((x): x is string => x !== null);
  return (
    <Screen scroll>
      <Card>
        <Text style={{ ...nativeText.caption }}>{t('rank.score')}</Text>
        <Text style={{ ...nativeText.h1 }}>{t('rank.outOf', { score: roundPoints(r.score) })}</Text>
        <Text style={{ ...nativeText.body }}>{t('rank.placeLine', { place: r.place, of: r.of })}</Text>
        {status.length > 0 ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{status.join(' · ')}</Text> : null}
      </Card>
      <Part label={t('rank.stars')} points={r.points.stars} help={t('rank.help.stars', { stars: r.stars.toFixed(1), n: r.review_count })} />
      <Part label={t('rank.replies')} points={r.points.replies} help={t('rank.help.replies', { pct: Math.round(r.reply_rate * 100) })} />
      <Part label={t('rank.finishedJobs')} points={r.points.finished_jobs} help={t('rank.help.finishedJobs', { done: r.done, cap: r.completed_cap })} />
      <Part label={t('rank.cancellations')} points={r.points.cancellations} help={t('rank.help.cancellations', { n: r.cancelled })} />
      {r.points.new_vendor > 0 ? <Part label={t('rank.newVendor')} points={r.points.new_vendor} help={t('rank.help.newVendor')} /> : null}
      <Text style={{ ...nativeText.caption }}>{t('rank.note')}</Text>
    </Screen>
  );
};
""")
p.replace_once("apps/vendor/app/_layout.tsx", """          <Stack.Screen name="earnings" options={{ title: t('earn.title') }} />""", """          <Stack.Screen name="earnings" options={{ title: t('earn.title') }} />
          <Stack.Screen name="my-ranking" options={{ title: t('rank.title') }} />""")
p.replace_once("apps/vendor/app/(tabs)/account.tsx", """        <MenuRow icon="cash-outline" label={t('earn.title')} onPress={() => router.push('/earnings')} />""", """        <MenuRow icon="cash-outline" label={t('earn.title')} onPress={() => router.push('/earnings')} />
        <MenuRow icon="trophy-outline" label={t('rank.title')} onPress={() => router.push('/my-ranking')} />""")
V = "apps/vendor/src/home/VendorWidgets.tsx"
p.replace_once(V, """  return (
    <EmptyState
      title={t('vhome.rating')}""", """  return (
    <View style={{ gap: spacing.md }}>
    <EmptyState
      title={t('vhome.rating')}""")
p.replace_once(V, """      actionLabel={t('vhome.seeReviews')}
      onAction={() => router.push('/reviews')}
    />
  );""", """      actionLabel={t('vhome.seeReviews')}
      onAction={() => router.push('/reviews')}
    />
    <Button label={t('rank.title')} variant="secondary" onPress={() => router.push('/my-ranking')} />
    </View>
  );""")
p.apply()
