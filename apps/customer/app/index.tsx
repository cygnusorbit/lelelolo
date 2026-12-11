import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'expo-router';
import { Modal, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button, Screen } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { useApis, useAuth } from '../src/state/session';
import { useLookAround } from '../src/state/useLookAround';
import { useRememberedView } from '../src/state/useRememberedView';
import { useSearchCenter } from '../src/state/useSearchCenter';
import { FilterPanel } from '../src/components/FilterPanel';
import { VendorCard } from '../src/components/VendorCard';
import { VendorGrid } from '../src/components/VendorGrid';
import { MapBoundary } from '../src/components/MapBoundary';
import { VendorMap } from '../src/components/VendorMap';
import { ViewSwitch } from '../src/components/ViewSwitch';

export default function LookAround() {
  const t = useT();
  const [mode, setMode] = useRememberedView();
  const { center, source } = useSearchCenter();
  const { vendors, categories, source: catalogSource } = useCatalog();
  const la = useLookAround(vendors, center);
  const router = useRouter();
  const { status } = useAuth();
  const apis = useApis();
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const selected = la.results.find((r) => r.id === selectedId) ?? null;
  const [chatError, setChatError] = useState<string | null>(null);
  // Someone looked at exactly one kind of service and nobody offers it: remember the kind (no person, no place) so the team can recruit.
  const loggedGap = useRef<string | null>(null);
  const gapCategory = la.results.length === 0 && la.filters.categoryIds.length === 1 ? (la.filters.categoryIds[0] ?? null) : null;
  useEffect(() => {
    if (!apis || status !== 'signed_in' || catalogSource !== 'live' || gapCategory === null || loggedGap.current === gapCategory) return;
    loggedGap.current = gapCategory;
    void apis.rewards.logUnmetDemand(gapCategory, null);
  }, [apis, status, catalogSource, gapCategory]);
  const goOrder = (id: string) => {
    if (status !== 'signed_in') { router.push('/sign-in'); return; }
    const name = la.results.find((r) => r.id === id)?.name;
    router.push({ pathname: '/order/[vendorId]', params: { vendorId: id, ...(name ? { name } : {}) } });
  };
  const goChat = async (id: string) => {
    setChatError(null);
    if (status !== 'signed_in' || !apis) { router.push('/sign-in'); return; }
    const r = await apis.chat.openConversation(id);
    if (r.ok) router.push({ pathname: '/chat/[id]', params: { id: r.data } });
    else setChatError(r.message);
  };

  return (
    <Screen title={t('c.home.title')} safeTop>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>
        {t('c.home.beta', { source: catalogSource === 'live' ? t('c.home.live') : t('c.home.sample'), denied: source === 'denied' ? t('c.home.locOff') : '', n: la.results.length })}
      </Text>
      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />
      <Button label={t('c.home.requestNow')} onPress={() => router.push(status === 'signed_in' ? '/request/new' : '/sign-in')} />
      <Button label={status === 'signed_in' ? t('c.home.myOrders') : t('common.signIn')} variant="secondary" onPress={() => router.push(status === 'signed_in' ? '/orders' : '/sign-in')} />
      {chatError ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{chatError}</Text> : null}
      <View style={{ flex: 1, marginHorizontal: -spacing.lg }}>
        {mode === 'map' ? (
          <MapBoundary onUseGrid={() => setMode('grid')}>
            <VendorMap center={center} results={la.results} categories={categories} selectedId={selectedId} onSelect={setSelectedId} onBoundsChange={la.setBounds} />
          </MapBoundary>
        ) : (
          <VendorGrid results={la.results} categories={categories} onOrder={goOrder} onChat={(id) => { void goChat(id); }} />
        )}
        {mode === 'map' && selected ? (
          <View style={{ position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg }}>
            <VendorCard vendor={selected} categoryName={categories.find((c) => c.id === selected.categoryId)?.name ?? ''} onOrder={() => goOrder(selected.id)} onChat={() => { void goChat(selected.id); }} />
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
