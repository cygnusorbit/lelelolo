import { Text, type TextProps } from 'react-native';
import { nativeText, type TextRole } from '@lelelolo/tokens';

/** Text in one of the shared roles (packages/tokens: nativeText; the prop is `variant` because Text already has a `role`). Size, weight, colour and font come from the role; `style` may add layout, never a new size or weight. */
export const AppText = ({ variant, style, ...rest }: TextProps & { variant: TextRole }) => <Text {...rest} style={[nativeText[variant], style]} />;

/** Screen title. */
export const H1 = (p: TextProps) => <AppText accessibilityRole="header" {...p} variant="h1" />;
/** Section title. */
export const H2 = (p: TextProps) => <AppText accessibilityRole="header" {...p} variant="h2" />;
/** Card, list item or field title (large, semibold). */
export const H3 = (p: TextProps) => <AppText {...p} variant="h3" />;
/** Menu row label (large, regular). */
export const Row = (p: TextProps) => <AppText {...p} variant="row" />;
export const Body = (p: TextProps) => <AppText {...p} variant="body" />;
/** Helper and secondary text at body size. */
export const Muted = (p: TextProps) => <AppText {...p} variant="bodyMuted" />;
/** Small heading or badge text. */
export const Label = (p: TextProps) => <AppText {...p} variant="label" />;
/** Hints and timestamps. */
export const Caption = (p: TextProps) => <AppText {...p} variant="caption" />;
export const ErrorText = (p: TextProps) => <AppText {...p} variant="error" />;
