import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';

/** Opens the camera. When camera access is not allowed it falls back to the photo library. Null when the person cancels. */
export const choosePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (cam.granted) {
    try {
      const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
      return res.canceled ? null : res.assets?.[0]?.uri ?? null;
    } catch {
      // No camera on this device (for example a Simulator): use the photo library instead of failing.
      return pickFromLibrary();
    }
  }
  return pickFromLibrary();
};

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

/** Best-effort position for stamping a photo. Null when location is off or slow: the photo is still accepted. */
export const currentPosition = async (): Promise<{ lat: number; lng: number } | null> => {
  try {
    const perm = await Location.requestForegroundPermissionsAsync();
    if (perm.status !== 'granted') return null;
    const pos = await Location.getCurrentPositionAsync({});
    return { lat: pos.coords.latitude, lng: pos.coords.longitude };
  } catch {
    return null;
  }
};
