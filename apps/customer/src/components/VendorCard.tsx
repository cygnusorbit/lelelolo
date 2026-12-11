import { Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { formatDistance } from '@lelelolo/types';
import { Button } from '@lelelolo/ui';
import { displayRating, type SearchResult } from '@lelelolo/discovery';

export const formatPrice = (minor: number | null): string => (minor === null ? translate('v.askPrice') : translate('v.fromPrice', { n: Math.round(minor / 100) }));

type Props = { vendor: SearchResult; categoryName: string; onOrder: () => void; onChat: () => void };

export const VendorCard = ({ vendor, categoryName, onOrder, onChat }: Props) => {
  const rating = displayRating(vendor);
  return (
    <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{vendor.name}{vendor.verified ? translate('v.verified') : ''}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}
      </Text>
      <View style={{ flexDirection: 'row', gap: spacing.sm }}>
        <View style={{ flex: 1 }}><Button label={translate('v.order')} onPress={onOrder} /></View>
        <View style={{ flex: 1 }}><Button label={translate('v.chat')} variant="secondary" onPress={onChat} /></View>
      </View>
    </View>
  );
};
