import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, ToggleSwitch } from '@lelelolo/ui';
import { addMinutes, closeDay, copyDayToAll, isValidSlot, openDay, setDay, slotsForDay, WEEKDAYS } from '@lelelolo/vendor-core';
import type { ScheduleSlot } from '@lelelolo/types';
import { useVendor } from '../src/state/VendorProvider';

const STEP_MIN = 30;

export default function Schedule() {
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
    <Screen title="Weekly hours" scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Customers see you as "available now" only when you are online and inside these hours.</Text>
      {WEEKDAYS.map((name, weekday) => {
        const day = slotsForDay(state.schedule, weekday);
        const open = day.length > 0;
        return (
          <View key={name} style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
            <ToggleSwitch label={`${name}: ${open ? 'open' : 'closed'}`} value={open} onValueChange={(on) => save(on ? openDay(state.schedule, weekday) : closeDay(state.schedule, weekday))} />
            {day.map((s, i) => (
              <View key={`${s.start}-${s.end}`} style={{ gap: spacing.xs }}>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                  <Text style={{ color: colors.text, fontSize: fontSizes.body, width: sizes.labelColumn }}>From {s.start}</Text>
                  <Button label="−30 min" variant="secondary" onPress={() => nudge(weekday, i, 'start', -STEP_MIN)} />
                  <Button label="+30 min" variant="secondary" onPress={() => nudge(weekday, i, 'start', STEP_MIN)} />
                </View>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                  <Text style={{ color: colors.text, fontSize: fontSizes.body, width: sizes.labelColumn }}>To {s.end}</Text>
                  <Button label="−30 min" variant="secondary" onPress={() => nudge(weekday, i, 'end', -STEP_MIN)} />
                  <Button label="+30 min" variant="secondary" onPress={() => nudge(weekday, i, 'end', STEP_MIN)} />
                </View>
              </View>
            ))}
            {open ? <Button label={`Copy ${name} hours to every day`} variant="secondary" onPress={() => save(copyDayToAll(state.schedule, weekday))} /> : null}
          </View>
        );
      })}
    </Screen>
  );
}
