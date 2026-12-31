import { useEffect, useRef } from 'react';
import { Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, type IconName } from './AppIcon';

export type ToggleSwitchProps = {
  value: boolean;
  onValueChange: (next: boolean) => void;
  label: string;
  disabled?: boolean;
  /** Shows this icon in place of the text (a tight bar). The label is then only read out by a screen reader. */
  icon?: IconName;
};

const TRACK_W = sizes.toggleTrackWidth;
const TRACK_H = sizes.toggleTrackHeight;
const KNOB = sizes.toggleKnob;
const PAD = (TRACK_H - KNOB) / 2;

/** Slide toggle. Used everywhere instead of check marks (project rule 4): filters, online/offline, settings. */
export const ToggleSwitch = ({ value, onValueChange, label, disabled = false, icon }: ToggleSwitchProps) => {
  const x = useRef(new Animated.Value(value ? 1 : 0)).current;

  useEffect(() => {
    Animated.timing(x, { toValue: value ? 1 : 0, duration: 160, useNativeDriver: false }).start();
  }, [value, x]);

  const knobLeft = x.interpolate({ inputRange: [0, 1], outputRange: [PAD, TRACK_W - KNOB - PAD] });
  const trackColor = x.interpolate({ inputRange: [0, 1], outputRange: [colors.toggleOff, colors.primary] });

  return (
    <Pressable
      accessibilityRole="switch"
      accessibilityLabel={label}
      accessibilityState={{ checked: value, disabled }}
      disabled={disabled}
      onPress={() => onValueChange(!value)}
      style={{ minHeight: minHitArea, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md, opacity: disabled ? 0.5 : 1 }}
    >
      {icon ? <AppIcon name={icon} size={sizes.tabIcon} color={value ? colors.primaryInk : colors.textMuted} /> : <Text style={{ ...nativeText.body, flexShrink: 1 }}>{label}</Text>}
      <Animated.View style={{ width: TRACK_W, height: TRACK_H, borderRadius: radius.pill, backgroundColor: trackColor, justifyContent: 'center' }}>
        <Animated.View style={{ position: 'absolute', left: knobLeft, width: KNOB, height: KNOB, borderRadius: Math.max(0, radius.control - PAD), backgroundColor: colors.toggleKnob }} />
      </Animated.View>
    </Pressable>
  );
};

/** Pass `title` only when it adds something the native header does not already show (a screen without a header, a shop name).
 *  Pass `safeTop` only on a screen that has NO native header (it then clears the status bar and notch itself). */
export const Screen = ({ title, children, scroll = false, safeTop = false }: { title?: string; children?: React.ReactNode; scroll?: boolean; safeTop?: boolean }) => {
  const body = (
    <>
      {title ? <Text style={{ ...nativeText.h1 }}>{title}</Text> : null}
      {children}
    </>
  );
  // Under a native header the header already clears the status bar, so a top inset here would double the gap.
  const edges = safeTop ? (['top'] as const) : ([] as const);
  if (scroll) return <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: colors.background }}><ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>{body}</ScrollView></SafeAreaView>;
  return <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: colors.background }}><View style={{ flex: 1, padding: spacing.lg, gap: spacing.md }}>{body}</View></SafeAreaView>;
};
