import { useFocusEffect } from 'expo-router';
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
