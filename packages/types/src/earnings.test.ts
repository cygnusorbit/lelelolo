import { describe, expect, it } from 'vitest';
import { barHeights, daysAgo, isHexColour, parsePalette, readableOn, toCustomerView, toMyPro, EarningsRowSchema } from './earnings';
import { friendlyOrderError } from './orderView';

describe('earnings helpers', () => {
  it('scales bars to the tallest day and never divides by zero', () => {
    expect(barHeights([0, 50, 100])).toEqual([0, 0.5, 1]);
    expect(barHeights([0, 0])).toEqual([0, 0]);
    expect(barHeights([])).toEqual([]);
    expect(barHeights([-5, 10])).toEqual([0, 1]);
  });
  it('counts whole days, never below zero', () => {
    expect(daysAgo(0, 86_400_000 * 3 + 5)).toBe(3);
    expect(daysAgo(10, 5)).toBe(0);
  });
  it('reads the earnings row and the customer row', () => {
    const t = { jobs: 1, amounts: [{ currency: 'THB', amount_minor: 100 }] };
    expect(EarningsRowSchema.safeParse({ today: t, week: t, month: t, total: t, cancelled_month: 0, currency: 'THB', pro: true, visits_month: 0, days: [], best_sellers: [] }).success).toBe(true);
    expect(EarningsRowSchema.safeParse({ today: t }).success).toBe(false);
    expect(toCustomerView({ customer_id: 'c', name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 500 }], last_order_at: '2026-01-02T00:00:00Z', last_reminder_at: null, can_remind: true }))
      .toEqual({ id: 'c', name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 500 }], lastOrderMs: Date.parse('2026-01-02T00:00:00Z'), canRemind: true });
  });
  it('reads the plan', () => {
    expect(toMyPro({ pro: false, everyone_pro: false, pro_until: '2026-02-01T00:00:00Z', theme_color: null, palette: ['#1494b8'] })).toEqual({ pro: false, everyoneFree: false, untilMs: Date.parse('2026-02-01T00:00:00Z'), themeColor: null, palette: ['#1494b8'] });
    expect(toMyPro({ pro: true, everyone_pro: true, pro_until: null, theme_color: null, palette: [] }).untilMs).toBeNull();
  });
  it('checks colours and reads the palette box', () => {
    expect(isHexColour('#1494b8')).toBe(true);
    expect(isHexColour('1494b8')).toBe(false);
    expect(parsePalette('#1494B8, #e11d48\n#1494b8')).toEqual({ ok: true, colours: ['#1494b8', '#e11d48'] });
    expect(parsePalette('red')).toEqual({ ok: false });
    expect(parsePalette('  ')).toEqual({ ok: false });
    expect(parsePalette(Array.from({ length: 13 }, (_, i) => `#00000${(i + 1).toString(16).padStart(1, '0')}`.slice(0, 7).padEnd(7, '0')).join(' ')).ok).toBe(false);
  });
  it('picks a readable text colour', () => {
    expect(readableOn('#ffffff')).toBe('#000000');
    expect(readableOn('#0f172a')).toBe('#ffffff');
    expect(readableOn('nope')).toBe('#ffffff');
  });
  it('turns the new database messages into plain words', () => {
    const msgs = ['this is a Pro feature', 'this person is not your customer yet', 'you reminded this person recently', 'this person cannot be reminded', 'that colour is not allowed', 'Pro end date must be in the future, within 3 years', 'boost must be 0 to 50 percent', 'colours look like #1494b8', 'give 1 to 12 colours', 'choose whether everyone is Pro', 'only providers can see earnings', 'only providers can see customers', 'only providers can send reminders', 'only providers can set a shop colour', 'only providers have a plan'];
    const unknown = friendlyOrderError('something else entirely');
    for (const m of msgs) expect(friendlyOrderError(m), m).not.toBe(unknown);
    expect(friendlyOrderError('this is a Pro feature')).toMatch(/Pro/);
  });
});
