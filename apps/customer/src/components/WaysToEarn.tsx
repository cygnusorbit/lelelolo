import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { humaniseAction, type WayToEarn } from '@lelelolo/types';
import { Card, EmptyState } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** Rewards, Ways to earn (Grab IMG_5792): one card per active coin rule the Master set. */
export const WaysToEarn = () => {
  const t = useT();
  const apis = useApis();
  const [ways, setWays] = useState<WayToEarn[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.vouchers.waysToEarn().then((r) => { if (!alive) return; if (r.ok) setWays(r.data); else setError(r.message); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <View style={{ gap: spacing.md }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {ways === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {ways && ways.length === 0 ? <EmptyState title={t('voucher.waysEmpty')} /> : null}
      {ways?.map((w) => {
        const notes = [w.oncePerUser ? t('voucher.earnOnce') : null, w.dailyCap !== null ? t('voucher.earnDaily', { n: w.dailyCap }) : null, w.holdDays > 0 ? t('voucher.earnHold', { n: w.holdDays }) : null].filter((x): x is string => x !== null);
        return (
          <Card key={w.action}>
            <Text style={{ ...nativeText.h3 }}>{humaniseAction(w.action)}</Text>
            <Text style={{ ...nativeText.h2, color: colors.primaryInk }}>{[w.coins > 0 ? t('voucher.earnCoins', { n: w.coins }) : null, w.xp > 0 ? t('voucher.earnXp', { n: w.xp }) : null].filter(Boolean).join(' · ')}</Text>
            {notes.length > 0 ? <Text style={{ ...nativeText.caption }}>{notes.join(' · ')}</Text> : null}
          </Card>
        );
      })}
    </View>
  );
};
