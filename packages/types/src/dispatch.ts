import { z } from 'zod';

// Request now search steps and booked-slot reminders (migration 0023). The Master sets them on the website; the apps read them.

export const DispatchRowSchema = z.object({
  radius_1_m: z.number().int(), radius_2_m: z.number().int(), radius_3_m: z.number().int(),
  widen_1_seconds: z.number().int(), widen_2_seconds: z.number().int(),
  leave_lead_minutes: z.number().int(), late_grace_minutes: z.number().int(),
});
export type DispatchSettings = {
  radius1M: number; radius2M: number; radius3M: number; widen1Seconds: number; widen2Seconds: number; leaveLeadMinutes: number; lateGraceMinutes: number;
};
export const toDispatchSettings = (r: z.infer<typeof DispatchRowSchema>): DispatchSettings => ({
  radius1M: r.radius_1_m, radius2M: r.radius_2_m, radius3M: r.radius_3_m, widen1Seconds: r.widen_1_seconds, widen2Seconds: r.widen_2_seconds,
  leaveLeadMinutes: r.leave_lead_minutes, lateGraceMinutes: r.late_grace_minutes,
});
/** What the database starts with. The apps use it until the real settings have loaded. */
export const DEFAULT_DISPATCH: DispatchSettings = { radius1M: 3000, radius2M: 5000, radius3M: 10_000, widen1Seconds: 120, widen2Seconds: 240, leaveLeadMinutes: 30, lateGraceMinutes: 10 };

/** How far the search reaches `nowMs - createdAtMs` after the request was made. The same rule as app.request_radius_m. */
export const searchRadiusMeters = (createdAtMs: number, nowMs: number, s: DispatchSettings = DEFAULT_DISPATCH): number => {
  const seconds = (nowMs - createdAtMs) / 1000;
  if (seconds < s.widen1Seconds) return s.radius1M;
  if (seconds < s.widen2Seconds) return s.radius2M;
  return s.radius3M;
};

/** Request ids in `requests` that are not in `known` yet: the ones that should ring. */
export const freshRequestIds = (known: ReadonlySet<string>, requests: readonly { id: string }[]): string[] => requests.map((r) => r.id).filter((id) => !known.has(id));

// ----- The Master's form: kilometres, seconds and minutes as typed -----
export type DispatchDraft = { radius1Km: string; radius2Km: string; radius3Km: string; widen1Seconds: string; widen2Seconds: string; leaveLeadMinutes: string; lateGraceMinutes: string };
export const toDispatchDraft = (s: DispatchSettings): DispatchDraft => ({
  radius1Km: String(s.radius1M / 1000), radius2Km: String(s.radius2M / 1000), radius3Km: String(s.radius3M / 1000),
  widen1Seconds: String(s.widen1Seconds), widen2Seconds: String(s.widen2Seconds), leaveLeadMinutes: String(s.leaveLeadMinutes), lateGraceMinutes: String(s.lateGraceMinutes),
});
export type DispatchProblem = 'distance' | 'distanceOrder' | 'widenRange' | 'widenOrder' | 'leadRange' | 'graceRange';
export type DispatchArgs = { p_radius_1: number; p_radius_2: number; p_radius_3: number; p_widen_1: number; p_widen_2: number; p_leave_lead: number; p_late_grace: number };

const km = (s: string): number | null => (/^\d+(\.\d{1,3})?$/.test(s.trim()) ? Math.round(Number(s) * 1000) : null);
const whole = (s: string): number | null => (/^\d+$/.test(s.trim()) ? Number(s) : null);
const within = (n: number | null, min: number, max: number): n is number => n !== null && n >= min && n <= max;

/** The same rules as set_dispatch_settings, so the Master sees the problem before saving. */
export const parseDispatchDraft = (d: DispatchDraft): { ok: true; args: DispatchArgs } | { ok: false; problem: DispatchProblem } => {
  const r1 = km(d.radius1Km), r2 = km(d.radius2Km), r3 = km(d.radius3Km);
  if (!within(r1, 500, 50_000) || !within(r2, 500, 50_000) || !within(r3, 500, 50_000)) return { ok: false, problem: 'distance' };
  if (!(r1 < r2 && r2 < r3)) return { ok: false, problem: 'distanceOrder' };
  const w1 = whole(d.widen1Seconds), w2 = whole(d.widen2Seconds);
  if (!within(w1, 30, 540) || !within(w2, 60, 570)) return { ok: false, problem: 'widenRange' };
  if (!(w1 < w2)) return { ok: false, problem: 'widenOrder' };
  const lead = whole(d.leaveLeadMinutes), grace = whole(d.lateGraceMinutes);
  if (!within(lead, 5, 240)) return { ok: false, problem: 'leadRange' };
  if (!within(grace, 1, 60)) return { ok: false, problem: 'graceRange' };
  return { ok: true, args: { p_radius_1: r1, p_radius_2: r2, p_radius_3: r3, p_widen_1: w1, p_widen_2: w2, p_leave_lead: lead, p_late_grace: grace } };
};
