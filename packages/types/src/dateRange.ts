import { translate } from '@lelelolo/i18n';
import { utcOffsetMinutes } from './booking';
import { activeTimeZone } from './countrySettings';

/** "2026-12-31" that is a real calendar day (not 2026-02-31). */
export const isCalendarDay = (text: string): boolean => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text);
  if (!m) return false;
  const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  return d.getUTCFullYear() === Number(m[1]) && d.getUTCMonth() === Number(m[2]) - 1 && d.getUTCDate() === Number(m[3]);
};

/** Today's date in the time zone of the Country ("2026-12-16"), not the phone's. */
export const todayInZone = (timeZone: string = activeTimeZone(), nowMs: number = Date.now()): string =>
  new Date(nowMs + utcOffsetMinutes(timeZone, nowMs) * 60_000).toISOString().slice(0, 10);

/** A first day and a last day (both optional): what is wrong with the pair, or null. A missing day is the form's own message. */
export const dayRangeProblem = (from: string, to: string): string | null => {
  if ((from !== '' && !isCalendarDay(from)) || (to !== '' && !isCalendarDay(to))) return translate('field.err.date');
  return from !== '' && to !== '' && to < from ? translate('field.err.dateRange') : null;
};

/** One date that must be today or later and not further than `maxYears` ahead (empty is fine here). */
export const futureDayProblem = (day: string, maxYears: number, today: string = todayInZone()): string | null => {
  if (day === '') return null;
  if (!isCalendarDay(day)) return translate('field.err.date');
  if (day < today) return translate('field.err.datePast');
  const limit = `${Number(today.slice(0, 4)) + maxYears}${today.slice(4)}`;
  return day > limit ? translate('field.err.dateFar', { n: maxYears }) : null;
};
