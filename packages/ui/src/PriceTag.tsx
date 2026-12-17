import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';

/** A price with its sale: the price to pay in the main style, the Normal price small and struck through, and the percent saved. Used wherever a Customer sees a discounted price. */
export const PriceTag = ({ pay, normal, percent }: { pay?: string; normal?: string; percent?: number | null }) => {
  const t = useT();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: spacing.sm }}>
      {pay ? <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{pay}</Text> : null}
      {normal ? <Text accessibilityLabel={normal} style={{ ...nativeText.caption, textDecorationLine: 'line-through' }}>{normal}</Text> : null}
      {percent ? <Text style={{ ...nativeText.label, color: colors.danger }}>{t('price.off', { n: percent })}</Text> : null}
    </View>
  );
};
