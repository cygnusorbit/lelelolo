import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button } from '@lelelolo/ui';
import { displayRating, type SearchResult } from '@lelelolo/discovery';

export const formatDistance = (m: number): string => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
export const formatPrice = (minor: number | null): string => (minor === null ? 'Ask for price' : `from ฿${Math.round(minor / 100)}`);

type Props = { vendor: SearchResult; categoryName: string; onOrder: () => void; onChat: () => void };

export const VendorCard = ({ vendor, categoryName, onOrder, onChat }: Props) => {
  const rating = displayRating(vendor);
  return (
    <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{vendor.name}{vendor.verified ? ' · Verified' : ''}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>
        {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? 'New' : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}
      </Text>
      <View style={{ flexDirection: 'row', gap: spacing.sm }}>
        <View style={{ flex: 1 }}><Button label="Order" onPress={onOrder} /></View>
        <View style={{ flex: 1 }}><Button label="Chat" variant="secondary" onPress={onChat} /></View>
      </View>
    </View>
  );
};
