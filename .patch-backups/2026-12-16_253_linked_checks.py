"""Patch 253 (smart fields, phase 3): linked date checks. Promo First day / Ends on, Sponsored First day / Last day and Pro until are real date pickers and say what is wrong when the pair does not fit. (The price pair, discount below the normal price, comes with the discount price in migration 0073.)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("253_linked_checks")

p.create("packages/types/src/dateRange.ts", r"""import { translate } from '@lelelolo/i18n';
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
""")
p.replace_once("packages/types/src/index.ts", "export * from './fieldKinds';", "export * from './fieldKinds';\nexport * from './dateRange';")
p.replace_once("packages/i18n/src/messages/en.ts", "  'field.err.url': 'Enter a web address starting with https://',", """  'field.err.url': 'Enter a web address starting with https://',
  'field.err.date': 'Pick a real date',
  'field.err.dateRange': 'The last day must be on or after the first day',
  'field.err.datePast': 'The date must be today or later',
  'field.err.dateFar': 'The date must be within {{n}} years',""")
p.replace_once("packages/i18n/src/messages/th.ts", "  'field.err.url': 'กรอกเว็บไซต์ที่ขึ้นต้นด้วย https://',", """  'field.err.url': 'กรอกเว็บไซต์ที่ขึ้นต้นด้วย https://',
  'field.err.date': 'เลือกวันที่ที่มีอยู่จริง',
  'field.err.dateRange': 'วันสุดท้ายต้องเป็นวันเดียวกับหรือหลังวันแรก',
  'field.err.datePast': 'วันที่ต้องเป็นวันนี้หรือหลังจากนี้',
  'field.err.dateFar': 'วันที่ต้องอยู่ภายใน {{n}} ปี',""")

# Promo editor: date pickers, live message, save off while the pair is wrong
P = "apps/web/src/components/PromoEditor.tsx"
p.replace_once(P, "import { promoActions, type PromoAction, type PromoRow } from '@lelelolo/types';", "import { dayRangeProblem, promoActions, type PromoAction, type PromoRow } from '@lelelolo/types';")
p.replace_once(P, '<Field label="First day (empty = today)" value={draft.starts} onChange={(v) => set({ starts: v })} placeholder="2026-12-31" maxLength={10} />', '<Field label="First day (empty = today)" type="date" value={draft.starts} onChange={(v) => set({ starts: v })} />')
p.replace_once(P, '<Field label="Ends on (empty = no end)" value={draft.ends} onChange={(v) => set({ ends: v })} placeholder="2027-01-31" maxLength={10} />', '<Field label="Ends on (empty = no end)" type="date" value={draft.ends} onChange={(v) => set({ ends: v })} />')
p.replace_once(P, "          {problem ? <Notice kind=\"error\">{problem}</Notice> : null}\n", "          {problem ?? dayRangeProblem(draft.starts, draft.ends) ? <Notice kind=\"error\">{problem ?? dayRangeProblem(draft.starts, draft.ends)}</Notice> : null}\n")
p.replace_once(P, "onClick={() => { void save(); }} disabled={busy} />", "onClick={() => { void save(); }} disabled={busy || dayRangeProblem(draft.starts, draft.ends) !== null} />")

# Sponsored vendors
R = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(R, "import { Shell } from '../../../components/Shell';", "import { dayRangeProblem } from '@lelelolo/types';\nimport { Shell } from '../../../components/Shell';")
p.replace_once(R, '<Field label="First day" value={sponsorStart} onChange={setSponsorStart} placeholder="2026-12-31" maxLength={10} />', '<Field label="First day" type="date" value={sponsorStart} onChange={setSponsorStart} />')
p.replace_once(R, '<Field label="Last day" value={sponsorEnd} onChange={setSponsorEnd} placeholder="2027-01-31" maxLength={10} />', '<Field label="Last day" type="date" value={sponsorEnd} onChange={setSponsorEnd} />')
p.replace_once(R, "disabled={busy || sponsorVendor === '' || !isDay(sponsorStart) || !isDay(sponsorEnd)} />\n        </Row>", "disabled={busy || sponsorVendor === '' || !isDay(sponsorStart) || !isDay(sponsorEnd) || dayRangeProblem(sponsorStart, sponsorEnd) !== null} />\n        </Row>\n        {dayRangeProblem(sponsorStart, sponsorEnd) ? <Notice kind=\"error\">{dayRangeProblem(sponsorStart, sponsorEnd)}</Notice> : null}")

# Pro until
Q = "apps/web/src/components/ProRoster.tsx"
p.replace_once(Q, "import { endOfLocalDayIso, ProRosterSchema } from '@lelelolo/types';", "import { endOfLocalDayIso, futureDayProblem, ProRosterSchema } from '@lelelolo/types';")
p.replace_once(Q, "  const list = roster.data ?? [];\n", "  const list = roster.data ?? [];\n  const untilProblem = futureDayProblem(until, 3);\n")
p.replace_once(Q, "disabled={busy || vendor === '' || until === ''} />", "disabled={busy || vendor === '' || until === '' || untilProblem !== null} />")
p.replace_once(Q, "      </Row>\n      <Table\n        head={['Vendor', 'Pro now', 'Pro until']}", "      </Row>\n      {untilProblem ? <Notice kind=\"error\">{untilProblem}</Notice> : null}\n      <Table\n        head={['Vendor', 'Pro now', 'Pro until']}")

p.create("packages/types/src/dateRange.test.ts", r"""import { afterEach, describe, expect, it } from 'vitest';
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
"""
)
p.apply()
