import { useCallback, useEffect, useState } from 'react';
import { Image, Text, View } from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, Button } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** The profile photo on Edit profile: Add photo / Change photo picks a square picture, Remove photo clears it. */
export const AvatarPicker = () => {
  const t = useT();
  const apis = useApis();
  const [path, setPath] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.profile().then((r) => { if (alive && r.ok) setPath(r.data.avatarPath); });
    return () => { alive = false; };
  }, [apis]);
  const pick = useCallback(async () => {
    if (!apis) return;
    setError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [1, 1], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    setBusy(true);
    const r = await apis.account.uploadAvatar(uri);
    setBusy(false);
    if (r.ok) setPath(r.data); else setError(r.message);
  }, [apis, t]);
  const remove = useCallback(async () => {
    if (!apis) return;
    setError(null); setBusy(true);
    const r = await apis.account.clearAvatar();
    setBusy(false);
    if (r.ok) setPath(null); else setError(r.message);
  }, [apis]);
  return (
    <View style={{ alignItems: 'center', gap: spacing.md }}>
      <View style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill, backgroundColor: colors.primaryInk, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
        {path && apis ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.account.avatarUrl(path) }} style={{ width: sizes.avatar, height: sizes.avatar }} /> : <AppIcon name="person" size={sizes.tileIcon} color={colors.onPrimaryInk} />}
      </View>
      <Button label={path ? t('acct.photoChange') : t('acct.photoAdd')} variant="secondary" disabled={busy} onPress={() => { void pick(); }} />
      {path ? <Button label={t('acct.photoRemove')} variant="secondary" disabled={busy} onPress={() => { void remove(); }} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </View>
  );
};
