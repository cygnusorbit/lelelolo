import { describe, expect, it } from 'vitest';
import { DEFAULT_DISPATCH, DispatchRowSchema, freshRequestIds, parseDispatchDraft, searchRadiusMeters, toDispatchDraft, toDispatchSettings } from './dispatch';

const ROW = { radius_1_m: 2000, radius_2_m: 6000, radius_3_m: 12_000, widen_1_seconds: 90, widen_2_seconds: 200, leave_lead_minutes: 45, late_grace_minutes: 15 };

describe('dispatch settings', () => {
  it('reads a database row', () => {
    expect(toDispatchSettings(DispatchRowSchema.parse(ROW))).toEqual({ radius1M: 2000, radius2M: 6000, radius3M: 12_000, widen1Seconds: 90, widen2Seconds: 200, leaveLeadMinutes: 45, lateGraceMinutes: 15 });
    expect(DispatchRowSchema.safeParse({ ...ROW, radius_1_m: 'far' }).success).toBe(false);
  });
  it('the search widens by the settings (the defaults are 3, 5 and 10 km at 2 and 4 minutes)', () => {
    const t0 = 1_000_000;
    expect(searchRadiusMeters(t0, t0 + 119_999)).toBe(3000);
    expect(searchRadiusMeters(t0, t0 + 120_000)).toBe(5000);
    expect(searchRadiusMeters(t0, t0 + 240_000)).toBe(10_000);
    const mine = toDispatchSettings(DispatchRowSchema.parse(ROW));
    expect(searchRadiusMeters(t0, t0 + 89_999, mine)).toBe(2000);
    expect(searchRadiusMeters(t0, t0 + 90_000, mine)).toBe(6000);
    expect(searchRadiusMeters(t0, t0 + 200_000, mine)).toBe(12_000);
  });
  it('finds the requests that are new', () => {
    expect(freshRequestIds(new Set(['a']), [{ id: 'a' }, { id: 'b' }, { id: 'c' }])).toEqual(['b', 'c']);
    expect(freshRequestIds(new Set(['a']), [])).toEqual([]);
  });
});

describe('the Master form', () => {
  it('turns the settings into the form and back without changing them', () => {
    const draft = toDispatchDraft(DEFAULT_DISPATCH);
    expect(draft).toEqual({ radius1Km: '3', radius2Km: '5', radius3Km: '10', widen1Seconds: '120', widen2Seconds: '240', leaveLeadMinutes: '30', lateGraceMinutes: '10' });
    expect(parseDispatchDraft(draft)).toEqual({ ok: true, args: { p_radius_1: 3000, p_radius_2: 5000, p_radius_3: 10_000, p_widen_1: 120, p_widen_2: 240, p_leave_lead: 30, p_late_grace: 10 } });
  });
  it('accepts a decimal distance and rounds to whole metres', () => {
    const draft = { ...toDispatchDraft(DEFAULT_DISPATCH), radius1Km: '1.5' };
    expect(parseDispatchDraft(draft)).toMatchObject({ ok: true, args: { p_radius_1: 1500 } });
  });
  it.each([
    [{ radius1Km: '0.1' }, 'distance'], [{ radius3Km: '51' }, 'distance'], [{ radius2Km: 'abc' }, 'distance'], [{ radius1Km: '' }, 'distance'], [{ radius2Km: '-5' }, 'distance'],
    [{ radius2Km: '3' }, 'distanceOrder'], [{ radius3Km: '4' }, 'distanceOrder'],
    [{ widen1Seconds: '10' }, 'widenRange'], [{ widen2Seconds: '900' }, 'widenRange'], [{ widen1Seconds: '1.5' }, 'widenRange'],
    [{ widen1Seconds: '240' }, 'widenOrder'],
    [{ leaveLeadMinutes: '2' }, 'leadRange'], [{ leaveLeadMinutes: '300' }, 'leadRange'],
    [{ lateGraceMinutes: '0' }, 'graceRange'], [{ lateGraceMinutes: '61' }, 'graceRange'],
  ] as const)('refuses %j with %s', (change, problem) => {
    expect(parseDispatchDraft({ ...toDispatchDraft(DEFAULT_DISPATCH), ...change })).toEqual({ ok: false, problem });
  });
});
