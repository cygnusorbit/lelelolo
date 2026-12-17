import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { colors, radius, spacing, nativeText } from '@lelelolo/tokens';

const SCRIM_OPACITY = 0.4;

/**
 * The inside of a bottom sheet (Grab: rounded top corners, a bold title, a dark area above). Put it inside a transparent, sliding Modal.
 * Tapping the dark area calls `onClose`. Without `height` the sheet is as tall as its content.
 */
export const BottomSheet = ({ title, closeLabel, onClose, height, children }: { title: string; closeLabel: string; onClose: () => void; height?: `${number}%`; children: ReactNode }) => (
  // A Modal is its own root: it needs its own provider, and the sheet must clear the home bar itself.
  <SafeAreaProvider>
    <View style={{ flex: 1, justifyContent: 'flex-end' }}>
      <Pressable accessibilityRole="button" accessibilityLabel={closeLabel} onPress={onClose} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, backgroundColor: colors.text, opacity: SCRIM_OPACITY }} />
      <SafeAreaView edges={['bottom']} style={{ height, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, overflow: 'hidden' }}>
        <Text accessibilityRole="header" style={{ ...nativeText.h1, paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.md }}>{title}</Text>
        {children}
      </SafeAreaView>
    </View>
  </SafeAreaProvider>
);
