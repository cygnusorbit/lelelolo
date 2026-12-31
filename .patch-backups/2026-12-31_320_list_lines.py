"""Patch 320 - Kitchen / BackStore: the line between folded lists also shows on the iPad. Needs patch 319.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_320_list_lines.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('320_list_lines')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''  return (
    <Animated.View style={{ width, overflow: 'hidden', borderRightWidth: sizes.borderThin, borderColor: colors.border }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
''',
'''  return (
    <Animated.View style={{ width, overflow: 'hidden' }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''      ) : null}
    </Animated.View>
''',
'''      ) : null}
      {/* The line between two lists. Drawn last: on the iPad a border of the column itself would be hidden under the white strip. */}
      <View pointerEvents="none" style={{ position: 'absolute', top: 0, bottom: 0, right: 0, width: sizes.borderThin, backgroundColor: colors.border }} />
    </Animated.View>
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore new look: open lists fill the whole width, lines between the lists, an icon, colour and count per list, order cards with sections; a single order uses the full width with its buttons on the right (patch 319).
  2026-12-31  Kitchen / BackStore in landscape: a list slides open and closed (not when the tablet is set to reduce motion) (patch 317).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore new look: open lists fill the whole width, lines between the lists, an icon, colour and count per list, order cards with sections; a single order uses the full width with its buttons on the right (patches 319 and 320).
  2026-12-31  Kitchen / BackStore in landscape: a list slides open and closed (not when the tablet is set to reduce motion) (patch 317).
''')

p.apply()
