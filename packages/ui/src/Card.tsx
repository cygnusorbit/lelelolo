import type { ReactNode } from 'react';
import { View } from 'react-native';
import { cardShadow, colors, currentLook, radius, sizes, spacing } from '@lelelolo/tokens';

/** The box every card uses (corners, shadow and line from the admin's Appearance, Boxes). It is a function because they can change when an admin's look is applied. Screens that need a Pressable card spread `...cardBoxStyle()`, never their own copy. */
export const cardBoxStyle = () => ({ backgroundColor: colors.background, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: currentLook().cardLines ? colors.border : colors.background, ...cardShadow() });

/** The bordered box used for list rows and summaries. */
export const Card = ({ children }: { children: ReactNode }) => <View style={cardBoxStyle()}>{children}</View>;
