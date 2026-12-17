import { CameraView, useCameraPermissions } from 'expo-camera';
import { useRef, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, spacing } from '@lelelolo/tokens';
import { isVoucherCode, normaliseVoucherCode } from '@lelelolo/types';
import { Button, EmptyState, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** Scan a customer's voucher QR in store. The camera reads the code and the voucher is redeemed once. */
export default function VoucherScan() {
  const t = useT();
  const apis = useApis();
  const [permission, requestPermission] = useCameraPermissions();
  const [done, setDone] = useState<{ ok: boolean; text: string } | null>(null);
  const busy = useRef(false); // the camera reports the same code many times a second; only the first is handled
  if (permission === null) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (!permission.granted) return <Screen><EmptyState title={t('voucher.vendor.scan')} help={t('voucher.vendor.scanPermission')} actionLabel={t('scan.allow')} onAction={() => { void requestPermission(); }} /></Screen>;
  const handle = async (scanned: string) => {
    if (busy.current || !apis) return;
    busy.current = true;
    if (!isVoucherCode(scanned)) { setDone({ ok: false, text: t('voucher.vendor.notVoucher') }); return; }
    const r = await apis.vouchers.redeem(normaliseVoucherCode(scanned));
    setDone(r.ok ? { ok: true, text: t('voucher.vendor.redeemed', { title: r.data.title }) } : { ok: false, text: r.message });
  };
  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>{t('voucher.vendor.scanHelp')}</Text>
      <View style={{ aspectRatio: 1, borderRadius: radius.md, overflow: 'hidden' }}>
        <CameraView style={{ flex: 1 }} facing="back" barcodeScannerSettings={{ barcodeTypes: ['qr'] }} onBarcodeScanned={done === null ? ({ data }) => { void handle(data); } : undefined} />
      </View>
      {done !== null ? (
        <View style={{ gap: spacing.sm }}>
          <Text accessibilityLiveRegion="polite" style={done.ok ? { ...nativeText.h3, color: colors.primaryInk } : { ...nativeText.error }}>{done.text}</Text>
          <Button label={t('scan.again')} variant="secondary" onPress={() => { busy.current = false; setDone(null); }} />
        </View>
      ) : null}
    </Screen>
  );
}
