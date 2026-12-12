import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, radius, spacing, textStyles } from '@lelelolo/tokens';
import { barHeights, formatBaht, type Earnings } from '@lelelolo/types';
import { Button, Card, Screen, H2 } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const CHART_HEIGHT = 96;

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

  if (!apis) return <Screen><Text style={{ ...textStyles.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  const heights = data ? barHeights(data.days.map((d) => d.amount_minor)) : [];
  const total = (label: string, v: { jobs: number; amount_minor: number }) => (
    <Card key={label}>
      <Text style={{ ...textStyles.caption }}>{label}</Text>
      <Text style={{ ...textStyles.h1 }}>{formatBaht(v.amount_minor)}</Text>
      <Text style={{ ...textStyles.caption }}>{t('earn.jobsCount', { n: v.jobs })}</Text>
    </Card>
  );
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...textStyles.error }}>{error}</Text> : null}
      {data === null && !error ? <Text style={{ ...textStyles.bodyMuted }}>{t('common.loading')}</Text> : null}
      {data ? (
        <>
          {total(t('earn.today'), data.today)}
          {total(t('earn.week'), data.week)}
          {total(t('earn.month'), data.month)}
          {total(t('earn.total'), data.total)}
          <Text style={{ ...textStyles.caption }}>{t('earn.cancelled', { n: data.cancelled_month })}</Text>
          <Text style={{ ...textStyles.caption }}>{t('earn.note')}</Text>

          {data.pro ? (
            <>
              <H2>{t('earn.chart')}</H2>
              <Card>
                <View accessibilityRole="image" accessibilityLabel={t('earn.chart')} style={{ flexDirection: 'row', alignItems: 'flex-end', gap: 2, height: CHART_HEIGHT }}>
                  {heights.map((h, i) => <View key={data.days[i]?.day ?? i} style={{ flex: 1, height: Math.max(h * CHART_HEIGHT, 2), backgroundColor: h > 0 ? colors.primary : colors.border, borderRadius: radius.sm }} />)}
                </View>
                <Text style={{ ...textStyles.caption }}>{t('earn.visits', { n: data.visits_month })}</Text>
              </Card>
              <H2>{t('earn.best')}</H2>
              <Card>
                {data.best_sellers.length === 0 ? <Text style={{ ...textStyles.bodyMuted }}>{t('earn.none')}</Text> : data.best_sellers.map((b) => (
                  <Text key={b.title} style={{ ...textStyles.body }}>{t('earn.bestLine', { title: b.title, n: b.quantity, amount: formatBaht(b.amount_minor) })}</Text>
                ))}
              </Card>
              <Button label={t('cust.title')} variant="secondary" onPress={() => router.push('/customers')} />
            </>
          ) : (
            <Card><Text style={{ ...textStyles.bodyMuted }}>{t('earn.proNote')}</Text></Card>
          )}
        </>
      ) : null}
    </Screen>
  );
}
