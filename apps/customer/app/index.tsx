import { useState } from 'react';
import { Modal, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Screen } from '@lelelolo/ui';
import { categories, seedVendors } from '../src/data/seed';
import { useLookAround } from '../src/state/useLookAround';
import { useRememberedView } from '../src/state/useRememberedView';
import { useSearchCenter } from '../src/state/useSearchCenter';
import { FilterPanel } from '../src/components/FilterPanel';
import { VendorCard } from '../src/components/VendorCard';
import { VendorGrid } from '../src/components/VendorGrid';
import { VendorMap } from '../src/components/VendorMap';
import { ViewSwitch } from '../src/components/ViewSwitch';

export default function LookAround() {
  const [mode, setMode] = useRememberedView();
  const { center, source } = useSearchCenter();
  const la = useLookAround(seedVendors, center);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const selected = la.results.find((r) => r.id === selectedId) ?? null;
  const noop = () => { /* Order and Chat arrive in Phase 4 */ };

  return (
    <Screen title="Look Around">
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
        Beta · sample providers{source === 'denied' ? ' · location off, showing central Bangkok' : ''} · {la.results.length} nearby
      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <View style={{ flex: 1, marginHorizontal: -spacing.lg }}>
        {mode === 'map' ? (
          <VendorMap center={center} results={la.results} categories={categories} selectedId={selectedId} onSelect={setSelectedId} onBoundsChange={la.setBounds} />
        ) : (
          <VendorGrid results={la.results} categories={categories} onOrder={noop} onChat={noop} />
        )}
        {mode === 'map' && selected ? (
          <View style={{ position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg }}>
            <VendorCard vendor={selected} categoryName={categories.find((c) => c.id === selected.categoryId)?.name ?? ''} onOrder={noop} onChat={noop} />
          </View>
        ) : null}
      </View>
      <Modal visible={filtersOpen} animationType="slide" onRequestClose={() => setFiltersOpen(false)}>
        <FilterPanel
          categories={categories} counts={la.counts} selected={la.filters.categoryIds} radiusM={la.filters.radiusM}
          availableNow={la.filters.availableNow} verifiedOnly={la.filters.verifiedOnly} sort={la.filters.sort}
          onToggleCategory={la.toggle} onSelectAll={() => la.selectAll(categories.map((c) => c.id))} onClear={la.clear}
          onRadius={la.setRadiusM} onAvailableNow={la.setAvailableNow} onVerifiedOnly={la.setVerifiedOnly} onSort={la.setSort}
          onClose={() => setFiltersOpen(false)}
        />
      </Modal>
    </Screen>
  );
}
