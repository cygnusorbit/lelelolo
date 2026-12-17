import { Pressable, Text, View } from 'react-native';
import { useT, type TranslationKey } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, BottomSheet, type IconName } from '@lelelolo/ui';
import type { MapScope } from '../state/useMapScope';

const OPTIONS: ReadonlyArray<{ key: MapScope; icon: IconName; title: TranslationKey; help: TranslationKey }> = [
  { key: 'all', icon: 'layers', title: 'm.all', help: 'm.allHelp' },
  { key: 'favourites', icon: 'heart-outline', title: 'fav.title', help: 'm.favouritesHelp' },
  { key: 'ordered', icon: 'receipt-outline', title: 'm.ordered', help: 'm.orderedHelp' },
];

/** The words for a scope, for the button that opens the sheet. */
export const scopeTitleKey = (scope: MapScope): TranslationKey => OPTIONS.find((o) => o.key === scope)?.title ?? 'm.all';

/** Show on map (Grab IMG_5764): three cards, the picked one has a thick brand border. Inside a transparent, sliding Modal. */
export const ShowOnMapSheet = ({ scope, onPick, onClose }: { scope: MapScope; onPick: (s: MapScope) => void; onClose: () => void }) => {
  const t = useT();
  return (
    <BottomSheet title={t('m.title')} closeLabel={t('common.cancel')} onClose={onClose}>
      <View style={{ padding: spacing.lg, gap: spacing.md }}>
        {OPTIONS.map((o) => {
          const picked = o.key === scope;
          return (
            <Pressable
              key={o.key}
              accessibilityRole="button"
              accessibilityLabel={`${t(o.title)}, ${t(o.help)}`}
              accessibilityState={{ selected: picked }}
              onPress={() => onPick(o.key)}
              style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.lg, borderRadius: radius.lg, borderWidth: picked ? sizes.borderThick : sizes.borderThin, borderColor: picked ? colors.primaryInk : colors.border, backgroundColor: colors.background, opacity: pressed ? 0.85 : 1 })}
            >
              <AppIcon name={o.icon} size={sizes.tileIcon} color={picked ? colors.primaryInk : colors.text} />
              <View style={{ flex: 1, gap: spacing.xs }}>
                <Text style={{ ...nativeText.h3 }}>{t(o.title)}</Text>
                <Text style={{ ...nativeText.bodyMuted }}>{t(o.help)}</Text>
              </View>
            </Pressable>
          );
        })}
      </View>
    </BottomSheet>
  );
};
