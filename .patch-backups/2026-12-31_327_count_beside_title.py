"""Patch 327 - Kitchen / BackStore: the count of a list stands beside its title. Asked for by the user 2026-12-31. Needs patch 326.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_327_count_beside_title.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('327_count_beside_title')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''            {openWidth >= sizes.orderCard ? icon : null}
            <View style={{ flex: 1 }}><H2 numberOfLines={1}>{title}</H2></View>
            {count > 0 ? <CountBadge n={count} /> : null}
            <AppIcon name="chevron-back" color={colors.textMuted} />
''',
'''            {openWidth >= sizes.orderCard ? icon : null}
            <View style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
              <View style={{ flexShrink: 1 }}><H2 numberOfLines={1}>{title}</H2></View>
              {count > 0 ? <CountBadge n={count} /> : null}
            </View>
            <AppIcon name="chevron-back" color={colors.textMuted} />
''')

p.replace_once('readme.txt',
'''  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322). It shows a bell in place of the words, crossed out when off (patch 326).
  2026-12-31  Kitchen / BackStore: each list has a light background in the colour of its top line, open and folded (patch 321).
''',
'''  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322). It shows a bell in place of the words, crossed out when off (patch 326). The count of a list stands beside its title (patch 327).
  2026-12-31  Kitchen / BackStore: each list has a light background in the colour of its top line, open and folded (patch 321).
''')

p.apply()
