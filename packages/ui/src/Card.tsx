import type { ReactNode } from 'react';
import { View } from 'react-native';
import { colors, radius, sizes, spacing } from '@lelelolo/tokens';

/** The bordered surface used for list rows and summaries. Same look as the vendor cards in Look Around. */
export const Card = ({ children }: { children: ReactNode }) => (
  <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>{children}</View>
);
