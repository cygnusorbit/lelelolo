"""Patch 321 - Kitchen / BackStore: each list has a light background in the colour of its top line. Asked for by the user 2026-12-31. Needs patch 320.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_321_list_colours.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('321_list_colours')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''
type FoldingColumnProps = { title: string; count: number; label: string; look: { icon: IconName; accent: string; soft: string }; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode };

''',
'''
type FoldingColumnProps = { title: string; count: number; label: string; look: { icon: IconName; accent: string; soft: string; tint: string }; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode };

''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''  const icon = (
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: look.soft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={look.icon} color={look.accent} />
''',
'''  const icon = (
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={look.icon} color={look.accent} />
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''  return (
    <Animated.View style={{ width, overflow: 'hidden' }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
''',
'''  return (
    <Animated.View style={{ width, overflow: 'hidden', backgroundColor: look.tint }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <Pressable {...button} style={({ pressed }) => ({ minHeight: sizes.button, paddingHorizontal: spacing.md, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, backgroundColor: pressed ? colors.surface : colors.background, borderBottomWidth: sizes.borderThin, borderColor: colors.border })}>
            {openWidth >= sizes.orderCard ? icon : null}
''',
'''        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <Pressable {...button} style={({ pressed }) => ({ minHeight: sizes.button, paddingHorizontal: spacing.md, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, backgroundColor: pressed ? look.tint : look.soft, borderBottomWidth: sizes.borderThin, borderColor: colors.border })}>
            {openWidth >= sizes.orderCard ? icon : null}
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: spacing.xs, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, alignItems: 'center', gap: spacing.md, backgroundColor: pressed ? colors.surface : colors.background })}>
            <View style={{ height: sizes.button, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
''',
'''        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: spacing.xs, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, alignItems: 'center', gap: spacing.md, backgroundColor: pressed ? look.soft : look.tint })}>
            <View style={{ height: sizes.button, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''      <View style={{ alignItems: 'center', paddingTop: spacing.xxl }}>
        <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: look.soft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={look.icon} size={sizes.tileIcon} color={look.accent} />
''',
'''      <View style={{ alignItems: 'center', paddingTop: spacing.xxl }}>
        <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={look.icon} size={sizes.tileIcon} color={look.accent} />
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''          </View>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md }}>{cards(shown, width - spacing.md * 2)}</ScrollView>
        </>
''',
'''          </View>
          <ScrollView style={{ flex: 1, backgroundColor: listLook(shown, board.kitchen).tint }} contentContainerStyle={{ padding: spacing.md }}>{cards(shown, width - spacing.md * 2)}</ScrollView>
        </>
''')

p.replace_once('apps/store/src/components/listLook.ts',
'''
/** The icon and colour of each list, so staff know a list from across the kitchen. A function, because an admin's palette can change the colours. */
export const listLook = (list: StoreList, kitchen: boolean): { icon: IconName; accent: string; soft: string } => {
  const look = {
''',
'''
/** The icon and colour of each list, so staff know a list from across the kitchen: accent for the top line, soft for its title bar, tint for the column behind the cards. A function, because an admin's palette can change the colours. */
export const listLook = (list: StoreList, kitchen: boolean): { icon: IconName; accent: string; soft: string; tint: string } => {
  const look = {
''')

p.replace_once('apps/store/src/components/listLook.ts',
'''  const { icon, accent } = look[list];
  return { icon, accent, soft: mixHex(accent, colors.background, 0.88) };
};
''',
'''  const { icon, accent } = look[list];
  return { icon, accent, soft: mixHex(accent, colors.background, 0.82), tint: mixHex(accent, colors.background, 0.9) };
};
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore new look: open lists fill the whole width, lines between the lists, an icon, colour and count per list, order cards with sections; a single order uses the full width with its buttons on the right (patches 319 and 320).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: each list has a light background in the colour of its top line, open and folded (patch 321).
  2026-12-31  Kitchen / BackStore new look: open lists fill the whole width, lines between the lists, an icon, colour and count per list, order cards with sections; a single order uses the full width with its buttons on the right (patches 319 and 320).
''')

p.apply()
