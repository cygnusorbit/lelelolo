"""Patch 235: Leaderboard screen in the customer app (uses the existing leaderboard() function, no migration)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("235_leaderboard_screen")
p.replace_once("packages/types/src/rewardView.ts", "export type MemberTier = z.infer<typeof MemberTierSchema>;", """/** leaderboard() (migration 0063): the best-rated vendors by weighted stars. */
export const LeaderRowSchema = z.object({ place: z.number().int(), vendor_id: z.string().uuid(), shop_name: z.string(), stars: z.coerce.number(), review_count: z.number().int() });
export type LeaderRow = z.infer<typeof LeaderRowSchema>;
export type MemberTier = z.infer<typeof MemberTierSchema>;""")
p.replace_once("packages/supabase/src/rewards.ts", "  HandymanInviteRowSchema, MemberRowSchema,", "  HandymanInviteRowSchema, LeaderRowSchema, MemberRowSchema,")
p.replace_once("packages/supabase/src/rewards.ts", "type HandymanInviteView, type Member,", "type HandymanInviteView, type LeaderRow, type Member,")
p.replace_once("packages/supabase/src/rewards.ts", "    async tiers(): Promise<ApiResult<MemberTier[]>> {", """    /** The Leaderboard: best-rated vendors, optionally for one category and/or one territory (franchise). */
    async leaderboard(categoryId: string | null, franchiseId: string | null, limit = 10): Promise<ApiResult<LeaderRow[]>> {
      const { data, error } = await client.rpc('leaderboard', { p_category: categoryId, p_franchise: franchiseId, p_limit: limit });
      if (error) return failed(error);
      const parsed = z.array(LeaderRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** The territory (franchise) of the signed-in customer, for the Leaderboard's "My territory" switch. null when signed out or without one. */
    async myTerritory(): Promise<ApiResult<string | null>> {
      const { data: auth, error: authError } = await client.auth.getUser();
      if (authError || !auth.user) return ok(null);
      const { data, error } = await client.from('profiles').select('franchise_id').eq('id', auth.user.id).maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ franchise_id: z.string().uuid().nullable() }).nullable().safeParse(data);
      return parsed.success ? ok(parsed.data?.franchise_id ?? null) : unexpected();
    },
    async tiers(): Promise<ApiResult<MemberTier[]>> {""")
E, T = "packages/i18n/src/messages/en.ts", "packages/i18n/src/messages/th.ts"
p.replace_once(E, "  'member.starRankOff': 'Star rank is switched off.',", """  'member.starRankOff': 'Star rank is switched off.',
  'leaderboard.title': 'Leaderboard',
  'leaderboard.help': 'The best-rated vendors, by weighted stars from real finished jobs.',
  'leaderboard.allCategories': 'All services',
  'leaderboard.myTerritory': 'My territory only',
  'leaderboard.empty': 'No vendor has enough ratings here yet.',
  'leaderboard.reviews': '{{n}} reviews',""")
p.replace_once(T, "  'member.starRankOff': 'ปิดการแสดงคะแนนดาวอยู่',", """  'member.starRankOff': 'ปิดการแสดงคะแนนดาวอยู่',
  'leaderboard.title': 'อันดับผู้ให้บริการ',
  'leaderboard.help': 'ผู้ให้บริการที่ได้คะแนนสูงสุด จากดาวถ่วงน้ำหนักของงานที่เสร็จจริง',
  'leaderboard.allCategories': 'ทุกบริการ',
  'leaderboard.myTerritory': 'เฉพาะพื้นที่ของฉัน',
  'leaderboard.empty': 'ยังไม่มีผู้ให้บริการที่มีคะแนนมากพอในที่นี้',
  'leaderboard.reviews': '{{n}} รีวิว',""")
p.create("apps/customer/app/leaderboard.tsx", """import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import type { LeaderRow } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { Card, Chip, EmptyState, Screen, ToggleSwitch } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { useApis, useAuth } from '../src/state/session';

/** Leaderboard (plan: Top rated badge and Leaderboard): the best-rated vendors by weighted stars, for a service and, if the customer wants, only their own territory. */
export default function LeaderboardScreen() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { categories } = useCatalog();
  const [category, setCategory] = useState<string | null>(null);
  const [mineOnly, setMineOnly] = useState(false);
  const [territory, setTerritory] = useState<string | null>(null);
  const [rows, setRows] = useState<LeaderRow[] | null>(null);

  useEffect(() => {
    if (!apis || status !== 'signed_in') return;
    void apis.rewards.myTerritory().then((r) => { if (r.ok) setTerritory(r.data); });
  }, [apis, status]);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.rewards.leaderboard(category, mineOnly ? territory : null).then((r) => { if (alive) setRows(r.ok ? r.data : []); });
    return () => { alive = false; };
  }, [apis, category, mineOnly, territory]);

  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>{t('leaderboard.help')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Chip label={t('leaderboard.allCategories')} selected={category === null} onPress={() => setCategory(null)} />
        {categories.map((c) => <Chip key={c.id} label={c.name} selected={category === c.id} onPress={() => setCategory(c.id)} />)}
      </View>
      {territory ? <ToggleSwitch label={t('leaderboard.myTerritory')} value={mineOnly} onValueChange={setMineOnly} /> : null}
      {rows !== null && rows.length === 0 ? <EmptyState title={t('leaderboard.title')} help={t('leaderboard.empty')} /> : null}
      {(rows ?? []).map((row) => (
        <Pressable key={row.vendor_id} accessibilityRole="button" onPress={() => router.push({ pathname: '/shop/[id]', params: { id: row.vendor_id } })}>
          <Card>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
              <Text style={{ ...nativeText.h1, color: colors.primaryInk }}>{row.place}</Text>
              <View style={{ flex: 1 }}>
                <Text style={{ ...nativeText.h2 }}>{row.shop_name}</Text>
                <Text style={{ ...nativeText.bodyMuted }}>{`★ ${row.stars.toFixed(1)} · ${t('leaderboard.reviews', { n: row.review_count })}`}</Text>
              </View>
            </View>
          </Card>
        </Pressable>
      ))}
    </Screen>
  );
}
""")
p.replace_once("apps/customer/app/_layout.tsx", "        <Stack.Screen name=\"member\" options={{ title: t('member.title') }} />", "        <Stack.Screen name=\"member\" options={{ title: t('member.title') }} />\n        <Stack.Screen name=\"leaderboard\" options={{ title: t('leaderboard.title') }} />")
p.replace_once("apps/customer/app/(tabs)/account.tsx", "        <MenuRow icon=\"ribbon-outline\" label={t('member.title')}", "        <MenuRow icon=\"trophy-outline\" label={t('leaderboard.title')} onPress={() => router.push('/leaderboard')} />\n        <MenuRow icon=\"ribbon-outline\" label={t('member.title')}")
p.replace_once("docs/MASTER_PLAN.md", "Customer app vendor cards show the Top rated badge; the Master's Ranking page has the Leaderboard by category and territory", "Customer app vendor cards show the Top rated badge; the customer app Account menu has the Leaderboard screen (best-rated vendors, by service, with a My territory switch); the Master's Ranking page has the Leaderboard by category and territory")
p.replace_once("docs/STATUS.md", "- Sponsored by Country (patch 234,", "- Leaderboard screen (patch 235, no migration): customer app, Account menu, Leaderboard: the 10 best-rated vendors by weighted stars, filter by service, My territory switch, tap opens the shop. Not built for Vendors or Franchise staff in the apps. Not verified on a phone.\n- Sponsored by Country (patch 234,")
p.replace_once("docs/TEST_CHECKLIST.md", "84. [ ] Website, Admin, Ranking, Sponsored vendors:", "85. [ ] Customer app, Account, Leaderboard: the list shows places 1 to 10 with stars and review count; choosing a service filters it; the My territory switch (shown when you have a territory) limits it; tapping a row opens the shop; Thai shows Thai text.\n84. [ ] Website, Admin, Ranking, Sponsored vendors:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Leaderboard screen in the customer app: best-rated vendors by service, with a My territory switch\n")
p.apply()
