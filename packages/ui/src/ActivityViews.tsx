import { Pressable, Text, View } from 'react-native';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, type IconName } from './AppIcon';

/** A soft pill button with an icon (Grab: "History" at the right of the Activity title). */
export const PillButton = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    onPress={onPress}
    style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea, paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: colors.surface, opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name={icon} color={colors.primaryInk} />
    <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{label}</Text>
  </Pressable>
);

/**
 * One order in Activity (Grab IMG_5770): service picture, bold two-line title, grey date and status, price at the right and, for a finished order, a Rebook link.
 * The row opens the order; the link is its own button under the text, so both stay at least 44 points tall.
 */
export const ActivityRow = ({ icon, title, amount, when, status, onPress, rebookLabel, onRebook }: { icon: IconName; title: string; amount: string; when: string; status: string; onPress: () => void; rebookLabel?: string; onRebook?: () => void }) => (
  <View style={{ paddingVertical: spacing.sm }}>
    <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${status}, ${amount}`} onPress={onPress} style={{ flexDirection: 'row', gap: spacing.md, minHeight: minHitArea }}>
      <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.md, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
        <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
      </View>
      <View style={{ flex: 1, gap: spacing.xs }}>
        <Text numberOfLines={2} style={{ ...nativeText.h3 }}>{title}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{when} · {status}</Text>
      </View>
      <Text style={{ ...nativeText.h3 }}>{amount}</Text>
    </Pressable>
    {rebookLabel && onRebook ? (
      <Pressable accessibilityRole="button" accessibilityLabel={rebookLabel} onPress={onRebook} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, minHeight: minHitArea, marginLeft: sizes.tile + spacing.md }}>
        <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{rebookLabel}</Text>
        <AppIcon name="arrow-forward" color={colors.primaryInk} />
      </Pressable>
    ) : null}
  </View>
);
