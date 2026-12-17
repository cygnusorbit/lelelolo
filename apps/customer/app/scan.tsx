import { CameraView, useCameraPermissions } from 'expo-camera';
import { useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, radius, spacing } from '@lelelolo/tokens';
import { parseNameCard } from '@lelelolo/types';
import { Button, EmptyState, Screen } from '@lelelolo/ui';
import { followShop } from '../src/state/nameCard';
import { useApis, useAuth } from '../src/state/session';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;

/** Scan: the camera reads a vendor's Name card, adds that shop to Favourites and opens it. */
export default function Scan() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const [permission, requestPermission] = useCameraPermissions();
  const [message, setMessage] = useState<string | null>(null);
  const busy = useRef(false); // the camera reports the same code many times a second; only the first is handled
  if (status !== 'signed_in') return <Screen><EmptyState title={t('scan.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /></Screen>;
  if (permission === null) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (!permission.granted) return <Screen><EmptyState title={t('scan.title')} help={t('scan.permission')} actionLabel={t('scan.allow')} onAction={() => { void requestPermission(); }} /></Screen>;
  const handle = async (scanned: string) => {
    if (busy.current || !apis) return;
    busy.current = true;
    const id = parseNameCard(scanned, WEB_URL);
    if (id === null) { setMessage(t('scan.notCard')); return; }
    const r = await followShop(apis, id);
    if (r.ok) { router.replace({ pathname: '/order/[vendorId]', params: { vendorId: id } }); return; }
    setMessage(r.outsideArea ? t('scan.notInArea') : r.message);
  };
  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>{t('scan.help')}</Text>
      <View style={{ aspectRatio: 1, borderRadius: radius.md, overflow: 'hidden' }}>
        <CameraView style={{ flex: 1 }} facing="back" barcodeScannerSettings={{ barcodeTypes: ['qr'] }} onBarcodeScanned={message === null ? ({ data }) => { void handle(data); } : undefined} />
      </View>
      {message !== null ? (
        <View style={{ gap: spacing.sm }}>
          <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{message}</Text>
          <Button label={t('scan.again')} variant="secondary" onPress={() => { busy.current = false; setMessage(null); }} />
        </View>
      ) : null}
    </Screen>
  );
}
