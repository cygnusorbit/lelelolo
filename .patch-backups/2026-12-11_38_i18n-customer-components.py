"""Phase 7c step 2: the customer Look Around components (filters, view switch, cards, grid, map) speak Thai or English.
The card's own copy of formatDistance is replaced by the shared one in @lelelolo/types (project rule 16: reuse, no duplicates).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_38_i18n-customer-components.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-customer-components")
C = "apps/customer/src/components/"
for k, en, th in [
 ("f.categories", "Categories", "หมวดหมู่"), ("f.selectAll", "Select all", "เลือกทั้งหมด"), ("f.clear", "Clear", "ล้าง"),
 ("f.radius", "Radius", "ระยะทาง"), ("f.searchRadius", "Search radius", "ระยะค้นหา"), ("f.show", "Show", "แสดง"),
 ("f.availableNow", "Available now", "พร้อมให้บริการตอนนี้"), ("f.verifiedOnly", "Verified only", "เฉพาะที่ยืนยันแล้ว"),
 ("f.sortBy", "Sort by", "เรียงตาม"), ("f.nearest", "Nearest", "ใกล้ที่สุด"), ("f.topRated", "Top rated", "คะแนนสูงสุด"), ("f.lowestPrice", "Lowest price", "ราคาต่ำสุด"),
 ("f.showResults", "Show results", "แสดงผลลัพธ์"),
 ("v.showGrid", "Show grid", "แสดงแบบรายการ"), ("v.showMap", "Show map", "แสดงแผนที่"), ("v.filters", "Filters", "ตัวกรอง"),
 ("v.mapFailed", "The map could not open on this device.", "เปิดแผนที่บนอุปกรณ์นี้ไม่ได้"), ("v.gridInstead", "Show grid instead", "แสดงแบบรายการแทน"),
 ("v.nobody", "No one is available nearby with these filters. Try a wider radius.", "ไม่มีผู้ให้บริการใกล้เคียงตามตัวกรองนี้ ลองขยายระยะทาง"),
 ("v.verified", " · Verified", " · ยืนยันแล้ว"), ("v.new", "New", "ใหม่"), ("v.askPrice", "Ask for price", "สอบถามราคา"), ("v.fromPrice", "from ฿{{n}}", "เริ่มต้น ฿{{n}}"),
 ("v.order", "Order", "สั่งบริการ"), ("v.chat", "Chat", "แชต"), ("v.searchArea", "Search this area", "ค้นหาในบริเวณนี้"),
]:
    p.add(k, en, th)

f = C + "FilterPanel.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "const SORTS: ReadonlyArray<{ key: SortKey; label: string }> = [\n  { key: 'nearest', label: 'Nearest' },\n  { key: 'top_rated', label: 'Top rated' },\n  { key: 'lowest_price', label: 'Lowest price' },\n];",
  "const SORTS: ReadonlyArray<{ key: SortKey; label: TranslationKey }> = [\n  { key: 'nearest', label: 'f.nearest' },\n  { key: 'top_rated', label: 'f.topRated' },\n  { key: 'lowest_price', label: 'f.lowestPrice' },\n];")
p.replace_once(f, "import { useT } from '@lelelolo/i18n';", "import { useT, type TranslationKey } from '@lelelolo/i18n';")
p.replace_once(f, "export const FilterPanel = (p: Props) => (\n  <ScrollView", "export const FilterPanel = (p: Props) => {\n  const t = useT();\n  return (\n  <ScrollView")
p.replace_once(f, "    <Heading>Categories</Heading>", "    <Heading>{t('f.categories')}</Heading>")
p.replace_once(f, '<Button label="Select all"', "<Button label={t('f.selectAll')}")
p.replace_once(f, '<Button label="Clear"', "<Button label={t('f.clear')}")
p.replace_once(f, "    <Heading>Radius</Heading>", "    <Heading>{t('f.radius')}</Heading>")
p.replace_once(f, 'label="Search radius"', "label={t('f.searchRadius')}")
p.replace_once(f, "formatValue={(m) => `${m / 1000} km`}", "formatValue={(m) => t('unit.km', { n: m / 1000 })}")
p.replace_once(f, "    <Heading>Show</Heading>", "    <Heading>{t('f.show')}</Heading>")
p.replace_once(f, 'label="Available now"', "label={t('f.availableNow')}")
p.replace_once(f, 'label="Verified only"', "label={t('f.verifiedOnly')}")
p.replace_once(f, "    <Heading>Sort by</Heading>", "    <Heading>{t('f.sortBy')}</Heading>")
p.replace_once(f, "<Button key={s.key} label={s.label}", "<Button key={s.key} label={t(s.label)}")
p.replace_once(f, '<Button label="Show results"', "<Button label={t('f.showResults')}")
p.replace_once(f, "  </ScrollView>\n);\n", "  </ScrollView>\n  );\n};\n")

f = C + "ViewSwitch.tsx"
p.replace_once(f, "import { spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { spacing } from '@lelelolo/tokens';")
p.replace_once(f, "export const ViewSwitch = ({ mode, onChange, onOpenFilters }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void }) => (\n  <View",
  "export const ViewSwitch = ({ mode, onChange, onOpenFilters }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void }) => {\n  const t = useT();\n  return (\n  <View")
p.replace_once(f, "label={mode === 'map' ? 'Show grid' : 'Show map'}", "label={mode === 'map' ? t('v.showGrid') : t('v.showMap')}")
p.replace_once(f, '<Button label="Filters"', "<Button label={t('v.filters')}")
p.replace_once(f, "  </View>\n);\n", "  </View>\n  );\n};\n")

# MapBoundary is a class: it reads the active language with translate() at render; the home screen re-renders on a switch.
f = C + "MapBoundary.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, ">The map could not open on this device.</Text>", ">{translate('v.mapFailed')}</Text>")
p.replace_once(f, '<Button label="Show grid instead"', "<Button label={translate('v.gridInstead')}")

f = C + "VendorGrid.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, ">No one is available nearby with these filters. Try a wider radius.</Text>", ">{translate('v.nobody')}</Text>")

f = C + "VendorCard.tsx"
p.replace_once(f, "import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';\nimport { formatDistance } from '@lelelolo/types';")
p.replace_once(f, "export const formatDistance = (m: number): string => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);\n", "")
p.replace_once(f, "export const formatPrice = (minor: number | null): string => (minor === null ? 'Ask for price' : `from ฿${Math.round(minor / 100)}`);",
  "export const formatPrice = (minor: number | null): string => (minor === null ? translate('v.askPrice') : translate('v.fromPrice', { n: Math.round(minor / 100) }));")
p.replace_once(f, "{vendor.verified ? ' · Verified' : ''}", "{vendor.verified ? translate('v.verified') : ''}")
p.replace_once(f, "{rating === null ? 'New' : `★ ${rating} (${vendor.reviewCount})`}", "{rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`}")
p.replace_once(f, '<Button label="Order"', "<Button label={translate('v.order')}")
p.replace_once(f, '<Button label="Chat"', "<Button label={translate('v.chat')}")

f = C + "VendorMap.tsx"
p.replace_once(f, "import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, 'accessibilityLabel="Search this area"', "accessibilityLabel={translate('v.searchArea')}")
p.replace_once(f, ">Search this area</Text>", ">{translate('v.searchArea')}</Text>")
p.finish()
