import { Text, TextInput, View, type KeyboardTypeOptions } from 'react-native';
import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';

export type TextFieldProps = {
  label: string;
  value: string;
  onChangeText: (t: string) => void;
  error?: string | null;
  keyboardType?: KeyboardTypeOptions;
  placeholder?: string; // format hint only, never a replacement for the label
  maxLength?: number;
  /** A taller box that wraps long text (for example a review). */
  multiline?: boolean;
};

export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength, multiline = false }: TextFieldProps) => (
  <View style={{ gap: spacing.xs }}>
    <Text style={{ ...textStyles.h3 }}>{label}</Text>
    <TextInput
      accessibilityLabel={label}
      value={value}
      onChangeText={onChangeText}
      keyboardType={keyboardType}
      placeholder={placeholder}
      placeholderTextColor={colors.textMuted}
      maxLength={maxLength}
      multiline={multiline}
      textAlignVertical={multiline ? 'top' : undefined}
      style={{ minHeight: multiline ? minHitArea * 2 : minHitArea, ...(multiline ? { paddingVertical: spacing.sm } : {}), borderWidth: sizes.borderThin, borderColor: error ? colors.danger : colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, ...textStyles.body, backgroundColor: colors.background }}
    />
    {error ? <Text style={{ ...textStyles.caption, color: colors.danger }}>{error}</Text> : null}
  </View>
);
