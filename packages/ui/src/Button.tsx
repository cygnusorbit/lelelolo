import { Pressable, Text } from 'react-native';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';

export type ButtonProps = { label: string; onPress: () => void; variant?: 'primary' | 'secondary'; disabled?: boolean; /** 'small' is the 32 pt inline button (Grab: "Read more"). Default is the 56 pt full-width button. */ size?: 'regular' | 'small' };

export const Button = ({ label, onPress, variant = 'primary', disabled = false, size = 'regular' }: ButtonProps) => {
  const primary = variant === 'primary';
  const small = size === 'small';
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      disabled={disabled}
      onPress={onPress}
      hitSlop={small ? (minHitArea - sizes.buttonSmall) / 2 : undefined}
      style={({ pressed }) => ({
        minHeight: small ? sizes.buttonSmall : sizes.button,
        paddingHorizontal: spacing.lg,
        borderRadius: radius.pill,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: primary ? colors.primary : colors.surface,
        borderWidth: primary ? 0 : sizes.borderThin,
        borderColor: colors.border,
        opacity: disabled ? 0.5 : pressed ? 0.85 : 1,
      })}
    >
      <Text style={{ ...nativeText.h3, textAlign: 'center', color: primary ? colors.primaryText : colors.text }}>{label}</Text>
    </Pressable>
  );
};
