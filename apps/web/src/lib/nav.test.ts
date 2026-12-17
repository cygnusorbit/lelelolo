import { describe, expect, it } from 'vitest';
import { NAV, activeHref, groupNav, parseCollapsed } from './nav';

describe('menu groups', () => {
  it('the Master sees every link once, in groups, with the franchise groups labelled apart', () => {
    const groups = groupNav('master');
    expect(groups.flatMap((g) => g.items.map((i) => i.href)).sort()).toEqual(NAV.map((i) => i.href).sort());
    expect(groups.map((g) => g.label)).toEqual(['General', 'People and places', 'Catalogue and pricing', 'Money', 'Look and feel', 'Orders and safety', 'Growth',
      'Franchise · My franchise', 'Franchise · Vendors', 'Franchise · Look and brand', 'Franchise · Growth', 'Franchise · Safety']);
    expect(groups.find((g) => g.label === 'Look and feel')?.items.map((i) => i.href)).toContain('/settings/theme');
    expect(new Set(groups.map((g) => g.key)).size).toBe(groups.length);
  });
  it('franchise staff see only franchise groups, with plain names', () => {
    const groups = groupNav('franchise');
    expect(groups.map((g) => g.label)).toEqual(['My franchise', 'Vendors', 'Look and brand', 'Growth', 'Safety']);
    expect(groups.find((g) => g.label === 'Look and brand')?.items.map((i) => i.href)).toContain('/settings/theme');
    expect(groups.flatMap((g) => g.items).every((i) => i.area === 'franchise' || i.area === 'staff')).toBe(true);
  });
  it('people without access see no groups', () => {
    for (const role of ['vendor', 'customer', 'affiliate', 'driver', null] as const) expect(groupNav(role)).toEqual([]);
  });
  it('every group has a link and no address is listed twice', () => {
    expect(groupNav('master').every((g) => g.items.length > 0)).toBe(true);
    expect(new Set(NAV.map((i) => i.href)).size).toBe(NAV.length);
  });
});

describe('the current page', () => {
  it('picks the most specific link', () => {
    expect(activeHref('/admin')).toBe('/admin');
    expect(activeHref('/admin/billing')).toBe('/admin/billing');
    expect(activeHref('/admin/billing/')).toBe('/admin/billing');
    expect(activeHref('/franchise/pro')).toBe('/franchise/pro');
    expect(activeHref('/franchise')).toBe('/franchise');
    expect(activeHref('/admin/affiliates/detail')).toBe('/admin/affiliates');
    expect(activeHref('/settings/theme')).toBe('/settings/theme');
    expect(activeHref('/login')).toBeNull();
    expect(activeHref(null)).toBeNull();
  });
});

describe('remembered collapsed groups', () => {
  it('reads a saved list and ignores anything else', () => {
    expect(parseCollapsed('["master:Money","franchise:Growth"]')).toEqual(['master:Money', 'franchise:Growth']);
    for (const bad of [null, '', 'nope', '{"a":1}', '"x"', '[1,2]']) expect(parseCollapsed(bad)).toEqual(bad === '[1,2]' ? [] : []);
  });
});
