import { FlashList } from '@shopify/flash-list';
import { Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import type { SearchResult } from '@lelelolo/discovery';
import type { CategoryInfo } from '../data/seed';
import { VendorCard } from './VendorCard';

type Props = { results: readonly SearchResult[]; categories: readonly CategoryInfo[]; photoUrl?: (path: string) => string | null; onOrder: (id: string) => void; onChat: (id: string) => void };

export const VendorGrid = ({ results, categories, photoUrl, onOrder, onChat }: Props) => (
  <FlashList
    data={results as SearchResult[]}
    estimatedItemSize={130}
    keyExtractor={(v) => v.id}
    contentContainerStyle={{ padding: spacing.lg }}
    ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
    ListEmptyComponent={<Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('v.nobody')}</Text>}
    renderItem={({ item }) => (
      <VendorCard vendor={item} categoryName={categories.find((c) => c.id === item.categoryId)?.name ?? ''} photoUrl={item.photoPath && photoUrl ? photoUrl(item.photoPath) : null} onOrder={() => onOrder(item.id)} onChat={() => onChat(item.id)} />
    )}
  />
);
