import { Pressable, Text } from 'react-native';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';

/**
 * A choice, as a small pill (Grab: 36 pt tall, pill, 14 text). Selected chips are filled with the brand colour, the others are white with a thin border.
 * Use it for "pick one" or "pick several" lists such as sort, price, rating, day and time. A real action stays a Button.
 */
export const Chip = ({ label, selected, onPress, disabled = false }: { label: string; selected: boolean; onPress: () => void; disabled?: boolean }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    accessibilityState={{ selected, disabled }}
    disabled={disabled}
    onPress={onPress}
    hitSlop={(minHitArea - sizes.chip) / 2}
    style={({ pressed }) => ({
      alignSelf: 'flex-start',
      minHeight: sizes.chip,
      paddingHorizontal: spacing.lg,
      borderRadius: radius.pill,
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: selected ? colors.primary : colors.background,
      borderWidth: selected ? 0 : sizes.borderThin,
      borderColor: colors.border,
      opacity: disabled ? 0.5 : pressed ? 0.85 : 1,
    })}
  >
    <Text style={{ ...nativeText.body, color: selected ? colors.primaryText : colors.text }}>{label}</Text>
  </Pressable>
);
