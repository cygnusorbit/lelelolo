"""Grab parity C2 and C3: the Search page (IMG_5761) with text search, and the Show on map sheet (IMG_5764).
Followed: MASTER_PLAN Interface rule (Layout follows Grab) and project rule 4 (selection is shown by a border, not a check mark). Names approved by the user on 2026-12-16:
Search, Services, Popular searches, Show on map, All vendors, Ordered before, Favourites (already in the table).
Also: one shared BottomSheet (packages/ui) used by the filters sheet and the Show on map sheet."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("189_search-and-map-sheet")

# ---------- discovery: text search and a vendor list ----------
S = "packages/discovery/src/search.ts"
p.replace_once(S, "  sort: SortKey;\n  now: { weekday: number; minutes: number };\n};",
"""  sort: SortKey;
  now: { weekday: number; minutes: number };
  /** Text typed in Search. A vendor matches when its name contains the text or its category is one of `categoryIds` (the categories whose name contains the text). */
  query?: { text: string; categoryIds: readonly string[] };
  /** Show on map: only these vendors (Favourites, Ordered before). Undefined means every vendor. */
  vendorIds?: readonly string[];
};

const normalizeText = (s: string): string => s.normalize('NFC').trim().toLowerCase();

/** Categories whose name contains the typed text. Empty text matches none (an empty search is no search). */
export const categoriesMatching = (categories: ReadonlyArray<{ id: string; name: string }>, text: string): string[] => {
  const t = normalizeText(text);
  return t === '' ? [] : categories.filter((c) => normalizeText(c.name).includes(t)).map((c) => c.id);
};

export const matchesQuery = (v: Pick<VendorListing, 'name' | 'categoryId'>, q: { text: string; categoryIds: readonly string[] }): boolean => {
  const t = normalizeText(q.text);
  return t === '' || normalizeText(v.name).includes(t) || q.categoryIds.includes(v.categoryId);
};""", done_if="export const categoriesMatching")
p.replace_once(S, "  if (!v.approved || !isVisibleOnMap(v.online, v.published)) return null;\n",
"  if (!v.approved || !isVisibleOnMap(v.online, v.published)) return null;\n  if (f.vendorIds && !f.vendorIds.includes(v.id)) return null;\n  if (f.query && !matchesQuery(v, f.query)) return null;\n", done_if="if (f.vendorIds && !f.vendorIds")
p.create("packages/discovery/src/query.test.ts", r"""import { describe, expect, it } from 'vitest';
import { categoriesMatching, categoryCounts, matchesQuery, searchVendors, type SearchFilters, type VendorListing } from './search';

const plumbing = 'cat-plumbing';
const clean = 'cat-clean';
const base = (o: Partial<VendorListing> & { id: string }): VendorListing => ({
  name: o.id, categoryId: plumbing, location: { lat: 13.75, lng: 100.5 }, online: true, published: true, approved: true, verified: false,
  ratingAverage: 4.5, reviewCount: 10, minPriceMinor: 30000, kinds: ['service'],
  schedule: [{ weekday: 1, start: '00:00', end: '23:59' }], ...o,
});
const filters = (o: Partial<SearchFilters> = {}): SearchFilters => ({
  center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort: 'nearest',
  now: { weekday: 1, minutes: 600 }, ...o,
});
const categories = [{ id: plumbing, name: 'Plumbing' }, { id: clean, name: 'Home cleaning' }, { id: 'cat-thai', name: 'ซ่อมแอร์' }];

