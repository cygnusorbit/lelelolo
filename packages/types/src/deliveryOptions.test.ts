import { describe, expect, it } from 'vitest';
import { deliveryFacts, deliveryProblem, readDeliveryDraft, toDeliveryDraft, type DeliverySettings } from './delivery';
import { cartKey, choicesComplete, choiceTitles, extrasMinor, pickChoice, quantityOf, readGroupDrafts, toGroupDrafts, toOptionGroups, withQuantity } from './options';

const S: DeliverySettings = { currency: 'THB', mode: 'distance', feeMinor: 2000, perKmMinor: 850, freeOverMinor: 50000, limitM: 7500, minOrderMinor: 10000 };
describe('delivery fee form', () => {
  it('reads back what was saved', () => {
    const d = toDeliveryDraft(S, 'THB');
    expect(d).toEqual({ mode: 'distance', fee: '20.00', perKm: '8.50', freeOver: '500.00', limitKm: '7.5', minOrder: '100.00' });
    expect(readDeliveryDraft(d, 'THB')).toEqual({ ok: true, settings: S });
  });
  it('amounts typed in another currency are never offered as the new ones', () => {
    expect(toDeliveryDraft(S, 'USD')).toEqual({ mode: 'distance', fee: '', perKm: '', freeOver: '', limitKm: '7.5', minOrder: '' });
  });
  it('uses the decimals of the currency and refuses bad input', () => {
    const d = { mode: 'fixed' as const, fee: '300', perKm: 'x', freeOver: '', limitKm: '', minOrder: '' };
    expect(readDeliveryDraft(d, 'JPY')).toEqual({ ok: true, settings: { currency: 'JPY', mode: 'fixed', feeMinor: 300, perKmMinor: 0, freeOverMinor: null, limitM: null, minOrderMinor: 0 } });
    expect(readDeliveryDraft({ ...d, fee: '3.5' }, 'JPY')).toEqual({ ok: false, problem: 'field.err.money' });
    expect(readDeliveryDraft({ ...d, limitKm: '900' }, 'JPY')).toEqual({ ok: false, problem: 'dlv.err.limit' });
  });
  it('is described in plain words', () => {
    expect(deliveryFacts(S)).toEqual(['Delivery fee ฿20 + ฿8.50 per km', 'Free delivery over ฿500', 'Delivers up to 7.5 km', 'Minimum order ฿100']);
    expect(deliveryFacts({ ...S, mode: 'fixed', feeMinor: 0, freeOverMinor: null, limitM: null, minOrderMinor: 0 })).toEqual(['Free delivery']);
    expect(deliveryProblem({ status: 'below_minimum', currency: 'JPY', feeMinor: 300, minOrderMinor: 2000, limitM: null })).toBe('The minimum order for delivery is ¥2,000.');
    expect(deliveryProblem({ status: 'ok', currency: 'JPY', feeMinor: 300, minOrderMinor: 0, limitM: null })).toBeNull();
  });
});

const id = (n: number) => `00000000-0000-4000-8000-00000000000${n}`;
const groups = toOptionGroups([
  { id: id(2), title: 'Extras', pick: 'several', sort: 1, offer_option_choices: [{ id: id(5), title: 'Egg', extra_minor: 1000, available: true, sort: 0 }] },
  { id: id(1), title: 'Size', pick: 'one', sort: 0, offer_option_choices: [{ id: id(4), title: 'Large', extra_minor: 2000, available: true, sort: 1 }, { id: id(3), title: 'Small', extra_minor: 0, available: true, sort: 0 }] },
]);
describe('options', () => {
  it('pick one replaces, pick several adds and removes', () => {
    const [size, extras] = groups;
    let p = pickChoice(size!, id(3), []);
    expect(choicesComplete(groups, [])).toBe(false);
    p = pickChoice(size!, id(4), p);
    p = pickChoice(extras!, id(5), p);
    expect(p).toEqual([id(4), id(5)]);
    expect(choicesComplete(groups, p)).toBe(true);
    expect(extrasMinor(groups, p)).toBe(3000);
    expect(choiceTitles(groups, p)).toBe('Large, Egg');
    expect(pickChoice(extras!, id(5), p)).toEqual([id(4)]);
  });
  it('the same item with other choices is another line of the cart', () => {
    let cart = withQuantity([], id(9), [id(4), id(5)], 1);
    cart = withQuantity(cart, id(9), [id(3)], 2);
    expect(quantityOf(cart, id(9), [id(5), id(4)])).toBe(1);
    expect(cart).toHaveLength(2);
    expect(withQuantity(cart, id(9), [id(3)], 0)).toHaveLength(1);
    expect(withQuantity([], id(9), [], 500)[0]!.quantity).toBe(99);
    expect(cartKey(id(9), [])).toBe(id(9));
  });
  it('the form reads back what was saved, and drops old extra prices after a currency change', () => {
    const drafts = toGroupDrafts(groups, 'THB');
    expect(drafts[0]).toEqual({ title: 'Size', pick: 'one', choices: [{ title: 'Small', extra: '', available: true }, { title: 'Large', extra: '20.00', available: true }] });
    const read = readGroupDrafts(drafts, 'THB');
    expect(read.ok && read.groups[0]!.choices[1]).toEqual({ title: 'Large', extraMinor: 2000, available: true });
    expect(toGroupDrafts(groups, 'USD', false)[0]!.choices[1]!.extra).toBe('');
  });
  it('says what is missing', () => {
    const c = { title: 'A', extra: '', available: true };
    expect(readGroupDrafts([{ title: '', pick: 'one', choices: [c] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.groupName' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ title: '', extra: '', available: true }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.choices' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ title: '', extra: '5', available: true }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.choiceName' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ ...c, available: false }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.oneAvailable' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ ...c, extra: 'x' }] }], 'THB')).toEqual({ ok: false, problem: 'field.err.money' });
  });
});
