import * as ImagePicker from 'expo-image-picker';

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** Opens the camera, or the photo library when the camera is not allowed or missing (the same steps as the vendor app). Null when the person cancels. */
export const takePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (!cam.granted) return pickFromLibrary();
  try {
    const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
    return res.canceled ? null : res.assets?.[0]?.uri ?? null;
  } catch {
    return pickFromLibrary(); // no camera on this device (for example a Simulator)
  }
};