describe('text search', () => {
  const vendors = [base({ id: 'Somchai Pipes' }), base({ id: 'Shiny', categoryId: clean }), base({ id: 'Air Man', categoryId: 'cat-thai' })];

  it('finds a vendor by part of its name, ignoring capitals and spaces around the text', () => {
    const r = searchVendors(vendors, filters({ query: { text: '  somchai ', categoryIds: [] } }));
    expect(r.map((v) => v.id)).toEqual(['Somchai Pipes']);
  });
  it('finds vendors by their category name', () => {
    const r = searchVendors(vendors, filters({ query: { text: 'clean', categoryIds: categoriesMatching(categories, 'clean') } }));
    expect(r.map((v) => v.id)).toEqual(['Shiny']);
  });
  it('works for Thai text', () => {
    const r = searchVendors(vendors, filters({ query: { text: 'แอร์', categoryIds: categoriesMatching(categories, 'แอร์') } }));
    expect(r.map((v) => v.id)).toEqual(['Air Man']);
  });
  it('empty text matches everything and matches no category', () => {
    expect(categoriesMatching(categories, '   ')).toEqual([]);
    expect(searchVendors(vendors, filters({ query: { text: ' ', categoryIds: [] } }))).toHaveLength(3);
  });
  it('nothing matches a word nobody has', () => {
    expect(searchVendors(vendors, filters({ query: { text: 'zzz', categoryIds: [] } }))).toEqual([]);
    expect(matchesQuery(vendors[0]!, { text: 'zzz', categoryIds: [] })).toBe(false);
  });
  it('category counts follow the text', () => {
    expect(categoryCounts(vendors, filters({ query: { text: 'clean', categoryIds: categoriesMatching(categories, 'clean') } }))).toEqual({ [clean]: 1 });
  });
});

describe('vendorIds (Show on map)', () => {
  const vendors = [base({ id: 'a' }), base({ id: 'b' }), base({ id: 'c' })];
  it('keeps only the listed vendors', () => {
    expect(searchVendors(vendors, filters({ vendorIds: ['b', 'c'] })).map((v) => v.id).sort()).toEqual(['b', 'c']);
  });
  it('an empty list shows nobody; undefined shows everybody', () => {
    expect(searchVendors(vendors, filters({ vendorIds: [] }))).toEqual([]);
    expect(searchVendors(vendors, filters())).toHaveLength(3);
  });
  it('still hides vendors that are offline, unapproved or unpublished', () => {
    expect(searchVendors([base({ id: 'a', online: false })], filters({ vendorIds: ['a'] }))).toEqual([]);
  });
});
""")

# ---------- hook ----------
L = "apps/customer/src/state/useLookAround.ts"
p.replace_once(L, "import { categoryCounts, searchVendors, toggleCategory,", "import { categoriesMatching, categoryCounts, searchVendors, toggleCategory,", done_if="import { categoriesMatching, categoryCounts")
p.replace_once(L, "/** `initialCategoryIds` pre-selects categories (a service tile on Home opens Look Around on that one category). */\nexport const useLookAround = (vendors: readonly VendorListing[], center: GeoPoint, initialCategoryIds: readonly string[] = []) => {",
"""export type LookAroundOptions = {
  /** Text typed in Search (route parameter q). Needs `categories` to match category names too. */
  query?: string;
  categories?: ReadonlyArray<{ id: string; name: string }>;
  /** Show on map: only these vendors. Keep the same array between renders. */
  vendorIds?: readonly string[];
};

