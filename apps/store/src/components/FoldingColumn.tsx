import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AccessibilityInfo, Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, CountBadge, H2, type IconName } from '@lelelolo/ui';

const SLIDE_MS = 240;

/** True when the tablet's own setting asks for less motion; the column then changes at once. */
const useReduceMotion = (): boolean => {
  const [reduce, setReduce] = useState(false);
  useEffect(() => {
    let alive = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((on) => { if (alive) setReduce(on); });
    const listener = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduce);
    return () => { alive = false; listener.remove(); };
  }, []);
  return reduce;
};

type FoldingColumnProps = { title: string; count: number; label: string; look: { icon: IconName; accent: string; soft: string; tint: string }; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode };

/** One order list as a column that slides between its full width and a narrow strip with the title sideways. Moves like ToggleSwitch (packages/ui). */
export const FoldingColumn = ({ title, count, label, look, open, openWidth, onToggle, children }: FoldingColumnProps) => {
  const reduceMotion = useReduceMotion();
  const target = open ? openWidth : sizes.button;
  const width = useRef(new Animated.Value(target)).current;
  const shown = useRef(new Animated.Value(open ? 1 : 0)).current;
  // What the last finished slide left on screen. While it differs from `open`, both the list and the strip are drawn, one fading into the other.
  const [settled, setSettled] = useState(open);
  useEffect(() => {
    const duration = reduceMotion ? 0 : SLIDE_MS;
    const slide = Animated.parallel([
      Animated.timing(width, { toValue: target, duration, useNativeDriver: false }),
      Animated.timing(shown, { toValue: open ? 1 : 0, duration, useNativeDriver: false }),
    ]);
    slide.start(({ finished }) => { if (finished) setSettled(open); });
    return () => slide.stop();
  }, [open, target, reduceMotion, width, shown]);
  const button = { accessibilityRole: 'button', 'aria-expanded': open, accessibilityLabel: label, onPress: onToggle } as const;
  const icon = (
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={look.icon} color={look.accent} />
    </View>
  );
  return (
    <Animated.View style={{ width, overflow: 'hidden', backgroundColor: look.tint }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
      {open || settled ? (
        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <Pressable {...button} style={({ pressed }) => ({ minHeight: sizes.button, paddingHorizontal: spacing.md, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, backgroundColor: pressed ? look.tint : look.soft, borderBottomWidth: sizes.borderThin, borderColor: colors.border })}>
            {openWidth >= sizes.orderCard ? icon : null}
            <View style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
              <View style={{ flexShrink: 1 }}><H2 numberOfLines={1}>{title}</H2></View>
              {count > 0 ? <CountBadge n={count} /> : null}
            </View>
            <AppIcon name="chevron-back" color={colors.textMuted} />
          </Pressable>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md }}>{children}</ScrollView>
        </Animated.View>
      ) : null}
      {!open || !settled ? (
        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: spacing.xs, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, alignItems: 'center', gap: spacing.md, backgroundColor: pressed ? look.soft : look.tint })}>
            <View style={{ height: sizes.button, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
            {icon}
            {count > 0 ? <CountBadge n={count} /> : null}
            <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
              <Text numberOfLines={1} style={{ ...nativeText.h3, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title}</Text>
            </View>
          </Pressable>
        </Animated.View>
      ) : null}
      {/* The line between two lists. Drawn last: on the iPad a border of the column itself would be hidden under the white strip. */}
      <View pointerEvents="none" style={{ position: 'absolute', top: 0, bottom: 0, right: 0, width: sizes.borderThin, backgroundColor: colors.border }} />
    </Animated.View>
  );
};
