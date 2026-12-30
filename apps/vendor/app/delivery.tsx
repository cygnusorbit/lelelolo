import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { deliveryFacts, deliveryModes, emptyDeliveryDraft, readDeliveryDraft, toDeliveryDraft, type DeliveryDraft } from '@lelelolo/types';
import type { MyDelivery } from '@lelelolo/supabase';
import { Button, Card, Chip, Screen, TextField } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** Delivery fee: a Fixed fee or By distance, with Free delivery over, a Delivery distance limit and a Minimum order. Read only when the franchise sets it. */
export default function DeliveryFeeScreen() {
  const t = useT();
  const apis = useApis();
  const [mine, setMine] = useState<MyDelivery | null>(null);
  const [draft, setDraft] = useState<DeliveryDraft>(emptyDeliveryDraft);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.delivery.mine();
    if (!r.ok) { setMessage({ text: r.message, bad: true }); return; }
    setMine(r.data);
    if (r.data) setDraft(toDeliveryDraft(r.data.settings, r.data.currency));
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  if (!mine) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{message?.text ?? t(apis ? 'common.loading' : 'err.signInFirst')}</Text></Screen>;
  const currency = mine.currency;
  const stale = mine.settings !== null && mine.settings.currency !== currency;
  const save = async () => {
    if (!apis) return;
    const read = readDeliveryDraft(draft, currency);
    if (!read.ok) { setMessage({ text: t(read.problem), bad: true }); return; }
    setBusy(true); setMessage(null);
    const r = await apis.delivery.save(read.settings);
    setBusy(false);
    if (r.ok) await load();
    setMessage(r.ok ? { text: t('dlv.saved'), bad: false } : { text: r.message, bad: true });
  };
  const money = (label: string, key: 'fee' | 'perKm' | 'freeOver' | 'minOrder') => (
    <TextField kind="money" currency={currency} label={label} value={draft[key]} onChangeText={(v) => setDraft({ ...draft, [key]: v })} keyboardType="decimal-pad" />
  );
  return (
    <Screen scroll>
      <Card>
        <Text style={{ ...nativeText.bodyMuted }}>{t('dlv.help')}</Text>
        {stale ? <Text style={{ ...nativeText.error }}>{t('dlv.retype')}</Text>
          : mine.settings === null ? <Text style={{ ...nativeText.body }}>{t('dlv.notSet')}</Text>
            : deliveryFacts(mine.settings).map((f) => <Text key={f} style={{ ...nativeText.body }}>{f}</Text>)}
        {!mine.mayChange ? <Text style={{ ...nativeText.label }}>{t('cur.locked')}</Text> : null}
      </Card>
      {mine.mayChange ? (
        <Card>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {deliveryModes.map((m) => <Chip key={m} label={t(m === 'fixed' ? 'dlv.fixed' : 'dlv.distance')} selected={draft.mode === m} onPress={() => setDraft({ ...draft, mode: m })} />)}
          </View>
          {draft.mode === 'distance' && !mine.hasLocation ? <Text style={{ ...nativeText.error }}>{t('err.shopLocationFirst')}</Text> : null}
          {money(t(draft.mode === 'fixed' ? 'dlv.fee' : 'dlv.start', { currency }), 'fee')}
          {draft.mode === 'distance' ? money(t('dlv.perKm', { currency }), 'perKm') : null}
          {draft.mode === 'distance' ? <Text style={{ ...nativeText.caption }}>{t('dlv.perKm.help')}</Text> : null}
          {money(t('dlv.freeOver', { currency }), 'freeOver')}
          <TextField label={t('dlv.limit')} value={draft.limitKm} onChangeText={(v) => setDraft({ ...draft, limitKm: v.replace(/[^0-9.]/g, '') })} keyboardType="decimal-pad" maxLength={5} />
          {money(t('dlv.min', { currency }), 'minOrder')}
          <Button label={t('dlv.save')} disabled={busy} onPress={() => { void save(); }} />
        </Card>
      ) : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message.bad ? colors.danger : colors.text }}>{message.text}</Text> : null}
    </Screen>
  );
}
