import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, radius, spacing } from '@lelelolo/tokens';
import { barHeights, formatBaht, type Earnings } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const CHART_HEIGHT = 96;
const Heading = ({ text }: { text: string }) => <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{text}</Text>;

/** What finished jobs brought in. The four totals are for everyone; the chart, visits and best sellers are Pro tools (open to all during the beta). */
export default function EarningsScreen() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const [data, setData] = useState<Earnings | null>(null);
  const [error, setError] = useState<string | null>(null);

  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.earnings.earnings(30).then((r) => { if (!alive) return; if (r.ok) { setData(r.data); setError(null); } else setError(r.message); });
    return () => { alive = false; };
  }, [apis]));

  if (!apis) return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text></Screen>;
  const heights = data ? barHeights(data.days.map((d) => d.amount_minor)) : [];
  const total = (label: string, v: { jobs: number; amount_minor: number }) => (
    <Card key={label}>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{label}</Text>
      <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{formatBaht(v.amount_minor)}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('earn.jobsCount', { n: v.jobs })}</Text>
    </Card>
  );
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {data === null && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      {data ? (
        <>
          {total(t('earn.today'), data.today)}
          {total(t('earn.week'), data.week)}
          {total(t('earn.month'), data.month)}
          {total(t('earn.total'), data.total)}
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('earn.cancelled', { n: data.cancelled_month })}</Text>
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('earn.note')}</Text>

          {data.pro ? (
            <>
              <Heading text={t('earn.chart')} />
              <Card>
                <View accessibilityRole="image" accessibilityLabel={t('earn.chart')} style={{ flexDirection: 'row', alignItems: 'flex-end', gap: 2, height: CHART_HEIGHT }}>
                  {heights.map((h, i) => <View key={data.days[i]?.day ?? i} style={{ flex: 1, height: Math.max(h * CHART_HEIGHT, 2), backgroundColor: h > 0 ? colors.primary : colors.border, borderRadius: radius.sm }} />)}
                </View>
                <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('earn.visits', { n: data.visits_month })}</Text>
              </Card>
              <Heading text={t('earn.best')} />
              <Card>
                {data.best_sellers.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('earn.none')}</Text> : data.best_sellers.map((b) => (
                  <Text key={b.title} style={{ color: colors.text, fontSize: fontSizes.body }}>{t('earn.bestLine', { title: b.title, n: b.quantity, amount: formatBaht(b.amount_minor) })}</Text>
                ))}
              </Card>
              <Button label={t('cust.title')} variant="secondary" onPress={() => router.push('/customers')} />
            </>
          ) : (
            <Card><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('earn.proNote')}</Text></Card>
          )}
        </>
      ) : null}
    </Screen>
  );
}
