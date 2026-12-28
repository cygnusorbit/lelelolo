import * as Font from 'expo-font';
import { fontFaceName, type FontFamilyKey, type FontWeightValue } from '@lelelolo/tokens';

type BundledFamily = Exclude<FontFamilyKey, 'system'>;
const WEIGHTS: readonly FontWeightValue[] = ['400', '500', '600', '700'];

/**
 * The font files that ship inside the apps (from the @expo-google-fonts packages), four weights per family.
 * They are named exactly as `fontFaceName` in packages/tokens names them, so a text style asks for "Prompt_600SemiBold" and gets that file.
 * Only the four weights the text roles use are bundled, not every weight of every family.
 */
const FILES: Readonly<Record<BundledFamily, Readonly<Record<FontWeightValue, number>>>> = {
  prompt: {
    '400': require('@expo-google-fonts/prompt/400Regular/Prompt_400Regular.ttf'), '500': require('@expo-google-fonts/prompt/500Medium/Prompt_500Medium.ttf'),
    '600': require('@expo-google-fonts/prompt/600SemiBold/Prompt_600SemiBold.ttf'), '700': require('@expo-google-fonts/prompt/700Bold/Prompt_700Bold.ttf'),
  },
  sarabun: {
    '400': require('@expo-google-fonts/sarabun/400Regular/Sarabun_400Regular.ttf'), '500': require('@expo-google-fonts/sarabun/500Medium/Sarabun_500Medium.ttf'),
    '600': require('@expo-google-fonts/sarabun/600SemiBold/Sarabun_600SemiBold.ttf'), '700': require('@expo-google-fonts/sarabun/700Bold/Sarabun_700Bold.ttf'),
  },
  noto_sans_thai: {
    '400': require('@expo-google-fonts/noto-sans-thai/400Regular/NotoSansThai_400Regular.ttf'), '500': require('@expo-google-fonts/noto-sans-thai/500Medium/NotoSansThai_500Medium.ttf'),
    '600': require('@expo-google-fonts/noto-sans-thai/600SemiBold/NotoSansThai_600SemiBold.ttf'), '700': require('@expo-google-fonts/noto-sans-thai/700Bold/NotoSansThai_700Bold.ttf'),
  },
  inter: {
    '400': require('@expo-google-fonts/inter/400Regular/Inter_400Regular.ttf'), '500': require('@expo-google-fonts/inter/500Medium/Inter_500Medium.ttf'),
    '600': require('@expo-google-fonts/inter/600SemiBold/Inter_600SemiBold.ttf'), '700': require('@expo-google-fonts/inter/700Bold/Inter_700Bold.ttf'),
  },
  outfit: {
    '400': require('@expo-google-fonts/outfit/400Regular/Outfit_400Regular.ttf'), '500': require('@expo-google-fonts/outfit/500Medium/Outfit_500Medium.ttf'),
    '600': require('@expo-google-fonts/outfit/600SemiBold/Outfit_600SemiBold.ttf'), '700': require('@expo-google-fonts/outfit/700Bold/Outfit_700Bold.ttf'),
  },
};

/** Makes the four weights of one family ready to draw. The phone's own font needs nothing. false when a file could not be loaded: the caller then keeps the phone's font. */
export const loadFontFamily = async (family: FontFamilyKey): Promise<boolean> => {
  if (family === 'system') return true;
  try {
    const sources: Record<string, number> = {};
    for (const w of WEIGHTS) {
      const name = fontFaceName(family, w);
      if (name) sources[name] = FILES[family][w];
    }
    await Font.loadAsync(sources);
    return true;
  } catch {
    return false;
  }
};
