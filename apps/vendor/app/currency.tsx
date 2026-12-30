import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { currencyName } from '@lelelolo/types';
import { Card, Chip, confirmAction, Screen } from '@lelelolo/ui';
import { useVendor } from '../src/state/VendorProvider';

/** Shop currency: the one currency of every price, coupon and fee of this shop, picked from the ones the Master offers in the Country (when the franchise allows it). */
export default function ShopCurrencyScreen() {
  const t = useT();
  const { sync } = useVendor();
  const shop = sync.shopCurrency;
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);
  if (!shop) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t(sync.enabled ? 'common.loading' : 'err.signInFirst')}</Text></Screen>;

  const pick = async (currency: string) => {
    if (busy || currency === shop.currency) return;
    if (!(await confirmAction(t('cur.ask', { currency: currencyName(currency) }), t('cur.ask.help'), t('cur.change')))) return;
    setBusy(true); setMessage(null);
    const problem = await sync.changeCurrency(currency);
    setBusy(false);
    setMessage(problem ? { text: problem, bad: true } : { text: t('cur.changed'), bad: false });
  };
  return (
    <Screen scroll>
      <Card>
        <Text style={{ ...nativeText.h1 }}>{currencyName(shop.currency)}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('cur.help')}</Text>
        {!shop.mayChange ? <Text style={{ ...nativeText.label }}>{t('cur.locked')}</Text> : shop.offered.length > 1 ? (
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {shop.offered.map((c) => <Chip key={c} label={currencyName(c)} selected={c === shop.currency} onPress={() => { void pick(c); }} />)}
          </View>
        ) : null}
        {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message.bad ? colors.danger : colors.text }}>{message.text}</Text> : null}
      </Card>
    </Screen>
  );
}
