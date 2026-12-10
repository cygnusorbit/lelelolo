import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { useApis, useCategories } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

export default function Profile() {
  const { state, dispatch } = useVendor();
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [locationMessage, setLocationMessage] = useState<string | null>(null);
  const { categories, source } = useCategories();
  const apis = useApis();
  const savedPhotoUrl = state.profilePhotoPath && apis ? apis.shop.publicPhotoUrl(state.profilePhotoPath) : null;
  const photoShown = state.profilePhotoUri ?? savedPhotoUrl;

  const fillLocation = async () => {
    setLocationMessage(null);
    const perm = await Location.requestForegroundPermissionsAsync();
    if (!perm.granted) { setLocationMessage('Allow location access, or stand at your shop and try again'); return; }
    try {
      const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      dispatch({ type: 'set_location', lat: pos.coords.latitude, lng: pos.coords.longitude });
      setLocationMessage('Shop location saved');
    } catch { setLocationMessage('Could not find your location. Try again outdoors or check that location is on'); }
  };

  const pickPhoto = async () => {
    setPhotoError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setPhotoError('Allow photo access to add a picture'); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [1, 1], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (!res.canceled && uri) dispatch({ type: 'set_photo', uri });
  };

  return (
    <Screen title="Shop profile" scroll>
      <TextField label="Shop name" value={state.shopName} onChangeText={(name) => dispatch({ type: 'set_name', name })} maxLength={60} />
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Category</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {categories.map((c) => (
          <Button key={c.id} label={c.name} variant={state.categoryId === c.id ? 'primary' : 'secondary'} onPress={() => dispatch({ type: 'set_category', categoryId: c.id })} />
        ))}
      </View>
      {source === 'sample' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>Sample categories: connect Supabase to load the live list</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Shop location (where customers find you)</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{state.location ? `Set: ${state.location.lat.toFixed(4)}, ${state.location.lng.toFixed(4)}` : 'Not set yet'}</Text>
      <Button label={state.location ? 'Update to where I am now' : 'Use where I am now'} variant="secondary" onPress={fillLocation} />
      {locationMessage ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{locationMessage}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Profile photo (required)</Text>
      {photoShown ? <Image accessibilityLabel="Your profile photo" source={{ uri: photoShown }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill }} /> : null}
      <Button label={photoShown ? 'Change photo' : 'Add photo'} variant="secondary" onPress={pickPhoto} />
      {photoError ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{photoError}</Text> : null}
    </Screen>
  );
}
