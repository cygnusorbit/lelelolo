import type { ReactNode } from 'react';
import { View } from 'react-native';
import { colors, radius, sizes, spacing } from '@lelelolo/tokens';

/** The box every card uses (Grab: white, 1 px border, radius 16, padding 16). It is a function because the colours can change when an admin's palette is applied. Screens that need a Pressable card spread `...cardBoxStyle()`, never their own copy. */
export const cardBoxStyle = () => ({ backgroundColor: colors.background, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border });

/** The bordered box used for list rows and summaries. */
export const Card = ({ children }: { children: ReactNode }) => <View style={cardBoxStyle()}>{children}</View>;
