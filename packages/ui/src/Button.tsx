import { Pressable, Text } from 'react-native';
import { colors, fontSizes, fontWeights, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';

export type ButtonProps = { label: string; onPress: () => void; variant?: 'primary' | 'secondary'; disabled?: boolean };

export const Button = ({ label, onPress, variant = 'primary', disabled = false }: ButtonProps) => {
  const primary = variant === 'primary';
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => ({
        minHeight: minHitArea,
        paddingHorizontal: spacing.lg,
        borderRadius: radius.md,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: primary ? colors.primary : colors.surface,
        borderWidth: primary ? 0 : sizes.borderThin,
        borderColor: colors.border,
        opacity: disabled ? 0.5 : pressed ? 0.85 : 1,
      })}
    >
      <Text style={{ color: primary ? colors.primaryText : colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{label}</Text>
    </Pressable>
  );
};
