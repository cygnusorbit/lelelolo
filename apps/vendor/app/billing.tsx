import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Linking, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights } from '@lelelolo/tokens';
import { formatPlanPrice, type MyBilling } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const day = (iso: string): string => iso.slice(0, 10);

/**
 * Plan and billing: Free or Pro, when Pro ends, and a button that opens Stripe's own page to start Pro or manage it. During the beta everyone
 * has Pro and nothing is charged (the Master switches billing on later). The app never sees a card.
 */
export default function Billing() {
  const t = useT();
  const apis = useApis();
  const [plan, setPlan] = useState<MyBilling | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.billing.mine().then((r) => { if (!alive) return; if (r.ok) { setPlan(r.data); setError(null); } else setError(r.message); });
    return () => { alive = false; };
  }, [apis]));

  const open = async (job: () => ReturnType<NonNullable<typeof apis>['billing']['startPro']>) => {
    if (busy) return;
    setBusy(true); setError(null);
    const r = await job();
    setBusy(false);
    if (r.ok) void Linking.openURL(r.data); else setError(r.message);
  };

  if (!apis || (!plan && !error)) return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text></Screen>;
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {plan ? (
        <Card>
          <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t(plan.pro ? 'bill.planPro' : 'bill.planFree')}</Text>
          {plan.everyonePro ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('bill.betaNote')}</Text> : null}
          {!plan.everyonePro && plan.pro && plan.proUntil ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('bill.proUntil', { date: day(plan.proUntil) })}</Text> : null}
          {!plan.everyonePro && plan.hasSubscription ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t(plan.cancelAtPeriodEnd ? 'bill.cancelling' : 'bill.renews')}</Text> : null}
          {!plan.everyonePro && !plan.pro ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('bill.freeBody')}</Text> : null}
          {plan.canBuy && plan.priceMinor !== null ? <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{t('bill.price', { price: formatPlanPrice(plan.priceMinor, plan.currency) })}</Text> : null}
          {!plan.everyonePro && !plan.canBuy && !plan.hasSubscription ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('bill.notAvailable')}</Text> : null}
          {plan.canBuy && !plan.hasSubscription ? <Button label={busy ? t('bill.opening') : t('bill.upgrade')} onPress={() => { void open(() => apis.billing.startPro()); }} disabled={busy} /> : null}
          {plan.hasSubscription ? <Button label={busy ? t('bill.opening') : t('bill.manage')} variant="secondary" onPress={() => { void open(() => apis.billing.managePlan()); }} disabled={busy} /> : null}
          {plan.canBuy || plan.hasSubscription ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('bill.afterNote')}</Text> : null}
        </Card>
      ) : null}
    </Screen>
  );
}
