import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { barHeights, formatTotals, type Earnings } from '@lelelolo/types';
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

  if (!apis) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  const heights = data ? barHeights(data.days.map((d) => d.amount_minor)) : [];
  const total = (label: string, v: Earnings['total']) => (
    <Card key={label}>
      <Text style={{ ...nativeText.caption }}>{label}</Text>
      <Text style={{ ...nativeText.h1 }}>{formatTotals(v.amounts, data?.currency)}</Text>
      <Text style={{ ...nativeText.caption }}>{t('earn.jobsCount', { n: v.jobs })}</Text>
    </Card>
  );
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {data === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {data ? (
        <>
          {total(t('earn.today'), data.today)}
          {total(t('earn.week'), data.week)}
          {total(t('earn.month'), data.month)}
          {total(t('earn.total'), data.total)}
          <Text style={{ ...nativeText.caption }}>{t('earn.cancelled', { n: data.cancelled_month })}</Text>
          <Text style={{ ...nativeText.caption }}>{t('earn.note')}</Text>

          {data.pro ? (
            <>
              <H2>{t('earn.chart')}</H2>
              <Card>
                <View accessibilityRole="image" accessibilityLabel={t('earn.chart')} style={{ flexDirection: 'row', alignItems: 'flex-end', gap: spacing.xs, height: CHART_HEIGHT }}>
                  {heights.map((h, i) => <View key={data.days[i]?.day ?? i} style={{ flex: 1, height: Math.max(h * CHART_HEIGHT, sizes.borderThick), backgroundColor: h > 0 ? colors.primary : colors.border, borderRadius: radius.sm }} />)}
                </View>
                <Text style={{ ...nativeText.caption }}>{t('earn.visits', { n: data.visits_month })}</Text>
              </Card>
              <H2>{t('earn.best')}</H2>
              <Card>
                {data.best_sellers.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('earn.none')}</Text> : data.best_sellers.map((b) => (
                  <Text key={b.title} style={{ ...nativeText.body }}>{t('earn.bestLine', { title: b.title, n: b.quantity, amount: formatTotals(b.amounts, data.currency) })}</Text>
                ))}
              </Card>
              <Button label={t('cust.title')} variant="secondary" onPress={() => router.push('/customers')} />
            </>
          ) : (
            <Card><Text style={{ ...nativeText.bodyMuted }}>{t('earn.proNote')}</Text></Card>
          )}
        </>
      ) : null}
    </Screen>
  );
}