/** `initialCategoryIds` pre-selects categories (a service tile on Home opens Look Around on that one category). */
export const useLookAround = (vendors: readonly VendorListing[], center: GeoPoint, initialCategoryIds: readonly string[] = [], options: LookAroundOptions = {}) => {
  const { query, categories, vendorIds } = options;""", done_if="export type LookAroundOptions")
p.replace_once(L, "    () => ({ center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxMinor: priceMaxBaht === undefined ? undefined : priceMaxBaht * 100, sort, now: nowParts() }),\n    [center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxBaht, sort],",
"""    () => ({
      center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxMinor: priceMaxBaht === undefined ? undefined : priceMaxBaht * 100, sort, now: nowParts(),
      query: query && query.trim() !== '' ? { text: query, categoryIds: categoriesMatching(categories ?? [], query) } : undefined,
      vendorIds,
    }),
    [center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxBaht, sort, query, categories, vendorIds],""", done_if="categoriesMatching(categories ?? [], query)")

# ---------- shared BottomSheet ----------
p.create("packages/ui/src/BottomSheet.tsx", r"""import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { colors, radius, spacing, nativeText } from '@lelelolo/tokens';

const SCRIM_OPACITY = 0.4;

/**
 * The inside of a bottom sheet (Grab: rounded top corners, a bold title, a dark area above). Put it inside a transparent, sliding Modal.
 * Tapping the dark area calls `onClose`. Without `height` the sheet is as tall as its content.
 */
export const BottomSheet = ({ title, closeLabel, onClose, height, children }: { title: string; closeLabel: string; onClose: () => void; height?: `${number}%`; children: ReactNode }) => (
  // A Modal is its own root: it needs its own provider, and the sheet must clear the home bar itself.
  <SafeAreaProvider>
    <View style={{ flex: 1, justifyContent: 'flex-end' }}>
      <Pressable accessibilityRole="button" accessibilityLabel={closeLabel} onPress={onClose} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, backgroundColor: colors.text, opacity: SCRIM_OPACITY }} />
      <SafeAreaView edges={['bottom']} style={{ height, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, overflow: 'hidden' }}>
        <Text accessibilityRole="header" style={{ ...nativeText.h1, paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.md }}>{title}</Text>
        {children}
      </SafeAreaView>
    </View>
  </SafeAreaProvider>
);
""")
p.replace_once("packages/ui/src/index.ts", "export * from './Card';\n", "export * from './BottomSheet';\nexport * from './Card';\n", done_if="export * from './BottomSheet';")

# FilterPanel uses it
F = "apps/customer/src/components/FilterPanel.tsx"
p.replace_once(F, "import { Pressable, ScrollView, Text, View } from 'react-native';\nimport { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';\n", "import { Pressable, ScrollView, Text, View } from 'react-native';\n", done_if="import { Pressable, ScrollView, Text, View } from 'react-native';\nimport { useT")
p.replace_once(F, "import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';\nimport { Button, Chip, StepSlider, ToggleSwitch } from '@lelelolo/ui';", "import { colors, sizes, spacing, nativeText } from '@lelelolo/tokens';\nimport { BottomSheet, Button, Chip, StepSlider, ToggleSwitch } from '@lelelolo/ui';", done_if="import { BottomSheet, Button, Chip")
p.replace_once(F, "const GROUP_COLUMN_WIDTH = '32%';\nconst SCRIM_OPACITY = 0.4;\n", "const GROUP_COLUMN_WIDTH = '32%';\n", done_if="const GROUP_COLUMN_WIDTH = '32%';\n\nconst Chips")
p.replace_once(F, """    // A Modal is its own root: it needs its own provider, and the sheet must clear the home bar itself.
    <SafeAreaProvider>
      <View style={{ flex: 1, justifyContent: 'flex-end' }}>
        <Pressable accessibilityRole="button" accessibilityLabel={t('f.showResults')} onPress={p.onClose} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, backgroundColor: colors.text, opacity: SCRIM_OPACITY }} />
        <SafeAreaView edges={['bottom']} style={{ height: SHEET_HEIGHT, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, overflow: 'hidden' }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h1, paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.md }}>{t('v.filters')}</Text>
          <View style={{ flex: 1, flexDirection: 'row', borderTopWidth""", """    <BottomSheet title={t('v.filters')} closeLabel={t('f.showResults')} onClose={p.onClose} height={SHEET_HEIGHT}>
          <View style={{ flex: 1, flexDirection: 'row', borderTopWidth""", done_if="<BottomSheet title={t('v.filters')}")
p.replace_once(F, """          </View>
        </SafeAreaView>
      </View>
    </SafeAreaProvider>
  );
};""", """          </View>
    </BottomSheet>
  );
};""", done_if="          </View>\n    </BottomSheet>")

# ---------- ServiceTile width ----------
H = "packages/ui/src/HomeViews.tsx"
p.replace_once(H, "export const ServiceTile = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (\n  <Pressable accessibilityRole=\"button\" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: `${100 / TILES_PER_ROW}%`,",
               "export const ServiceTile = ({ icon, label, onPress, width }: { icon: IconName; label: string; onPress: () => void; width?: number }) => (\n  <Pressable accessibilityRole=\"button\" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: width ?? `${100 / TILES_PER_ROW}%`,", done_if="onPress, width }: { icon: IconName")

# ---------- Show on map: scope hook, sheet, switch ----------
p.create("apps/customer/src/state/useMapScope.ts", r"""import { useEffect, useMemo, useState } from 'react';
import { useApis, useAuth, useOrders } from './session';

