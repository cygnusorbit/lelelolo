"""Vendor: scan a customer's voucher QR with the camera to redeem it. Followed: customer apps/customer/app/scan.tsx (same camera pattern), vendor Vouchers screen."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

R = Path(os.environ['LELELOLO_ROOT'])
p = Patch("203_voucher-scan")
p.create("apps/vendor/app/voucher-scan.tsx", r"""import { CameraView, useCameraPermissions } from 'expo-camera';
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
""")
V = "packages/types/src/vouchers.ts"
p.replace_once(V, "export type VoucherDraft =", """/** A voucher code is 10 letters and digits A to F and 0 to 9 (what the QR on the customer's phone holds). */
export const normaliseVoucherCode = (text: string): string => text.trim().toUpperCase();
export const isVoucherCode = (text: string): boolean => /^[0-9A-F]{10}$/.test(normaliseVoucherCode(text));

export type VoucherDraft =""", done_if="export const isVoucherCode")
src = (R / "packages/types/src/vouchers.test.ts").read_text(encoding="utf-8")
p.replace_once("packages/types/src/vouchers.test.ts", "import { emptyVoucherDraft, humaniseAction,", "import { emptyVoucherDraft, humaniseAction, isVoucherCode, normaliseVoucherCode,", done_if="isVoucherCode, normaliseVoucherCode,")
p.replace_once("packages/types/src/vouchers.test.ts", "  it('an action code without a translation reads as words', () => {", """  it('only a 10 character code is a voucher code, in any letter case', () => {
    expect(isVoucherCode(' abcdef0123 ')).toBe(true);
    expect(normaliseVoucherCode(' abcdef0123 ')).toBe('ABCDEF0123');
    expect(isVoucherCode('lelelolo://shop/xyz')).toBe(false);
    expect(isVoucherCode('ABCDEF012')).toBe(false);
  });
  it('an action code without a translation reads as words', () => {""", done_if="only a 10 character code")
# vendor wiring
p.replace_once("apps/vendor/package.json", '    "expo-constants": "~17.0.8",\n', '    "expo-camera": "~16.0.0",\n    "expo-constants": "~17.0.8",\n', done_if='"expo-camera"')
p.replace_once("apps/vendor/app.json", '      [\n        "expo-image-picker",', '      [\n        "expo-camera",\n        {\n          "cameraPermission": "Lelelolo Partner needs the camera so you can scan a customer\'s voucher and take proof-of-work photos."\n        }\n      ],\n      [\n        "expo-image-picker",', done_if='"expo-camera"')
p.replace_once("apps/vendor/app/_layout.tsx", "          <Stack.Screen name=\"vouchers\" options={{ title: t('voucher.title') }} />\n", "          <Stack.Screen name=\"vouchers\" options={{ title: t('voucher.title') }} />\n          <Stack.Screen name=\"voucher-scan\" options={{ title: t('voucher.vendor.scan') }} />\n", done_if="voucher-scan")
p.replace_once("apps/vendor/app/vouchers.tsx", "        <Button label={t('voucher.vendor.redeem')} disabled={busy || code.trim().length < 10} onPress={() => { void redeem(); }} />\n", "        <Button label={t('voucher.vendor.redeem')} disabled={busy || code.trim().length < 10} onPress={() => { void redeem(); }} />\n        <Button label={t('voucher.vendor.scan')} variant=\"secondary\" onPress={() => router.push('/voucher-scan')} />\n", done_if="router.push('/voucher-scan')")
p.replace_once("apps/vendor/app/vouchers.tsx", "import { useFocusEffect } from 'expo-router';", "import { useFocusEffect, useRouter } from 'expo-router';", done_if="useFocusEffect, useRouter")
p.replace_once("apps/vendor/app/vouchers.tsx", "  const apis = useApis();\n", "  const apis = useApis();\n  const router = useRouter();\n", done_if="const router = useRouter();")
EN="packages/i18n/src/messages/en.ts"; TH="packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'voucher.vendor.redeemed':", "  'voucher.vendor.scan': 'Scan with camera',\n  'voucher.vendor.scanHelp': 'Point the camera at the QR code on the customer\\'s voucher.',\n  'voucher.vendor.scanPermission': 'Allow the camera so you can scan a customer\\'s voucher.',\n  'voucher.vendor.notVoucher': 'This is not a voucher code.',\n  'voucher.vendor.redeemed':", done_if="'voucher.vendor.scan'")
p.replace_once(TH, "  'voucher.vendor.redeemed':", "  'voucher.vendor.scan': 'สแกนด้วยกล้อง',\n  'voucher.vendor.scanHelp': 'ส่องกล้องไปที่ QR บนบัตรกำนัลของลูกค้า',\n  'voucher.vendor.scanPermission': 'อนุญาตให้ใช้กล้องเพื่อสแกนบัตรกำนัลของลูกค้า',\n  'voucher.vendor.notVoucher': 'นี่ไม่ใช่รหัสบัตรกำนัล',\n  'voucher.vendor.redeemed':", done_if="'voucher.vendor.scan'")
# docs
p.replace_once("docs/MASTER_PLAN.md", "Redeem is by typing the code; scanning with the camera is not built.", "The Vendor redeems by scanning the QR with the camera (Vouchers, Scan with camera) or by typing the code.", done_if="Scan with camera) or by typing")
p.replace_once("docs/STATUS.md", "- Not done: camera scan for redeem,", "- Camera scan for voucher redeem added (patch 203): the vendor app now needs `npm install` (expo-camera) and a new iPhone build.\n- Not done:", done_if="Camera scan for voucher redeem added")
tc = (R / "docs/TEST_CHECKLIST.md").read_text(encoding="utf-8")
last = next(l for l in tc.splitlines() if l.startswith("64. [ ]"))
p.replace_once("docs/TEST_CHECKLIST.md", last, last + "\n65. [ ] Vendor app, Vouchers, Scan with camera: point it at a customer's voucher QR; it says Redeemed. Scanning it again says it was already used. Scanning a Name card QR says it is not a voucher code.", done_if="65. [ ] Vendor app, Vouchers, Scan")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Voucher scan: vendors can redeem a customer's voucher by scanning its QR with the camera (the vendor app now includes expo-camera, so run npm install and make a new iPhone build)\n", done_if="Voucher scan: vendors")
p.apply()
