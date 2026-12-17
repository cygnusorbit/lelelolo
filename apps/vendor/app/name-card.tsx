import { useEffect, useState } from 'react';
import { Share, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { customerAppShopUrl, nameCardLink } from '@lelelolo/types';
import { Button, Card, EmptyState, H2, QrCode, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;
type Info = { shopName: string; approved: boolean };

/** The vendor's Name card: a QR code a customer scans (Scan in the customer app, or the phone camera) to add the shop to their Favourites. */
export default function NameCard() {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [info, setInfo] = useState<Info | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!apis || userId === null) return undefined;
    let alive = true;
    void apis.shop.loadShop(userId).then((r) => {
      if (!alive) return;
      if (r.ok) { setInfo(r.data === null ? null : { shopName: r.data.shopName, approved: r.data.approval === 'approved' }); setError(null); } else setError(r.message);
    });
    return () => { alive = false; };
  }, [apis, userId]);
  if (error) return <Screen><Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text></Screen>;
  if (info === undefined || userId === null) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;
  if (info === null) return <Screen><EmptyState title={t('nameCard.title')} help={t('nameCard.noShop')} /></Screen>;
  const link = WEB_URL ? nameCardLink(WEB_URL, userId) : customerAppShopUrl(userId);
  const shop = info.shopName.trim() === '' ? t('team.thisShop') : info.shopName;
  return (
    <Screen scroll>
      <Card>
        <H2>{shop}</H2>
        <QrCode value={link} label={t('nameCard.qr')} />
        <Text style={{ ...nativeText.bodyMuted }}>{t('nameCard.help')}</Text>
        {info.approved ? null : <Text style={{ ...nativeText.bodyMuted }}>{t('nameCard.notApproved')}</Text>}
      </Card>
      <Button label={t('nameCard.share')} variant="secondary" onPress={() => { void Share.share({ message: t('nameCard.shareMessage', { shop, link }) }); }} />
    </Screen>
  );
}
