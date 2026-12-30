import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AccessibilityInfo, Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { colors, minHitArea, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, H2 } from '@lelelolo/ui';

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

/** One order list as a column that slides between its full width and a narrow strip with the title sideways. Moves like ToggleSwitch (packages/ui). */
export const FoldingColumn = ({ title, open, openWidth, onToggle, children }: { title: string; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode }) => {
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
  const button = { accessibilityRole: 'button', 'aria-expanded': open, accessibilityLabel: title, onPress: onToggle } as const;
  return (
    <Animated.View style={{ width, overflow: 'hidden' }}>
      {open || settled ? (
        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
            <Pressable {...button} style={({ pressed }) => ({ minHeight: minHitArea, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm, opacity: pressed ? 0.7 : 1 })}>
              <View style={{ flexShrink: 1 }}><H2>{title}</H2></View>
              <AppIcon name="chevron-back" color={colors.textMuted} />
            </Pressable>
            {children}
          </ScrollView>
        </Animated.View>
      ) : null}
      {!open || !settled ? (
        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, paddingTop: spacing.md, alignItems: 'center', gap: spacing.md, borderRightWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.7 : 1 })}>
            <View style={{ height: minHitArea, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
            <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
              <Text numberOfLines={1} style={{ ...nativeText.h2, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title}</Text>
            </View>
          </Pressable>
        </Animated.View>
      ) : null}
    </Animated.View>
  );
};
