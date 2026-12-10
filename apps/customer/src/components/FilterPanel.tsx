import { ScrollView, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button, ToggleSwitch } from '@lelelolo/ui';
import type { SortKey } from '@lelelolo/discovery';
import type { CategoryInfo } from '../data/seed';
import { RADIUS_STEPS_M } from '../state/useLookAround';

type Props = {
  categories: readonly CategoryInfo[];
  counts: Record<string, number>;
  selected: readonly string[];
  radiusM: number;
  availableNow: boolean;
  verifiedOnly: boolean;
  sort: SortKey;
  onToggleCategory: (id: string) => void;
  onSelectAll: () => void;
  onClear: () => void;
  onRadius: (m: number) => void;
  onAvailableNow: (v: boolean) => void;
  onVerifiedOnly: (v: boolean) => void;
  onSort: (s: SortKey) => void;
  onClose: () => void;
};

const SORTS: ReadonlyArray<{ key: SortKey; label: string }> = [
  { key: 'nearest', label: 'Nearest' },
  { key: 'top_rated', label: 'Top rated' },
  { key: 'lowest_price', label: 'Lowest price' },
];

const Heading = ({ children }: { children: string }) => (
  <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption, fontWeight: '700', marginTop: spacing.lg }}>{children.toUpperCase()}</Text>
);

/** Slide toggles instead of check marks (project rule 4). Counts follow the radius and the other filters. */
export const FilterPanel = (p: Props) => (
  <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.xs }} style={{ backgroundColor: colors.background }}>
    <Heading>Categories</Heading>
    <View style={{ flexDirection: 'row', gap: spacing.sm }}>
      <View style={{ flex: 1 }}><Button label="Select all" variant="secondary" onPress={p.onSelectAll} /></View>
      <View style={{ flex: 1 }}><Button label="Clear" variant="secondary" onPress={p.onClear} /></View>
    </View>
    {p.categories.map((c) => (
      <ToggleSwitch key={c.id} label={`${c.name} (${p.counts[c.id] ?? 0})`} value={p.selected.includes(c.id)} onValueChange={() => p.onToggleCategory(c.id)} />
    ))}

    <Heading>Radius</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      {RADIUS_STEPS_M.map((m) => (
        <Button key={m} label={`${m / 1000} km`} variant={m === p.radiusM ? 'primary' : 'secondary'} onPress={() => p.onRadius(m)} />
      ))}
    </View>

    <Heading>Show</Heading>
    <ToggleSwitch label="Available now" value={p.availableNow} onValueChange={p.onAvailableNow} />
    <ToggleSwitch label="Verified only" value={p.verifiedOnly} onValueChange={p.onVerifiedOnly} />

    <Heading>Sort by</Heading>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      {SORTS.map((s) => (
        <Button key={s.key} label={s.label} variant={s.key === p.sort ? 'primary' : 'secondary'} onPress={() => p.onSort(s.key)} />
      ))}
    </View>

    <View style={{ marginTop: spacing.xl }}><Button label="Show results" onPress={p.onClose} /></View>
  </ScrollView>
);
