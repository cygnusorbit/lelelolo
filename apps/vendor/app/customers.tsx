import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { daysAgo, formatBaht, type CustomerView } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** People who had a finished job from you. A reminder is a notification that opens your shop: one per person every 2 weeks (Pro tool, open to all during the beta). */
export default function Customers() {
  const t = useT();
  const apis = useApis();
  const [list, setList] = useState<CustomerView[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.earnings.customers();
    if (r.ok) { setList(r.data); setError(null); } else { setList([]); setError(r.message); }
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const remind = async (id: string) => {
    if (!apis) return;
    setBusyId(id); setMessage(null); setError(null);
    const r = await apis.earnings.remind(id);
    setBusyId(null);
    if (r.ok) { setMessage(t('cust.reminded')); await load(); } else setError(r.message);
  };

  const now = Date.now();
  return (
    <Screen scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('cust.hint')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{message}</Text> : null}
      {list === null ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      {list && list.length === 0 && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('cust.none')}</Text> : null}
      {(list ?? []).map((c) => {
        const days = daysAgo(c.lastOrderMs, now);
        return (
          <Card key={c.id}>
            <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{c.name === '' ? t('cust.noName') : c.name}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('cust.line', { jobs: c.jobs, amount: formatBaht(c.spentMinor) })}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{days === 0 ? t('cust.lastToday') : t('cust.lastDays', { n: days })}</Text>
            <Button label={t('cust.remind')} variant="secondary" onPress={() => { void remind(c.id); }} disabled={!c.canRemind || busyId !== null} />
          </Card>
        );
      })}
    </Screen>
  );
}
