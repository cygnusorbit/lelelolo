import { useState } from 'react';
import { Text, TextInput, View, type KeyboardTypeOptions } from 'react-native';
import { cleanField, fieldPreset, fieldProblem, finishField, type FieldKind } from '@lelelolo/types';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';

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
  /** What the field holds: sets the keyboard, autofill, clean-up while typing and a check when the person leaves it. */
  kind?: FieldKind;
  /** The currency of a money field (the Country's when not given). */
  currency?: string;
};

export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength, multiline = false, kind = 'text', currency }: TextFieldProps) => {
  const preset = fieldPreset(kind);
  const [left, setLeft] = useState(false);
  const problem = error ?? (left ? fieldProblem(kind, value, currency) : null);
  return (
  <View style={{ gap: spacing.xs }}>
    <Text style={{ ...nativeText.h3 }}>{label}</Text>
    <TextInput
      accessibilityLabel={label}
      value={value}
      onChangeText={(t) => onChangeText(cleanField(kind, t, currency))}
      onBlur={() => { setLeft(true); const done = finishField(kind, value); if (done !== value) onChangeText(done); }}
      keyboardType={keyboardType ?? (preset.keyboard as KeyboardTypeOptions)}
      autoCapitalize={preset.autoCapitalize}
      autoCorrect={preset.autoCorrect}
      autoComplete={preset.autoComplete}
      textContentType={preset.textContentType}
      secureTextEntry={preset.secure}
      placeholder={placeholder}
      placeholderTextColor={colors.textMuted}
      maxLength={maxLength ?? preset.maxLength ?? undefined}
      multiline={multiline}
      textAlignVertical={multiline ? 'top' : undefined}
      style={{ minHeight: multiline ? minHitArea * 2 : minHitArea, ...(multiline ? { paddingVertical: spacing.sm } : {}), borderWidth: sizes.borderThin, borderColor: problem ? colors.danger : colors.border, borderRadius: radius.control, paddingHorizontal: spacing.md, ...nativeText.body, backgroundColor: colors.background }}
    />
    {problem ? <Text style={{ ...nativeText.caption, color: colors.danger }}>{problem}</Text> : null}
  </View>
  );
};
