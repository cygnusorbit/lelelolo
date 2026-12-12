import { describe, expect, it } from 'vitest';
import { CUSTOMER_WIDGETS, toInboxItem, toTypographyInput, TypographyRowSchema, visibleWidgets } from './appearance';

describe('home widgets', () => {
  it('uses the built-in list until settings load', () => {
    expect(visibleWidgets(null, CUSTOMER_WIDGETS)).toEqual([...CUSTOMER_WIDGETS]);
  });
  it('keeps the admin order, drops switched-off and unknown widgets', () => {
    const rows = [
      { key: 'coins', enabled: true, sortOrder: 10 },
      { key: 'services', enabled: true, sortOrder: 20 },
      { key: 'nearby', enabled: false, sortOrder: 5 },
      { key: 'from_a_newer_app', enabled: true, sortOrder: 1 },
    ];
    expect(visibleWidgets(rows, CUSTOMER_WIDGETS)).toEqual(['coins', 'services']);
  });
});

describe('inbox rows', () => {
  it('maps a row and treats a chat without messages as empty', () => {
    const id = '00000000-0000-0000-0000-0000000000f1';
    expect(toInboxItem({ conversation_id: id, order_id: null, other_name: 'Shop A', last_body: null, last_has_image: null, last_at: null, unread: 0 }))
      .toEqual({ id, orderId: null, name: 'Shop A', lastText: null, lastHasImage: false, lastAtMs: null, unread: 0 });
  });
});

describe('text settings row', () => {
  it('turns a get_typography row into the names the apps use', () => {
    const row = TypographyRowSchema.parse({ text_scale_pct: 115, font_weight: 'bold', font_family: 'prompt', scope_franchise: null });
    expect(toTypographyInput(row)).toEqual({ textScalePct: 115, weight: 'bold', family: 'prompt' });
  });
  it('a row with missing columns does not parse', () => {
    expect(TypographyRowSchema.safeParse({ text_scale_pct: 100 }).success).toBe(false);
  });
});
