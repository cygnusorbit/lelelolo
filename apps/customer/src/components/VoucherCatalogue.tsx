import { useCallback, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import type { ClaimView, VoucherView } from '@lelelolo/types';
import { Button, Card, EmptyState, QrCode, TranslatedText } from '@lelelolo/ui';
import { useApis } from '../state/session';

const dateText = (ms: number): string => new Date(ms).toLocaleDateString();

/** Rewards, Catalogue: vouchers from Vendors priced in coins, and the vouchers you already claimed with their code (shown as a QR for the Vendor to scan or type). */
export const VoucherCatalogue = ({ onChanged }: { onChanged: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [vouchers, setVouchers] = useState<VoucherView[] | null>(null);
  const [claims, setClaims] = useState<ClaimView[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const load = useCallback(async () => {
    if (!apis) return;
    const [v, c] = await Promise.all([apis.vouchers.catalogue(), apis.vouchers.myClaims()]);
    if (v.ok) setVouchers(v.data); else setError(v.message);
    if (c.ok) setClaims(c.data);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  const claim = async (id: string) => {
    if (!apis) return;
    setBusy(id); setError(null); setMessage(null);
    const r = await apis.vouchers.claim(id);
    setBusy(null);
    if (r.ok) { setMessage(t('voucher.claimed')); onChanged(); await load(); } else setError(r.message);
  };
  return (
    <View style={{ gap: spacing.md }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.h3, color: colors.primaryInk }}>{message}</Text> : null}
      {claims.length > 0 ? <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('voucher.mine')}</Text> : null}
      {claims.map((c) => (
        <Card key={c.id}>
          <TranslatedText style={{ ...nativeText.h3 }} text={c.title} />
          {c.shopName !== '' ? <Text style={{ ...nativeText.bodyMuted }}>{c.shopName}</Text> : null}
          <Text style={{ ...nativeText.body }}>{t(`voucher.status.${c.status}`)} · {t('voucher.expires', { date: dateText(c.expiresAtMs) })}</Text>
          {c.status === 'active' ? (
            <View style={{ alignItems: 'center', gap: spacing.sm }}>
              <QrCode value={c.code} label={t('voucher.code', { code: c.code })} />
              <Text style={{ ...nativeText.h2 }}>{t('voucher.code', { code: c.code })}</Text>
            </View>
          ) : null}
        </Card>
      ))}
      {vouchers === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {vouchers && vouchers.length === 0 ? <EmptyState title={t('voucher.empty')} help={t('voucher.emptyHelp')} /> : null}
      {vouchers?.map((v) => (
        <Card key={v.id}>
          <TranslatedText style={{ ...nativeText.h3 }} text={v.title} />
          {v.shopName !== '' ? <Text style={{ ...nativeText.bodyMuted }}>{v.shopName}</Text> : null}
          <Text style={{ ...nativeText.h2, color: colors.primaryInk }}>{t('voucher.price', { n: v.coinPrice })}</Text>
          {v.stock !== null ? <Text style={{ ...nativeText.caption }}>{t('voucher.left', { n: v.stock })}</Text> : null}
          <Button label={t('voucher.claim')} disabled={busy !== null} onPress={() => { void claim(v.id); }} />
        </Card>
      ))}
    </View>
  );
};
