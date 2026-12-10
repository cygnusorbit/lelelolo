import { Text, TextInput, View, type KeyboardTypeOptions } from 'react-native';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';

export type TextFieldProps = {
  label: string;
  value: string;
  onChangeText: (t: string) => void;
  error?: string | null;
  keyboardType?: KeyboardTypeOptions;
  placeholder?: string; // format hint only, never a replacement for the label
  maxLength?: number;
};

export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength }: TextFieldProps) => (
  <View style={{ gap: spacing.xs }}>
    <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '500' }}>{label}</Text>
    <TextInput
      accessibilityLabel={label}
      value={value}
      onChangeText={onChangeText}
      keyboardType={keyboardType}
      placeholder={placeholder}
      placeholderTextColor={colors.textMuted}
      maxLength={maxLength}
      style={{ minHeight: minHitArea, borderWidth: sizes.borderThin, borderColor: error ? colors.danger : colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, color: colors.text, fontSize: fontSizes.body, backgroundColor: colors.background }}
    />
    {error ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{error}</Text> : null}
  </View>
);
