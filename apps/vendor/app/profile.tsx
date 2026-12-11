import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, LanguageToggle, Screen, SignOutButton, TextField } from '@lelelolo/ui';
import { useApis, useCategories } from '../src/state/AuthProvider';
import { useSignOut } from '../src/state/PushRegistration';
import { useVendor } from '../src/state/VendorProvider';

export default function Profile() {
  const t = useT();
  const { state, dispatch, sync } = useVendor();
  const signOut = useSignOut();
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [locationMessage, setLocationMessage] = useState<string | null>(null);
  const { categories, source } = useCategories();
  const apis = useApis();
  const savedPhotoUrl = state.profilePhotoPath && apis ? apis.shop.publicPhotoUrl(state.profilePhotoPath) : null;
  const photoShown = state.profilePhotoUri ?? savedPhotoUrl;

  const fillLocation = async () => {
    setLocationMessage(null);
    const perm = await Location.requestForegroundPermissionsAsync();
    if (!perm.granted) { setLocationMessage(t('vp.allowLocation')); return; }
    try {
      const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      dispatch({ type: 'set_location', lat: pos.coords.latitude, lng: pos.coords.longitude });
      setLocationMessage(t('vp.locationSaved'));
    } catch { setLocationMessage(t('vp.locationFailed')); }
  };

  const pickPhoto = async () => {
    setPhotoError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setPhotoError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [1, 1], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (!res.canceled && uri) dispatch({ type: 'set_photo', uri });
  };

  return (
    <Screen scroll>
      <TextField label={t('vp.shopName')} value={state.shopName} onChangeText={(name) => dispatch({ type: 'set_name', name })} maxLength={60} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('vp.category')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {categories.map((c) => (
          <Button key={c.id} label={c.name} variant={state.categoryId === c.id ? 'primary' : 'secondary'} onPress={() => dispatch({ type: 'set_category', categoryId: c.id })} />
        ))}
      </View>
      {source === 'sample' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('vp.sampleCategories')}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('vp.shopLocation')}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{state.location ? t('vp.locationSet', { lat: state.location.lat.toFixed(4), lng: state.location.lng.toFixed(4) }) : t('vp.notSet')}</Text>
      <Button label={state.location ? t('vp.updateLocation') : t('vp.useLocation')} variant="secondary" onPress={fillLocation} />
      {locationMessage ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{locationMessage}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{t('vp.profilePhoto')}</Text>
      {photoShown ? <Image accessibilityLabel={t('vp.yourPhoto')} source={{ uri: photoShown }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} /> : null}
      <Button label={photoShown ? t('vp.changePhoto') : t('vp.addPhoto')} variant="secondary" onPress={pickPhoto} />
      {photoError ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{photoError}</Text> : null}
      <LanguageToggle />
      <SignOutButton onSignOut={async () => { await sync.setOnline(false).catch(() => null); return signOut(); }} />
    </Screen>
  );
}
