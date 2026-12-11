import { Text, View } from 'react-native';
import { useT, type TranslationKey } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, ToggleSwitch } from '@lelelolo/ui';
import { addMinutes, closeDay, copyDayToAll, isValidSlot, openDay, setDay, slotsForDay, WEEKDAYS } from '@lelelolo/vendor-core';
import type { ScheduleSlot } from '@lelelolo/types';
import { useVendor } from '../src/state/VendorProvider';

const STEP_MIN = 30;
const DAY_NAME_KEYS: readonly TranslationKey[] = ['day.full.0', 'day.full.1', 'day.full.2', 'day.full.3', 'day.full.4', 'day.full.5', 'day.full.6'];

export default function Schedule() {
  const t = useT();
  const { state, dispatch } = useVendor();
  const save = (next: readonly ScheduleSlot[]) => dispatch({ type: 'set_schedule', schedule: next });

  const nudge = (weekday: number, index: number, edge: 'start' | 'end', delta: number) => {
    const day = slotsForDay(state.schedule, weekday);
    const slot = day[index];
    if (!slot) return;
    const changed: ScheduleSlot = { ...slot, [edge]: addMinutes(slot[edge], delta) };
    if (!isValidSlot(changed)) return; // would make the slot end before it starts
    save(setDay(state.schedule, weekday, day.map((s, i) => (i === index ? changed : s))));
  };

  return (
    <Screen scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('vs.intro')}</Text>
      {WEEKDAYS.map((name, weekday) => {
        const day = slotsForDay(state.schedule, weekday);
        const open = day.length > 0;
        const dayName = t(DAY_NAME_KEYS[weekday] ?? 'day.full.0');
        return (
          <View key={name} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
            <ToggleSwitch label={t(open ? 'vs.dayOpen' : 'vs.dayClosed', { day: dayName })} value={open} onValueChange={(on) => save(on ? openDay(state.schedule, weekday) : closeDay(state.schedule, weekday))} />
            {day.map((s, i) => (
              <View key={`${s.start}-${s.end}`} style={{ gap: spacing.xs }}>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                  <Text style={{ color: colors.text, fontSize: fontSizes.body, width: sizes.labelColumn }}>{t('vs.from', { time: s.start })}</Text>
                  <Button label={t('vs.minus30')} variant="secondary" onPress={() => nudge(weekday, i, 'start', -STEP_MIN)} />
                  <Button label={t('vs.plus30')} variant="secondary" onPress={() => nudge(weekday, i, 'start', STEP_MIN)} />
                </View>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                  <Text style={{ color: colors.text, fontSize: fontSizes.body, width: sizes.labelColumn }}>{t('vs.to', { time: s.end })}</Text>
                  <Button label={t('vs.minus30')} variant="secondary" onPress={() => nudge(weekday, i, 'end', -STEP_MIN)} />
                  <Button label={t('vs.plus30')} variant="secondary" onPress={() => nudge(weekday, i, 'end', STEP_MIN)} />
                </View>
              </View>
            ))}
            {open ? <Button label={t('vs.copyAll', { day: dayName })} variant="secondary" onPress={() => save(copyDayToAll(state.schedule, weekday))} /> : null}
          </View>
        );
      })}
    </Screen>
  );
}
