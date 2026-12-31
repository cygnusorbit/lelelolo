import { useState } from 'react';
import { Modal, Pressable, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, minHitArea, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, BottomSheet } from '@lelelolo/ui';
import { useCountry } from '../state/country';

/** The Country button at the top of Home: the Country in use, and a sheet to change it. Nothing is drawn while there is only one Country. */
export const CountryButton = () => {
  const t = useT();
  const { countries, current, pick } = useCountry();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  if (countries.length < 2 || !current) return null;
  const choose = async (id: string) => {
    if (id === current.id) { setOpen(false); return; }
    setBusy(id); setProblem(null);
    const r = await pick(id);
    setBusy(null);
    if (r === 'done') setOpen(false); else setProblem(t(r === 'blocked' ? 'home.country.blocked' : 'err.generic'));
  };
  return (
    <>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`${t('home.country')}: ${current.name}`}
        onPress={() => { setProblem(null); setOpen(true); }}
        style={({ pressed }) => ({ minHeight: minHitArea, alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: spacing.sm, opacity: pressed ? 0.7 : 1 })}
      >
        <AppIcon name="location" color={colors.onHeader} />
        <Text numberOfLines={1} style={{ ...nativeText.h3, color: colors.onHeader }}>{current.name}</Text>
        <AppIcon name="chevron-down" color={colors.onHeader} />
      </Pressable>
      <Modal visible={open} transparent animationType="slide" onRequestClose={() => setOpen(false)}>
        <BottomSheet title={t('home.country')} closeLabel={t('common.cancel')} onClose={() => setOpen(false)}>
          <View style={{ paddingHorizontal: spacing.lg, paddingBottom: spacing.lg, gap: spacing.sm }}>
            {problem ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{problem}</Text> : null}
            {countries.map((c) => {
              const on = c.id === current.id;
              return (
                <Pressable
                  key={c.id} accessibilityRole="button" accessibilityState={{ selected: on, busy: busy === c.id, disabled: busy !== null }} disabled={busy !== null} onPress={() => { void choose(c.id); }}
                  style={({ pressed }) => ({ minHeight: sizes.button, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: spacing.lg, borderRadius: radius.control, borderWidth: on ? sizes.borderThick : sizes.borderThin, borderColor: on ? colors.primary : colors.border, opacity: pressed || (busy !== null && busy !== c.id) ? 0.6 : 1 })}
                >
                  <Text style={{ ...nativeText.h3 }}>{c.name}</Text>
                  <Text style={{ ...nativeText.bodyMuted }}>{busy === c.id ? t('common.loading') : c.currency}</Text>
                </Pressable>
              );
            })}
          </View>
        </BottomSheet>
      </Modal>
    </>
  );
};
