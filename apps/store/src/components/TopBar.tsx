import type { ReactNode } from 'react';
import { Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';

/**
 * The bar above the order lists: something on the left, the title in the middle, buttons on the right. On a narrow screen the left part moves under the title.
 * Drawn here and not by the system: the iPad's own bar keeps the first size of its buttons, so one that appears later is cut off.
 */
export const TopBar = ({ title, left, right, narrow }: { title: string; left: ReactNode; right: ReactNode; narrow: boolean }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ paddingTop: insets.top, paddingLeft: insets.left, paddingRight: insets.right, backgroundColor: colors.background }}>
      <View style={{ minHeight: sizes.button, flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: spacing.md }}>
        {narrow ? null : <View style={{ flex: 1, alignItems: 'flex-start' }}>{left}</View>}
        <View style={{ flexShrink: 1, flexGrow: narrow ? 1 : 0 }}><Text accessibilityRole="header" numberOfLines={1} style={{ ...nativeText.h3 }}>{title}</Text></View>
        <View style={{ flex: narrow ? undefined : 1, flexDirection: 'row', justifyContent: 'flex-end', alignItems: 'center', gap: spacing.md }}>{right}</View>
      </View>
      {narrow && left ? <View style={{ alignItems: 'flex-start', paddingHorizontal: spacing.md }}>{left}</View> : null}
    </View>
  );
};
