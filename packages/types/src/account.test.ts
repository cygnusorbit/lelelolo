import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, setActiveTranslator, translate } from '@lelelolo/i18n';
import { dialable, initialOf, placeProblem, profileProblem, sortPlaces, sosMessage, toPromoView, type PromoRow, type SavedPlace } from './account';
import { LeaderRowSchema } from './rewardView';

const P = (id: string, kind: SavedPlace['kind'], label: string): SavedPlace => ({ id, kind, label, address: '', note: '', location: { lat: 13.7, lng: 100.5 } });
afterEach(() => setActiveTranslator('en', createTranslator('en')));

describe('account helpers', () => {
  it('checks the profile like the database does', () => {
    expect(profileProblem({ name: 'Somchai', email: 'a@b.co', preferredPayment: null })).toBeNull();
    expect(profileProblem({ name: '', email: '', preferredPayment: 'cash' })).toBeNull();
    expect(profileProblem({ name: 'x'.repeat(61), email: '', preferredPayment: null })).toBe('err.nameBad');
    expect(profileProblem({ name: 'A', email: 'nope', preferredPayment: null })).toBe('err.email');
    expect(initialOf(' somchai')).toBe('S');
    expect(initialOf(null)).toBe('');
  });
  it('checks a place and keeps one Home and one Work', () => {
    const places = [P('1', 'home', 'Home')];
    const draft = { id: null, kind: 'home' as const, label: 'Condo', address: '', note: '', location: { lat: 1, lng: 1 } };
    expect(placeProblem(draft, places)).toBe('place.err.homeTaken');
    expect(placeProblem({ ...draft, id: '1' }, places)).toBeNull();
    expect(placeProblem({ ...draft, kind: 'other', label: ' ' }, places)).toBe('place.err.name');
    expect(placeProblem({ ...draft, kind: 'other', location: null }, places)).toBe('place.err.location');
  });
  it('sorts Home, Work, then the rest by name', () => {
    expect(sortPlaces([P('a', 'other', 'Zoo'), P('b', 'work', 'Office'), P('c', 'other', 'Gym'), P('d', 'home', 'Home')]).map((p) => p.id)).toEqual(['d', 'b', 'c', 'a']);
  });
  it('writes the SOS text with a map link when the location is known; numbers become dialable', () => {
    expect(sosMessage('Somchai', { lat: 13.756331, lng: 100.501762 }, translate)).toContain('https://maps.google.com/?q=13.75633,100.50176');
    expect(sosMessage(null, null, translate)).not.toContain('http');
    expect(dialable('+66 81-234 5678')).toBe('+66812345678');
  });
  it('shows a promo in the phone\'s language', () => {
    const row: PromoRow = { id: '00000000-0000-4000-8000-000000000001', franchise_id: null, title_en: 'Hi', body_en: 'b', action: 'rewards', category_id: null, starts_at: '', ends_at: null, sort_order: 0, active: true, placement: 'promo', picture_en_path: '00000000-0000-4000-8000-000000000001/en-1.png', picture_th_path: null };
    expect(toPromoView(row).title).toBe('Hi');
    expect(toPromoView(row).picturePath).toBe('00000000-0000-4000-8000-000000000001/en-1.png'); // no Thai picture: the English one
    setActiveTranslator('th', createTranslator('th'));
    expect(toPromoView(row).title).toBe('Hi'); // Thai text comes from translations, not from the promo itself
    expect(toPromoView({ ...row, picture_th_path: 'th.png' }).picturePath).toBe('th.png');
  });
});

describe('LeaderRowSchema', () => {
  it('reads a leaderboard row and turns stars sent as text into a number', () => {
    const row = LeaderRowSchema.parse({ place: 1, vendor_id: '11111111-1111-4111-8111-111111111111', shop_name: 'Fix It', stars: '4.8', review_count: 12 });
    expect(row.stars).toBe(4.8);
    expect(LeaderRowSchema.safeParse({ place: 1, vendor_id: 'x', shop_name: 'a', stars: 5, review_count: 1 }).success).toBe(false);
  });
});
