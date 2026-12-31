import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import type { PromoView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen } from '@lelelolo/ui';
import { useCountry } from '../src/state/country';
import { useApis, useAuth } from '../src/state/session';
import { usePromoOpen } from '../src/state/usePromoOpen';

/** Offers (Grab IMG_5774, "Super deals"): the Master's and the Franchise's promos as cards with a button; the footer says only the platform can send here. */
export default function Offers() {
  const t = useT();
  const apis = useApis();
  const { status } = useAuth();
  const { visitorCountry } = useCountry();
  const open = usePromoOpen(status === 'signed_in');
  const [promos, setPromos] = useState<PromoView[] | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos(visitorCountry).then((r) => { if (alive) setPromos(r.ok ? r.data : []); });
    return () => { alive = false; };
  }, [apis, visitorCountry]));
  return (
    <Screen scroll>
      {promos === null ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {promos && promos.length === 0 ? <EmptyState title={t('offers.empty')} /> : null}
      {promos?.map((p) => (
        <Card key={p.id}>
          <Text style={{ ...nativeText.h2 }}>{p.title}</Text>
          {p.body !== '' ? <Text style={{ ...nativeText.body }}>{p.body}</Text> : null}
          <Button label={t('promo.open')} onPress={() => open(p)} />
        </Card>
      ))}
      <View style={{ paddingVertical: spacing.lg }}>
        <Text style={{ ...nativeText.bodyMuted, textAlign: 'center', color: colors.textMuted }}>{t('offers.footer')}</Text>
      </View>
    </Screen>
  );
}
