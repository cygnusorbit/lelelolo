import { describe, expect, it } from 'vitest';
import { friendlyOrderError } from './orderView';
import { BrandRowSchema, lineChatUrl, parseBrandDraft, routingPosition, subdomainProblem, toBrand, toBrandDraft } from './brand';
import { openRing, parseTerritory, pointInRing, ringProblem, type LatLng } from './territory';

const square: LatLng[] = [[13.5, 100.3], [13.5, 100.8], [14, 100.8], [14, 100.3]];

describe('brand', () => {
  it('reads a brand row', () => {
    const row = BrandRowSchema.parse({ franchise_id: 'f1', display_name: 'Home Pros', logo_path: 'f1/logo.png', line_handle: 'homepros' });
    expect(toBrand(row)).toEqual({ franchiseId: 'f1', displayName: 'Home Pros', logoPath: 'f1/logo.png', lineHandle: 'homepros' });
    expect(BrandRowSchema.safeParse({ franchise_id: 1 }).success).toBe(false);
  });
  it('builds the LINE chat link with one @', () => {
    expect(lineChatUrl('homepros')).toBe('https://line.me/R/ti/p/@homepros');
    expect(lineChatUrl('@homepros')).toBe('https://line.me/R/ti/p/@homepros');
  });
  it('checks the brand form like the database does', () => {
    const base = { displayName: ' Home Pros ', lineHandle: '@homepros', inviteEn: ' hi ', inviteTh: '' };
    expect(parseBrandDraft(base)).toEqual({ ok: true, args: { p_display_name: 'Home Pros', p_line_handle: 'homepros', p_invite_en: 'hi', p_invite_th: '' } });
    expect(parseBrandDraft({ ...base, displayName: 'x'.repeat(61) })).toEqual({ ok: false, problem: 'name' });
    expect(parseBrandDraft({ ...base, lineHandle: 'a b' })).toEqual({ ok: false, problem: 'line' });
    expect(parseBrandDraft({ ...base, lineHandle: 'ab' })).toEqual({ ok: false, problem: 'line' });
    expect(parseBrandDraft({ ...base, inviteTh: 'x'.repeat(401) })).toEqual({ ok: false, problem: 'invite' });
    expect(parseBrandDraft({ ...base, lineHandle: '' }).ok).toBe(true);
  });
  it('turns stored values into a form and back', () => {
    expect(toBrandDraft({ display_name: null, line_handle: 'a1b', invite_template_en: null, invite_template_th: 'ไทย' })).toEqual({ displayName: '', lineHandle: 'a1b', inviteEn: '', inviteTh: 'ไทย' });
  });
  it('checks the web address', () => {
    expect(subdomainProblem('')).toBeNull();
    expect(subdomainProblem(' Sukhumvit ')).toBeNull();
    expect(subdomainProblem('a')).toBe('format');
    expect(subdomainProblem('-ab')).toBe('format');
    expect(subdomainProblem('has space')).toBe('format');
    expect(subdomainProblem('www')).toBe('reserved');
  });
  it('rounds the routing position to two decimals', () => {
    expect(routingPosition({ lat: 13.756331, lng: 100.501762 })).toEqual({ lat: 13.76, lng: 100.5 });
  });
});

describe('territory helpers', () => {
  it('reads stored rings and rejects anything else', () => {
    expect(parseTerritory([[1, 2], [3, 4], [5, 6]])).toEqual([[1, 2], [3, 4], [5, 6]]);
    expect(parseTerritory(null)).toBeNull();
    expect(parseTerritory({ a: 1 })).toBeNull();
    expect(parseTerritory([[1, 2, 3]])).toBeNull();
    expect(parseTerritory([['a', 2]])).toBeNull();
  });
  it('drops a repeated closing point', () => {
    expect(openRing([...square, [13.5, 100.3]])).toHaveLength(4);
    expect(openRing(square)).toHaveLength(4);
  });
  it('explains why a ring is refused, in the same order as the database', () => {
    expect(ringProblem(square)).toBeNull();
    expect(ringProblem([[1, 2], [3, 4]])).toBe('count');
    expect(ringProblem([[1, 2], [91, 4], [5, 6]])).toBe('range');
    expect(ringProblem([[13.5, 100.3], [13.5, 100.3], [14, 100.8], [14, 100.3]])).toBe('duplicate');
    expect(ringProblem([[13.5, 100.3], [13.6, 100.4], [13.7, 100.5]])).toBe('line');
    expect(ringProblem([[13.5, 100.3], [13.7, 100.5], [13.7, 100.3], [13.5, 100.5]])).toBe('crossing');
  });
  it('tells inside, border and outside apart', () => {
    expect(pointInRing([13.75, 100.5], square)).toBe(1);
    expect(pointInRing([13.5, 100.5], square)).toBe(0);
    expect(pointInRing([13.5, 100.3], square)).toBe(0);
    expect(pointInRing([15, 100.5], square)).toBe(-1);
    expect(pointInRing([13.75, 101], square)).toBe(-1);
  });
});

describe('database messages for brand and territory', () => {
  it('shows the franchise that is in the way', () => {
    expect(friendlyOrderError('territory overlaps the territory of Chiang Mai')).toMatch(/overlaps the area of Chiang Mai/);
  });
  it.each([
    ['territory: the border crosses itself', /cannot be saved/],
    ['web address is already used', /already used/],
    ['web address is not allowed', /not allowed/],
    ['LINE account looks wrong', /LINE account/],
    ['display name is too long', /too long/],
    ['invite message is too long', /too long/],
    ['logo path is not allowed', /logo/],
  ])('explains "%s"', (message, shown) => {
    expect(friendlyOrderError(message)).toMatch(shown);
  });
});