/** Which vendors Look Around shows: every vendor, the ones the person follows (Favourites) or the ones they ordered from before. */
export type MapScope = 'all' | 'favourites' | 'ordered';

const NONE: readonly string[] = [];

/** The vendor ids for a scope, or undefined for every vendor. Favourites and orders are read when the scope is picked; until they arrive the list is empty. */
export const useMapScope = (scope: MapScope): readonly string[] | undefined => {
  const apis = useApis();
  const { status } = useAuth();
  const { orders, reload } = useOrders();
  const [favourites, setFavourites] = useState<readonly string[] | null>(null);
  useEffect(() => {
    if (scope !== 'favourites' || !apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.shopFront.listFavourites().then((r) => { if (alive && r.ok) setFavourites(r.data.map((f) => f.vendorId)); });
    return () => { alive = false; };
  }, [scope, apis, status]);
  useEffect(() => { if (scope === 'ordered' && status === 'signed_in') void reload(); }, [scope, status, reload]);
  return useMemo(() => {
    if (scope === 'all') return undefined;
    if (scope === 'favourites') return favourites ?? NONE;
    return orders ? Array.from(new Set(orders.map((o) => o.vendorId))) : NONE;
  }, [scope, favourites, orders]);
};
""")
p.create("apps/customer/src/components/ShowOnMapSheet.tsx", r"""import { Pressable, Text, View } from 'react-native';
import { useT, type TranslationKey } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, BottomSheet, type IconName } from '@lelelolo/ui';
import type { MapScope } from '../state/useMapScope';

const OPTIONS: ReadonlyArray<{ key: MapScope; icon: IconName; title: TranslationKey; help: TranslationKey }> = [
  { key: 'all', icon: 'layers', title: 'm.all', help: 'm.allHelp' },
  { key: 'favourites', icon: 'heart-outline', title: 'fav.title', help: 'm.favouritesHelp' },
  { key: 'ordered', icon: 'receipt-outline', title: 'm.ordered', help: 'm.orderedHelp' },
];

/** The words for a scope, for the button that opens the sheet. */
export const scopeTitleKey = (scope: MapScope): TranslationKey => OPTIONS.find((o) => o.key === scope)?.title ?? 'm.all';

