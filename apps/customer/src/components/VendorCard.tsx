import { Image, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { activeCurrency, formatDistance, formatMoney } from '@lelelolo/types';
import { Button, cardBoxStyle, TranslatedText } from '@lelelolo/ui';
import { displayRating, type SearchResult } from '@lelelolo/discovery';

/** The lowest price in the shop's own currency, with "about" the amount in the customer's currency when that is another one and the Master entered a rate. */
export const formatPrice = (v: Pick<SearchResult, 'minPriceMinor' | 'currency' | 'comparePriceMinor'>): string => {
  if (v.minPriceMinor === null) return translate('v.askPrice');
  const price = translate('v.fromPrice', { amount: formatMoney(v.minPriceMinor, v.currency) });
  const other = v.currency != null && v.currency !== activeCurrency() && v.comparePriceMinor != null;
  return other ? `${price} (${translate('v.about', { amount: formatMoney(v.comparePriceMinor ?? 0) })})` : price;
};

type Props = { vendor: SearchResult; categoryName: string; photoUrl?: string | null; tag?: string; onOrder: () => void; onChat: () => void };

export const VendorCard = ({ vendor, categoryName, photoUrl, tag, onOrder, onChat }: Props) => {
  const rating = displayRating(vendor);
  return (
    <View style={cardBoxStyle()}>
      <View style={{ flexDirection: 'row', gap: spacing.md, alignItems: 'center' }}>
        {photoUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: photoUrl }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} /> : null}
        <View style={{ flex: 1, gap: spacing.xs }}>
          {tag ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{tag}</Text> : null}
          {vendor.sponsored ? <Text style={{ ...nativeText.label, color: colors.textMuted }}>{translate('v.sponsored')}</Text> : null}
          <Text style={{ ...nativeText.h2 }}><TranslatedText text={vendor.name} />{vendor.verified ? translate('v.verified') : ''}{vendor.founding ? translate('v.founding') : ''}{vendor.topRated ? translate('v.topRated') : ''}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>
            {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor)}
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
