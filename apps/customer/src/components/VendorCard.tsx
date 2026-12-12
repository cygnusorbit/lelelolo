import { Image, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { formatDistance } from '@lelelolo/types';
import { Button, cardBoxStyle, TranslatedText } from '@lelelolo/ui';
import { displayRating, type SearchResult } from '@lelelolo/discovery';

export const formatPrice = (minor: number | null): string => (minor === null ? translate('v.askPrice') : translate('v.fromPrice', { n: Math.round(minor / 100) }));

type Props = { vendor: SearchResult; categoryName: string; photoUrl?: string | null; onOrder: () => void; onChat: () => void };

export const VendorCard = ({ vendor, categoryName, photoUrl, onOrder, onChat }: Props) => {
  const rating = displayRating(vendor);
  return (
    <View style={cardBoxStyle()}>
      <View style={{ flexDirection: 'row', gap: spacing.md, alignItems: 'center' }}>
        {photoUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: photoUrl }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} /> : null}
        <View style={{ flex: 1, gap: spacing.xs }}>
          <Text style={{ ...nativeText.h2 }}><TranslatedText text={vendor.name} />{vendor.verified ? translate('v.verified') : ''}{vendor.founding ? translate('v.founding') : ''}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>
            {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}
          </Text>
        </View>
      </View>
      <View style={{ flexDirection: 'row', gap: spacing.sm }}>
        <View style={{ flex: 1 }}><Button label={translate('v.order')} onPress={onOrder} /></View>
        <View style={{ flex: 1 }}><Button label={translate('v.chat')} variant="secondary" onPress={onChat} /></View>
      </View>
    </View>
  );
};
