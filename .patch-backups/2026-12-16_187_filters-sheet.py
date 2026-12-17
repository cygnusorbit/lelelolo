"""Grab parity C1 (Grab IMG_5762, IMG_5763): the Look Around filters open as a bottom sheet with a list of groups on the left and the choices of the picked group on the right,
the picked group marked with a soft brand background and a bar. Same filters, same controls (slide toggles, chips, slider), same wording as before; only the layout changes.
Followed: MASTER_PLAN Interface rule (Layout follows Grab) and project rule 4 (slide toggles, so Grab's round radio buttons are NOT copied)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

NEW = r'''import { useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { useT, type TranslationKey } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { Button, Chip, StepSlider, ToggleSwitch } from '@lelelolo/ui';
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

type GroupKey = 'categories' | 'radius' | 'show' | 'type' | 'price' | 'rating' | 'sort';
const GROUPS: ReadonlyArray<{ key: GroupKey; label: TranslationKey }> = [
  { key: 'categories', label: 'f.categories' },
  { key: 'radius', label: 'f.radius' },
  { key: 'show', label: 'f.show' },
  { key: 'type', label: 'f.type' },
  { key: 'price', label: 'f.price' },
  { key: 'rating', label: 'f.rating' },
  { key: 'sort', label: 'f.sortBy' },
];

const SHEET_HEIGHT = '85%';
const GROUP_COLUMN_WIDTH = '32%';
const SCRIM_OPACITY = 0.4;

const Chips = ({ children }: { children: React.ReactNode }) => <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>{children}</View>;

/** One group in the list on the left. The picked one has a soft brand background and a bar on its right edge, like Grab. */
const GroupTab = ({ label, picked, onPress }: { label: string; picked: boolean; onPress: () => void }) => (
  <Pressable
    accessibilityRole="tab"
    accessibilityState={{ selected: picked }}
    onPress={onPress}
    style={{ minHeight: sizes.listRow, justifyContent: 'center', paddingLeft: spacing.lg, paddingRight: spacing.sm, backgroundColor: picked ? colors.primarySoft : colors.background, borderRightWidth: picked ? spacing.xs : 0, borderRightColor: colors.primaryInk }}
  >
    <Text style={{ ...(picked ? nativeText.h3 : nativeText.row), color: picked ? colors.primaryInk : colors.text }}>{label}</Text>
  </Pressable>
);

/** The filters as a bottom sheet (Grab "All filters"): groups on the left, the picked group's choices on the right. Slide toggles instead of check marks (project rule 4). Counts follow the radius and the other filters. */
export const FilterPanel = (p: Props) => {
  const t = useT();
  const [group, setGroup] = useState<GroupKey>('categories');
  return (
    // A Modal is its own root: it needs its own provider, and the sheet must clear the home bar itself.
    <SafeAreaProvider>
      <View style={{ flex: 1, justifyContent: 'flex-end' }}>
        <Pressable accessibilityRole="button" accessibilityLabel={t('f.showResults')} onPress={p.onClose} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, backgroundColor: colors.text, opacity: SCRIM_OPACITY }} />
        <SafeAreaView edges={['bottom']} style={{ height: SHEET_HEIGHT, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, overflow: 'hidden' }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h1, paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.md }}>{t('v.filters')}</Text>
          <View style={{ flex: 1, flexDirection: 'row', borderTopWidth: sizes.borderThin, borderTopColor: colors.border }}>
            <ScrollView style={{ width: GROUP_COLUMN_WIDTH, flexGrow: 0, borderRightWidth: sizes.borderThin, borderRightColor: colors.border }} accessibilityRole="tablist">
              {GROUPS.map((g) => <GroupTab key={g.key} label={t(g.label)} picked={g.key === group} onPress={() => setGroup(g.key)} />)}
            </ScrollView>
            <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}>
              {group === 'categories' ? (
                <>
                  <View style={{ flexDirection: 'row', gap: spacing.sm }}>
                    <View style={{ flex: 1 }}><Button label={t('f.selectAll')} variant="secondary" size="small" onPress={p.onSelectAll} /></View>
                    <View style={{ flex: 1 }}><Button label={t('f.clear')} variant="secondary" size="small" onPress={p.onClear} /></View>
                  </View>
                  {p.categories.map((c) => (
                    <ToggleSwitch key={c.id} label={`${c.name} (${p.counts[c.id] ?? 0})`} value={p.selected.includes(c.id)} onValueChange={() => p.onToggleCategory(c.id)} />
                  ))}
                </>
              ) : null}
              {group === 'radius' ? (
                <StepSlider label={t('f.searchRadius')} steps={RADIUS_STEPS_M} value={p.radiusM} onValueChange={p.onRadius} formatValue={(m) => t('unit.km', { n: m / 1000 })} />
              ) : null}
              {group === 'show' ? (
                <>
                  <ToggleSwitch label={t('f.availableNow')} value={p.availableNow} onValueChange={p.onAvailableNow} />
                  <ToggleSwitch label={t('f.verifiedOnly')} value={p.verifiedOnly} onValueChange={p.onVerifiedOnly} />
                </>
              ) : null}
              {group === 'type' ? (
                <Chips>
                  <Chip label={t('f.typeAll')} selected={p.kind === undefined} onPress={() => p.onKind(undefined)} />
                  <Chip label={t('f.typeServices')} selected={p.kind === 'service'} onPress={() => p.onKind('service')} />
                  <Chip label={t('f.typeProducts')} selected={p.kind === 'product'} onPress={() => p.onKind('product')} />
                </Chips>
              ) : null}
              {group === 'price' ? (
                <Chips>
                  <Chip label={t('f.any')} selected={p.priceMaxBaht === undefined} onPress={() => p.onPriceMax(undefined)} />
                  {PRICE_STEPS_BAHT.map((b) => <Chip key={b} label={t('f.priceUpTo', { n: b })} selected={p.priceMaxBaht === b} onPress={() => p.onPriceMax(b)} />)}
                </Chips>
              ) : null}
              {group === 'rating' ? (
                <>
                  <Chips>
                    <Chip label={t('f.any')} selected={p.minRating === undefined} onPress={() => p.onMinRating(undefined)} />
                    {RATING_STEPS.map((r) => <Chip key={r} label={t('f.ratingAtLeast', { n: r })} selected={p.minRating === r} onPress={() => p.onMinRating(r)} />)}
                  </Chips>
                  <Text style={{ ...nativeText.caption }}>{t('f.ratingHint')}</Text>
                </>
              ) : null}
              {group === 'sort' ? (
                <Chips>
                  {SORTS.map((s) => <Chip key={s.key} label={t(s.label)} selected={s.key === p.sort} onPress={() => p.onSort(s.key)} />)}
                </Chips>
              ) : null}
            </ScrollView>
          </View>
          <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, borderTopWidth: sizes.borderThin, borderTopColor: colors.border }}>
            <View style={{ flex: 1 }}><Button label={t('f.resetFilters')} variant="secondary" onPress={p.onResetFilters} /></View>
            <View style={{ flex: 1 }}><Button label={t('f.showResults')} onPress={p.onClose} /></View>
          </View>
        </SafeAreaView>
      </View>
    </SafeAreaProvider>
  );
};
'''
p = Patch("187_filters-sheet")
p.rewrite("apps/customer/src/components/FilterPanel.tsx", NEW, "392e337a8fecf93c0164abdb687f80ce40cbfcb8", done_if="const GROUP_COLUMN_WIDTH")
p.replace_once("apps/customer/app/look-around.tsx", "<Modal visible={filtersOpen} animationType=\"slide\" onRequestClose", "<Modal visible={filtersOpen} transparent animationType=\"slide\" onRequestClose", done_if="visible={filtersOpen} transparent")
p.apply()
