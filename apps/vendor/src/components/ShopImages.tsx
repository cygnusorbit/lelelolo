import * as ImagePicker from 'expo-image-picker';
import { useCallback, useEffect, useState } from 'react';
import { Image, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import type { ShopImageKind } from '@lelelolo/supabase';
import { Button, Card } from '@lelelolo/ui';
import { useApis, useAuth } from '../state/AuthProvider';

/** Logo (square) and banner (wide) for the shop page. Both are optional and shown to customers on the shop screen. */
export const ShopImages = () => {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [paths, setPaths] = useState<{ logo: string | null; banner: string | null }>({ logo: null, banner: null });
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis || !userId) return;
    const r = await apis.shopFront.publicInfo(userId);
    if (r.ok) setPaths({ logo: r.data.logoPath, banner: r.data.bannerPath });
  }, [apis, userId]);
  useEffect(() => { void load(); }, [load]);

  const pick = async (kind: ShopImageKind) => {
    if (!apis || !userId) return;
    setMessage(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setMessage(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: kind === 'logo' ? [1, 1] : [3, 1], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    const r = await apis.shopFront.uploadImage(userId, kind, uri);
    if (!r.ok) { setMessage(r.message); return; }
    setMessage(t('shop.saved'));
    await load();
  };
  const remove = async (kind: ShopImageKind) => {
    if (!apis) return;
    const r = await apis.shopFront.clearImage(kind);
    setMessage(r.ok ? t('shop.saved') : r.message);
    await load();
  };
  if (!apis) return null;
  return (
    <Card>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('shop.images.hint')}</Text>
      {paths.banner ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(paths.banner) }} style={{ width: '100%', height: sizes.promoCard, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Button label={t(paths.banner ? 'shop.images.changeBanner' : 'shop.images.addBanner')} variant="secondary" onPress={() => { void pick('banner'); }} />
        {paths.banner ? <Button label={t('shop.images.remove')} variant="secondary" onPress={() => { void remove('banner'); }} /> : null}
      </View>
      {paths.logo ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(paths.logo) }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} /> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Button label={t(paths.logo ? 'shop.images.changeLogo' : 'shop.images.addLogo')} variant="secondary" onPress={() => { void pick('logo'); }} />
        {paths.logo ? <Button label={t('shop.images.remove')} variant="secondary" onPress={() => { void remove('logo'); }} /> : null}
      </View>
      {message ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{message}</Text> : null}
    </Card>
  );
};
