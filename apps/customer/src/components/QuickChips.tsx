import { ScrollView } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing } from '@lelelolo/tokens';
import type { SortKey } from '@lelelolo/discovery';
import { Chip } from '@lelelolo/ui';

/** The quick filters in a sideways row above the results (Grab IMG_5776). Same filters as the Filters sheet, so switching one here switches it there. */
export const QuickChips = ({ availableNow, verifiedOnly, sort, onAvailableNow, onVerifiedOnly, onSort }: {
  availableNow: boolean; verifiedOnly: boolean; sort: SortKey; onAvailableNow: (v: boolean) => void; onVerifiedOnly: (v: boolean) => void; onSort: (s: SortKey) => void;
}) => {
  const t = useT();
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }} style={{ flexGrow: 0 }}>
      <Chip label={t('f.availableNow')} selected={availableNow} onPress={() => onAvailableNow(!availableNow)} />
      <Chip label={t('f.verifiedOnly')} selected={verifiedOnly} onPress={() => onVerifiedOnly(!verifiedOnly)} />
      <Chip label={t('f.topRated')} selected={sort === 'top_rated'} onPress={() => onSort(sort === 'top_rated' ? 'recommended' : 'top_rated')} />
      <Chip label={t('f.lowestPrice')} selected={sort === 'lowest_price'} onPress={() => onSort(sort === 'lowest_price' ? 'recommended' : 'lowest_price')} />
    </ScrollView>
  );
};
