import { ScrollView, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { useT, type TranslationKey } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button, StepSlider, ToggleSwitch } from '@lelelolo/ui';
import type { SortKey } from '@lelelolo/discovery';
import type { CategoryInfo } from '../data/seed';
import { PRICE_STEPS_BAHT, RADIUS_STEPS_M, RATING_STEPS } from '../state/useLookAround';

type Props = {
  categories: readonly CategoryInfo[];
  counts: Record<string, number>;
  selected: readonly string[];
  radiusM: number;
  availableNow: boolean;
  verifiedOnly: boolean;
  sort: SortKey;
  minRating: number | undefined;
  kind: 'service' | 'product' | undefined;
  priceMaxBaht: number | undefined;
  onToggleCategory: (id: string) => void;
  onSelectAll: () => void;
  onClear: () => void;
  onRadius: (m: number) => void;
  onAvailableNow: (v: boolean) => void;
  onVerifiedOnly: (v: boolean) => void;
  onSort: (s: SortKey) => void;
  onMinRating: (r: number | undefined) => void;
  onKind: (k: 'service' | 'product' | undefined) => void;
  onPriceMax: (baht: number | undefined) => void;
  onResetFilters: () => void;
  onClose: () => void;
};

const SORTS: ReadonlyArray<{ key: SortKey; label: TranslationKey }> = [
  { key: 'nearest', label: 'f.nearest' },
  { key: 'top_rated', label: 'f.topRated' },
  { key: 'lowest_price', label: 'f.lowestPrice' },
];

const Heading = ({ children }: { children: string }) => (
  <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption, fontWeight: '700', marginTop: spacing.lg }}>{children.toUpperCase()}</Text>
);

/** Slide toggles instead of check marks (project rule 4). Counts follow the radius and the other filters. */
export const FilterPanel = (p: Props) => {
  const t = useT();
  return (
  // A Modal is its own root: it needs its own provider, and its content must clear the status bar and notch itself.
  <SafeAreaProvider><SafeAreaView edges={['top', 'bottom']} style={{ flex: 1, backgroundColor: colors.background }}>
  <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.xs }} style={{ backgroundColor: colors.background }}>
    <Heading>{t('f.categories')}</Heading>
    <View style={{ flexDirection: 'row', gap: spacing.sm }}>
      <View style={{ flex: 1 }}><Button label={t('f.selectAll')} variant="secondary" onPress={p.onSelectAll} /></View>
      <View style={{ flex: 1 }}><Button label={t('f.clear')} variant="secondary" onPress={p.onClear} /></View>
    </View>
    {p.categories.map((c) => (
      <ToggleSwitch key={c.id} label={`${c.name} (${p.counts[c.id] ?? 0})`} value={p.selected.includes(c.id)} onValueChange={() => p.onToggleCategory(c.id)} />
    ))}

    <Heading>{t('f.radius')}</Heading>
    <StepSlider label={t('f.searchRadius')} steps={RADIUS_STEPS_M} value={p.radiusM} onValueChange={p.onRadius} formatValue={(m) => t('unit.km', { n: m / 1000 })} />

    <Heading>{t('f.show')}</Heading>
    <ToggleSwitch label={t('f.availableNow')} value={p.availableNow} onValueChange={p.onAvailableNow} />
    <ToggleSwitch label={t('f.verifiedOnly')} value={p.verifiedOnly} onValueChange={p.onVerifiedOnly} />

    <Heading>{t('f.type')}</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      <Button label={t('f.typeAll')} variant={p.kind === undefined ? 'primary' : 'secondary'} onPress={() => p.onKind(undefined)} />
      <Button label={t('f.typeServices')} variant={p.kind === 'service' ? 'primary' : 'secondary'} onPress={() => p.onKind('service')} />
      <Button label={t('f.typeProducts')} variant={p.kind === 'product' ? 'primary' : 'secondary'} onPress={() => p.onKind('product')} />
    </View>

    <Heading>{t('f.price')}</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      <Button label={t('f.any')} variant={p.priceMaxBaht === undefined ? 'primary' : 'secondary'} onPress={() => p.onPriceMax(undefined)} />
      {PRICE_STEPS_BAHT.map((b) => <Button key={b} label={t('f.priceUpTo', { n: b })} variant={p.priceMaxBaht === b ? 'primary' : 'secondary'} onPress={() => p.onPriceMax(b)} />)}
    </View>

    <Heading>{t('f.rating')}</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      <Button label={t('f.any')} variant={p.minRating === undefined ? 'primary' : 'secondary'} onPress={() => p.onMinRating(undefined)} />
      {RATING_STEPS.map((r) => <Button key={r} label={t('f.ratingAtLeast', { n: r })} variant={p.minRating === r ? 'primary' : 'secondary'} onPress={() => p.onMinRating(r)} />)}
    </View>
    <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('f.ratingHint')}</Text>

    <Heading>{t('f.sortBy')}</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      {SORTS.map((s) => (
        <Button key={s.key} label={t(s.label)} variant={s.key === p.sort ? 'primary' : 'secondary'} onPress={() => p.onSort(s.key)} />
      ))}
    </View>

    <View style={{ marginTop: spacing.xl, gap: spacing.sm }}>
      <Button label={t('f.resetFilters')} variant="secondary" onPress={p.onResetFilters} />
      <Button label={t('f.showResults')} onPress={p.onClose} />
    </View>
  </ScrollView>
  </SafeAreaView></SafeAreaProvider>
  );
};