/** Show on map (Grab IMG_5764): three cards, the picked one has a thick brand border. Inside a transparent, sliding Modal. */
export const ShowOnMapSheet = ({ scope, onPick, onClose }: { scope: MapScope; onPick: (s: MapScope) => void; onClose: () => void }) => {
  const t = useT();
  return (
    <BottomSheet title={t('m.title')} closeLabel={t('common.cancel')} onClose={onClose}>
      <View style={{ padding: spacing.lg, gap: spacing.md }}>
        {OPTIONS.map((o) => {
          const picked = o.key === scope;
          return (
            <Pressable
              key={o.key}
              accessibilityRole="button"
              accessibilityLabel={`${t(o.title)}, ${t(o.help)}`}
              accessibilityState={{ selected: picked }}
              onPress={() => onPick(o.key)}
              style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.lg, borderRadius: radius.lg, borderWidth: picked ? sizes.borderThick : sizes.borderThin, borderColor: picked ? colors.primaryInk : colors.border, backgroundColor: colors.background, opacity: pressed ? 0.85 : 1 })}
            >
              <AppIcon name={o.icon} size={sizes.tileIcon} color={picked ? colors.primaryInk : colors.text} />
              <View style={{ flex: 1, gap: spacing.xs }}>
                <Text style={{ ...nativeText.h3 }}>{t(o.title)}</Text>
                <Text style={{ ...nativeText.bodyMuted }}>{t(o.help)}</Text>
              </View>
            </Pressable>
          );
        })}
      </View>
    </BottomSheet>
  );
};
""")
V = "apps/customer/src/components/ViewSwitch.tsx"
p.replace_once(V, "export const ViewSwitch = ({ mode, onChange, onOpenFilters }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void }) => {",
               "export const ViewSwitch = ({ mode, onChange, onOpenFilters, scopeLabel, onOpenScope }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void; scopeLabel: string; onOpenScope: () => void }) => {", done_if="scopeLabel, onOpenScope }")
p.replace_once(V, "    <View style={{ flex: 1 }}><Button label={t('v.filters')} variant=\"secondary\" onPress={onOpenFilters} /></View>\n",
               "    <View style={{ flex: 1 }}><Button label={t('v.filters')} variant=\"secondary\" onPress={onOpenFilters} /></View>\n    <View style={{ flex: 1 }}><Button label={scopeLabel} variant=\"secondary\" onPress={onOpenScope} /></View>\n", done_if="onPress={onOpenScope}")

# ---------- Look Around screen ----------
A = "apps/customer/app/look-around.tsx"
p.replace_once(A, "import { Screen } from '@lelelolo/ui';", "import { Chip, Screen } from '@lelelolo/ui';", done_if="import { Chip, Screen }")
p.replace_once(A, "import { useSearchCenter } from '../src/state/useSearchCenter';\nimport { FilterPanel } from '../src/components/FilterPanel';",
               "import { useMapScope, type MapScope } from '../src/state/useMapScope';\nimport { useSearchCenter } from '../src/state/useSearchCenter';\nimport { FilterPanel } from '../src/components/FilterPanel';\nimport { ShowOnMapSheet, scopeTitleKey } from '../src/components/ShowOnMapSheet';", done_if="import { ShowOnMapSheet, scopeTitleKey }")
p.replace_once(A, "  const { category } = useLocalSearchParams<{ category?: string }>();\n  const la = useLookAround(vendors, center, category ? [category] : []);\n  const router = useRouter();\n  const { status } = useAuth();\n  const apis = useApis();\n  const [filtersOpen, setFiltersOpen] = useState(false);",
"""  const { category, q } = useLocalSearchParams<{ category?: string; q?: string }>();
  const router = useRouter();
  const { status } = useAuth();
  const apis = useApis();
  const [scope, setScope] = useState<MapScope>('all');
  const la = useLookAround(vendors, center, category ? [category] : [], { query: q, categories, vendorIds: useMapScope(scope) });
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [scopeOpen, setScopeOpen] = useState(false);
  // Favourites and Ordered before need a signed-in person; a guest is sent to Sign in instead.
  const pickScope = (s: MapScope) => {
    if (s !== 'all' && status !== 'signed_in') { setScopeOpen(false); router.push('/sign-in'); return; }
    setScope(s);
    setScopeOpen(false);
  };""", done_if="const pickScope = (s: MapScope)")
p.replace_once(A, "      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} />\n",
               "      <ViewSwitch mode={mode} onChange={setMode} onOpenFilters={() => setFiltersOpen(true)} scopeLabel={t(scopeTitleKey(scope))} onOpenScope={() => setScopeOpen(true)} />\n      {q ? <Chip label={q} selected onPress={() => router.setParams({ q: undefined })} /> : null}\n", done_if="onOpenScope={() => setScopeOpen(true)}")
p.replace_once(A, "      <Modal visible={filtersOpen} transparent animationType=\"slide\" onRequestClose={() => setFiltersOpen(false)}>",
               "      <Modal visible={scopeOpen} transparent animationType=\"slide\" onRequestClose={() => setScopeOpen(false)}>\n        <ShowOnMapSheet scope={scope} onPick={pickScope} onClose={() => setScopeOpen(false)} />\n      </Modal>\n      <Modal visible={filtersOpen} transparent animationType=\"slide\" onRequestClose={() => setFiltersOpen(false)}>", done_if="<Modal visible={scopeOpen}")

# ---------- Search screen ----------
p.create("apps/customer/app/search.tsx", r"""import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, Chip, Screen, ServiceTile } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { categoryIcon } from '../src/home/categoryIcon';
import { useLookAround } from '../src/state/useLookAround';
import { useSearchCenter } from '../src/state/useSearchCenter';

const POPULAR_COUNT = 6;
const SERVICE_WIDTH = sizes.tile + spacing.xl;

/**
 * Search (Grab IMG_5761): back arrow and a grey search field, the services as a sideways row, and Popular searches as chips.
 * Typing and pressing search opens Look Around on the vendors whose name or service matches. Popular searches are the services with the most vendors near the person.
 */
