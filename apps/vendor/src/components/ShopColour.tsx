import { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MyPro } from '@lelelolo/types';
import { Button, Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Pick an accent colour for the shop screen and web page from the Master's list. Pro only; the plan line says where you stand. */
export const ShopColour = () => {
  const t = useT();
  const apis = useApis();
  const [plan, setPlan] = useState<MyPro | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.earnings.myPro();
    if (r.ok) setPlan(r.data);
  }, [apis]);
  useEffect(() => { void load(); }, [load]);

  const choose = async (color: string | null) => {
    if (!apis) return;
    const r = await apis.earnings.setTheme(color);
    setMessage(r.ok ? t('plan.saved') : r.message);
    await load();
  };
  if (!apis || !plan) return null;
  const status = plan.everyoneFree ? t('plan.status.beta') : plan.pro ? t('plan.status.pro', { date: plan.untilMs === null ? '' : new Date(plan.untilMs).toLocaleDateString() }) : t('plan.status.free');
  return (
    <Card>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{status}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {plan.palette.map((c) => (
          <Pressable key={c} accessibilityRole="button" accessibilityLabel={c} accessibilityState={{ selected: plan.themeColor === c }} onPress={() => { void choose(c); }}
            style={{ width: minHitArea, height: minHitArea, borderRadius: radius.pill, backgroundColor: c, borderWidth: plan.themeColor === c ? sizes.borderThick : sizes.borderThin, borderColor: plan.themeColor === c ? colors.text : colors.border, opacity: plan.pro ? 1 : 0.4 }} />
        ))}
      </View>
      {plan.themeColor ? <Button label={t('plan.none')} variant="secondary" onPress={() => { void choose(null); }} /> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{message}</Text> : null}
    </Card>
  );
};
