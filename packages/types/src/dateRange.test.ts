import { afterEach, describe, expect, it } from 'vitest';
import { dayRangeProblem, futureDayProblem, isCalendarDay, setCountrySettings, todayInZone } from './index';

afterEach(() => setCountrySettings(null));

describe('linked date checks', () => {
  it('knows a real calendar day', () => {
    expect(isCalendarDay('2026-12-31')).toBe(true);
    expect(isCalendarDay('2028-02-29')).toBe(true);
    expect(isCalendarDay('2027-02-29')).toBe(false);
    expect(isCalendarDay('2026-13-01')).toBe(false);
    expect(isCalendarDay('31-12-2026')).toBe(false);
  });
  it('gives today in the zone of the Country', () => {
    const at = Date.UTC(2026, 11, 16, 20, 0); // 20:00 UTC
    expect(todayInZone('Asia/Bangkok', at)).toBe('2026-12-17');
    expect(todayInZone('America/New_York', at)).toBe('2026-12-16');
  });
  it('wants the last day on or after the first', () => {
    expect(dayRangeProblem('', '')).toBeNull();
    expect(dayRangeProblem('2026-12-01', '')).toBeNull();
    expect(dayRangeProblem('2026-12-01', '2026-12-01')).toBeNull();
    expect(dayRangeProblem('2026-12-02', '2026-12-01')).not.toBeNull();
    expect(dayRangeProblem('2026-02-31', '')).not.toBeNull();
  });
  it('wants a future day within the limit', () => {
    expect(futureDayProblem('', 3, '2026-12-16')).toBeNull();
    expect(futureDayProblem('2026-12-16', 3, '2026-12-16')).toBeNull();
    expect(futureDayProblem('2026-12-15', 3, '2026-12-16')).not.toBeNull();
    expect(futureDayProblem('2029-12-16', 3, '2026-12-16')).toBeNull();
    expect(futureDayProblem('2029-12-17', 3, '2026-12-16')).not.toBeNull();
  });
});