export default function Search() {
  const t = useT();
  const router = useRouter();
  const { categories, vendors } = useCatalog();
  const { center } = useSearchCenter();
  const { counts } = useLookAround(vendors, center);
  const [text, setText] = useState('');
  const popular = useMemo(
    () => categories.filter((c) => (counts[c.id] ?? 0) > 0).sort((a, b) => (counts[b.id] ?? 0) - (counts[a.id] ?? 0)).slice(0, POPULAR_COUNT),
    [categories, counts],
  );
  const submit = () => {
    const q = text.trim();
    if (q !== '') router.push({ pathname: '/look-around', params: { q } });
  };
  return (
    <Screen safeTop scroll>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
        <Pressable accessibilityRole="button" accessibilityLabel={t('common.goBack')} onPress={() => router.back()} hitSlop={spacing.md}>
          <AppIcon name="arrow-back" size={sizes.tileIcon} />
        </Pressable>
        <View style={{ flex: 1, minHeight: sizes.searchBar, borderRadius: radius.md, backgroundColor: colors.surface, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.md }}>
          <AppIcon name="search" color={colors.textMuted} />
          <TextInput
            accessibilityLabel={t('home.search')}
            autoFocus
            returnKeyType="search"
            value={text}
            onChangeText={setText}
            onSubmitEditing={submit}
            placeholder={t('home.search')}
            placeholderTextColor={colors.textMuted}
            style={{ flex: 1, ...nativeText.body, paddingVertical: spacing.sm }}
          />
        </View>
      </View>
      {categories.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('search.services')}</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
            {categories.map((c) => (
              <ServiceTile key={c.id} width={SERVICE_WIDTH} icon={categoryIcon(c.name, c.icon)} label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
            ))}
          </ScrollView>
        </View>
      ) : null}
      {popular.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('search.popular')}</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {popular.map((c) => <Chip key={c.id} label={c.name} selected={false} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />)}
          </View>
        </View>
      ) : null}
    </Screen>
  );
}
""")
p.replace_once("apps/customer/app/_layout.tsx", "        <Stack.Screen name=\"look-around\" options={{ title: t('c.home.title') }} />\n",
               "        <Stack.Screen name=\"look-around\" options={{ title: t('c.home.title') }} />\n        <Stack.Screen name=\"search\" options={{ headerShown: false }} />\n", done_if="<Stack.Screen name=\"search\"")
p.replace_once("apps/customer/app/(tabs)/index.tsx", "<SearchBar placeholder={t('home.search')} onPress={() => router.push('/look-around')} />", "<SearchBar placeholder={t('home.search')} onPress={() => router.push('/search')} />", done_if="router.push('/search')")

# ---------- words ----------
EN = "packages/i18n/src/messages/en.ts"
TH = "packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'home.notify.action': 'Turn on',\n", "  'home.notify.action': 'Turn on',\n  'search.services': 'Services',\n  'search.popular': 'Popular searches',\n  'm.title': 'Show on map',\n  'm.all': 'All vendors',\n  'm.allHelp': 'Every vendor that matches your filters',\n  'm.favouritesHelp': 'Vendors you follow',\n  'm.ordered': 'Ordered before',\n  'm.orderedHelp': 'Vendors you have ordered from',\n", done_if="'search.services'")
p.replace_once(TH, "  'home.notify.action': 'เปิด',\n", "  'home.notify.action': 'เปิด',\n  'search.services': 'บริการ',\n  'search.popular': 'การค้นหายอดนิยม',\n  'm.title': 'แสดงบนแผนที่',\n  'm.all': 'ผู้ให้บริการทั้งหมด',\n  'm.allHelp': 'ผู้ให้บริการทั้งหมดที่ตรงกับตัวกรองของคุณ',\n  'm.favouritesHelp': 'ผู้ให้บริการที่คุณติดตาม',\n  'm.ordered': 'เคยสั่งแล้ว',\n  'm.orderedHelp': 'ผู้ให้บริการที่คุณเคยสั่งซื้อ',\n", done_if="'search.services'")
p.apply()
