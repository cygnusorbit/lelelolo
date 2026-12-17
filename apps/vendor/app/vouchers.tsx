import { useCallback, useState } from 'react';
import { useFocusEffect, useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { emptyVoucherDraft, type VoucherDraft, type VoucherView } from '@lelelolo/types';
import { Button, Card, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const draftOf = (v: VoucherView): VoucherDraft => ({ id: v.id, title: v.title, coinPrice: String(v.coinPrice), stock: v.stock === null ? '' : String(v.stock), validDays: String(v.validDays), active: v.active });

/** Vouchers (Release 1.5): make vouchers priced in coins and redeem the code a customer shows in store. */
export default function Vouchers() {
  const t = useT();
  const apis = useApis();
  const router = useRouter();
  const [list, setList] = useState<VoucherView[] | null>(null);
  const [draft, setDraft] = useState<VoucherDraft>(emptyVoucherDraft);
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.vouchers.mine();
    if (r.ok) setList(r.data); else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  const save = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.vouchers.save(draft);
    setBusy(false);
    if (r.ok) { setMessage(t('voucher.vendor.saved')); setDraft(emptyVoucherDraft); await load(); } else setError(r.message);
  };
  const redeem = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.vouchers.redeem(code);
    setBusy(false);
    if (r.ok) { setMessage(t('voucher.vendor.redeemed', { title: r.data.title })); setCode(''); } else setError(r.message);
  };
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.h3, color: colors.primaryInk }}>{message}</Text> : null}
      <Card>
        <Text style={{ ...nativeText.h2 }}>{t('voucher.vendor.redeemTitle')}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('voucher.vendor.redeemHelp')}</Text>
        <TextField label={t('voucher.vendor.redeemLabel')} value={code} onChangeText={(v) => setCode(v.toUpperCase())} maxLength={10} />
        <Button label={t('voucher.vendor.redeem')} disabled={busy || code.trim().length < 10} onPress={() => { void redeem(); }} />
        <Button label={t('voucher.vendor.scan')} variant="secondary" onPress={() => router.push('/voucher-scan')} />
      </Card>
      <Card>
        <Text style={{ ...nativeText.h2 }}>{draft.id ? t('voucher.vendor.edit') : t('voucher.vendor.new')}</Text>
        <TextField label={t('voucher.vendor.name')} value={draft.title} onChangeText={(v) => setDraft({ ...draft, title: v })} maxLength={80} />
        <TextField label={t('voucher.vendor.price')} value={draft.coinPrice} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, coinPrice: v })} maxLength={6} />
        <TextField kind="integer" label={t('voucher.vendor.stock')} value={draft.stock} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, stock: v })} maxLength={6} />
        <TextField kind="integer" label={t('voucher.vendor.days')} value={draft.validDays} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, validDays: v })} maxLength={3} />
        <ToggleSwitch label={t('voucher.vendor.active')} value={draft.active} onValueChange={(v) => setDraft({ ...draft, active: v })} />
        <Button label={t('voucher.vendor.save')} disabled={busy} onPress={() => { void save(); }} />
      </Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('voucher.vendor.mine')}</Text>
      {list && list.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('voucher.vendor.none')}</Text> : null}
      {list?.map((v) => (
        <Card key={v.id}>
          <Text style={{ ...nativeText.h3 }}>{v.title}</Text>
          <Text style={{ ...nativeText.body }}>{t('voucher.price', { n: v.coinPrice })}{v.stock !== null ? ` · ${t('voucher.left', { n: v.stock })}` : ''}</Text>
          <View><Button label={t('voucher.vendor.edit')} variant="secondary" onPress={() => setDraft(draftOf(v))} /></View>
        </Card>
      ))}
    </Screen>
  );
}
