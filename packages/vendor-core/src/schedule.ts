import type { ScheduleSlot } from '@lelelolo/types';

export const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'] as const;

const HHMM = /^([01]\d|2[0-3]):[0-5]\d$/;
const toMin = (t: string): number => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
const toHHMM = (m: number): string => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;

export const isValidSlot = (s: ScheduleSlot): boolean =>
  Number.isInteger(s.weekday) && s.weekday >= 0 && s.weekday <= 6 && HHMM.test(s.start) && HHMM.test(s.end) && toMin(s.start) < toMin(s.end);

/** Sorts, drops invalid slots and merges overlapping or touching slots on the same day. */
export const normalizeSlots = (slots: readonly ScheduleSlot[]): ScheduleSlot[] => {
  const out: ScheduleSlot[] = [];
  const valid = slots.filter(isValidSlot).sort((a, b) => a.weekday - b.weekday || toMin(a.start) - toMin(b.start));
  for (const s of valid) {
    const last = out[out.length - 1];
    if (last && last.weekday === s.weekday && toMin(s.start) <= toMin(last.end)) {
      if (toMin(s.end) > toMin(last.end)) out[out.length - 1] = { ...last, end: s.end };
    } else out.push({ ...s });
  }
  return out;
};

export const slotsForDay = (slots: readonly ScheduleSlot[], weekday: number): ScheduleSlot[] => slots.filter((s) => s.weekday === weekday);

/** Replace one day's hours. A closed day is the same as no slots. */
export const setDay = (slots: readonly ScheduleSlot[], weekday: number, daySlots: readonly ScheduleSlot[]): ScheduleSlot[] =>
  normalizeSlots([...slots.filter((s) => s.weekday !== weekday), ...daySlots.map((s) => ({ ...s, weekday }))]);

export const copyDayToAll = (slots: readonly ScheduleSlot[], fromWeekday: number): ScheduleSlot[] => {
  const src = slotsForDay(slots, fromWeekday);
  return normalizeSlots([0, 1, 2, 3, 4, 5, 6].flatMap((d) => src.map((s) => ({ ...s, weekday: d }))));
};

export const DEFAULT_OPEN = { start: '09:00', end: '17:00' } as const;
export const openDay = (slots: readonly ScheduleSlot[], weekday: number): ScheduleSlot[] =>
  slotsForDay(slots, weekday).length > 0 ? [...slots] : setDay(slots, weekday, [{ weekday, ...DEFAULT_OPEN }]);
export const closeDay = (slots: readonly ScheduleSlot[], weekday: number): ScheduleSlot[] => setDay(slots, weekday, []);

export const formatSlot = (s: ScheduleSlot): string => `${s.start}–${s.end}`;
export const addMinutes = (t: string, delta: number): string => toHHMM(Math.max(0, Math.min(23 * 60 + 59, toMin(t) + delta)));
