export type ScheduleSlot = { weekday: number; start: string; end: string }; // weekday 0=Sun..6=Sat, HH:MM

export const toMinutes = (hhmm: string): number => {
  const [h, m] = hhmm.split(':').map(Number);
  return (h ?? 0) * 60 + (m ?? 0);
};

/** "Available now" = online AND inside the weekly schedule. Offline vendors are always hidden. */
export const isAvailableNow = (online: boolean, schedule: readonly ScheduleSlot[], now: { weekday: number; minutes: number }): boolean =>
  online && schedule.some((s) => s.weekday === now.weekday && now.minutes >= toMinutes(s.start) && now.minutes < toMinutes(s.end));

export const isVisibleOnMap = (online: boolean, published: boolean): boolean => online && published;

/** A booked slot blocks overlapping slots. Times in minutes since midnight. */
export const slotsOverlap = (a: { start: number; end: number }, b: { start: number; end: number }): boolean => a.start < b.end && b.start < a.end;
