"""Grab parity: chip row above the Look Around list/map (IMG_5776). Reuses the existing filters and their words. Followed: look-around.tsx filters, FilterPanel words."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

R = Path(os.environ['LELELOLO_ROOT'])
p = Patch("202_quick-chips")
p.create("apps/customer/src/components/QuickChips.tsx", r"""import { ScrollView } from 'react-native';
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
      <Chip label={t('f.topRated')} selected={sort === 'top_rated'} onPress={() => onSort(sort === 'top_rated' ? 'nearest' : 'top_rated')} />
      <Chip label={t('f.lowestPrice')} selected={sort === 'lowest_price'} onPress={() => onSort(sort === 'lowest_price' ? 'nearest' : 'lowest_price')} />
    </ScrollView>
  );
};
""")
L = "apps/customer/app/look-around.tsx"
p.replace_once(L, "import { FilterPanel } from '../src/components/FilterPanel';", "import { FilterPanel } from '../src/components/FilterPanel';\nimport { QuickChips } from '../src/components/QuickChips';", done_if="QuickChips }")
p.replace_once(L, "      {q ? <Chip label={q}", "      <QuickChips availableNow={la.filters.availableNow} verifiedOnly={la.filters.verifiedOnly} sort={la.filters.sort} onAvailableNow={la.setAvailableNow} onVerifiedOnly={la.setVerifiedOnly} onSort={la.setSort} />\n      {q ? <Chip label={q}", done_if="<QuickChips availableNow")
MP = "docs/MASTER_PLAN.md"
p.replace_once(MP, "Not built: the chip row above the Look Around list, offer tags,", "Look Around has a sideways chip row (Available now, Verified only, Top rated, Lowest price) that switches the same filters as the Filters sheet. Not built: offer tags,", done_if="sideways chip row (Available now")
p.replace_once("docs/STATUS.md", "the chip row above the Look Around list, offer tags,", "offer tags,", done_if=None)
tc = (R / "docs/TEST_CHECKLIST.md").read_text(encoding="utf-8")
last = next(l for l in tc.splitlines() if l.startswith("63. [ ]"))
p.replace_once("docs/TEST_CHECKLIST.md", last, last + "\n64. [ ] Look Around: a sideways row of chips above the list and map (Available now, Verified only, Top rated, Lowest price). Tapping one filters at once and the same switch shows in Filters; tapping Top rated again returns to Nearest.", done_if="64. [ ] Look Around: a sideways")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Look Around quick filters: a sideways row of chips above the list and map (Available now, Verified only, Top rated, Lowest price) like Grab\n", done_if="Look Around quick filters")
p.apply()
