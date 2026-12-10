import * as ImagePicker from 'expo-image-picker';
import { useState } from 'react';
import { Image, Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { seedCategories } from '@lelelolo/types';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { useVendor } from '../src/state/VendorProvider';

export default function Profile() {
  const { state, dispatch } = useVendor();
  const [photoError, setPhotoError] = useState<string | null>(null);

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
        {seedCategories.map((c) => (
          <Button key={c.id} label={c.name} variant={state.categoryId === c.id ? 'primary' : 'secondary'} onPress={() => dispatch({ type: 'set_category', categoryId: c.id })} />
        ))}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>Profile photo (required)</Text>
      {state.profilePhotoUri ? <Image accessibilityLabel="Your profile photo" source={{ uri: state.profilePhotoUri }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill }} /> : null}
      <Button label={state.profilePhotoUri ? 'Change photo' : 'Add photo'} variant="secondary" onPress={pickPhoto} />
      {photoError ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{photoError}</Text> : null}
    </Screen>
  );
}
