import { FlashList } from '@shopify/flash-list';
import { Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import type { SearchResult } from '@lelelolo/discovery';
import type { CategoryInfo } from '../data/seed';
import { VendorCard } from './VendorCard';

type Props = { results: readonly SearchResult[]; categories: readonly CategoryInfo[]; photoUrl?: (path: string) => string | null; offerShops?: ReadonlyMap<string, number | null>; onOrder: (id: string) => void; onChat: (id: string) => void };

export const VendorGrid = ({ results, categories, photoUrl, offerShops, onOrder, onChat }: Props) => (
  <FlashList
    data={results as SearchResult[]}
    estimatedItemSize={130}
    keyExtractor={(v) => v.id}
    contentContainerStyle={{ padding: spacing.lg }}
    ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
    ListEmptyComponent={<Text style={{ ...nativeText.bodyMuted }}>{translate('v.nobody')}</Text>}
    renderItem={({ item }) => (
      <VendorCard vendor={item} categoryName={categories.find((c) => c.id === item.categoryId)?.name ?? ''} photoUrl={item.photoPath && photoUrl ? photoUrl(item.photoPath) : null} tag={offerShops?.has(item.id) ? (offerShops.get(item.id) ? translate('v.offerTagPercent', { n: offerShops.get(item.id) ?? 0 }) : translate('v.offerTag')) : undefined} onOrder={() => onOrder(item.id)} onChat={() => onChat(item.id)} />
    )}
  />
);
