import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText } from '@lelelolo/tokens';
import { ADDRESS_DETAILS_MAX, canChangeAddress, type OrderView } from '@lelelolo/types';
import { AddressDetailsCard, Button, Card, TextField } from '@lelelolo/ui';
import { useApis, useOrderAddress } from '../state/session';

/** Address details on the customer's own delivery order: written and changed until it is On my way, then only shown. `notSaved`: placing the order worked but saving these did not. */
export const OrderAddress = ({ order, notSaved }: { order: OrderView; notSaved: boolean }) => {
  const t = useT();
  const apis = useApis();
  const { details, error, reload } = useOrderAddress(order.id, order.fulfilment === 'delivery');
  const [draft, setDraft] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);
  useEffect(() => { if (notSaved) setMessage({ text: t('addr.notSaved'), bad: true }); }, [notSaved, t]);

  if (order.fulfilment !== 'delivery') return null;
  if (!canChangeAddress(order)) return details ? <AddressDetailsCard details={details} /> : null;
  if (details === undefined && !error) return null;
  const saved = details ?? '';
  const text = draft ?? saved;
  const save = async () => {
    if (!apis) return;
    setBusy(true); setMessage(null);
    const r = await apis.orders.setAddress(order.id, text);
    if (r.ok) { await reload(); setDraft(null); }
    setBusy(false);
    setMessage(r.ok ? { text: t('addr.saved'), bad: false } : { text: r.message, bad: true });
  };
  return (
    <Card>
      <TextField label={t('addr.title')} placeholder={t('addr.hint')} value={text} onChangeText={(v) => { setDraft(v); setMessage(null); }} maxLength={ADDRESS_DETAILS_MAX} multiline />
      <Text style={{ ...nativeText.caption }}>{t('addr.private')}</Text>
      <Button label={busy ? t('common.saving') : t('common.save')} variant="secondary" disabled={busy || text.trim() === saved} onPress={() => { void save(); }} />
      {message ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message && !message.bad ? colors.success : colors.danger }}>{message?.text ?? error}</Text> : null}
    </Card>
  );
};
