import { describe, expect, it } from 'vitest';
import { buildTree, moveCategory, moveGroup, sameOrder, shiftCategory, shiftGroup, treeToPayload } from './categoryTree';

const groups = [{ id: 'g2', name: 'Health', sort_order: 2 }, { id: 'g1', name: 'Home', sort_order: 1 }];
const cats = [
  { id: 'c3', name: 'Dentist', icon: null, group_id: 'g2', sort_order: 3 },
  { id: 'c2', name: 'Cleaning', icon: null, group_id: 'g1', sort_order: 2 },
  { id: 'c1', name: 'Plumbing', icon: 'water-outline', group_id: 'g1', sort_order: 1 },
];
const tree = buildTree(groups, cats);
const ids = (t: typeof tree) => t.map((g) => `${g.id}:${g.categories.map((c) => c.id).join(',')}`);

describe('category tree', () => {
  it('builds groups and categories in their saved order', () => {
    expect(ids(tree)).toEqual(['g1:c1,c2', 'g2:c3']);
  });
  it('moves a group before another, or to the end', () => {
    expect(ids(moveGroup(tree, 'g2', 'g1'))).toEqual(['g2:c3', 'g1:c1,c2']);
    expect(ids(moveGroup(tree, 'g1', null))).toEqual(['g2:c3', 'g1:c1,c2']);
    expect(ids(moveGroup(tree, 'g1', 'g1'))).toEqual(ids(tree));
  });
  it('shifts a group by one place and stops at the ends', () => {
    expect(ids(shiftGroup(tree, 'g1', 1))).toEqual(['g2:c3', 'g1:c1,c2']);
    expect(ids(shiftGroup(tree, 'g1', -1))).toEqual(ids(tree));
  });
  it('moves a category inside its group and into another group', () => {
    expect(ids(moveCategory(tree, 'c2', 'g1', 'c1'))).toEqual(['g1:c2,c1', 'g2:c3']);
    expect(ids(moveCategory(tree, 'c2', 'g2', null))).toEqual(['g1:c1', 'g2:c3,c2']);
    expect(ids(moveCategory(tree, 'c1', 'g2', 'c3'))).toEqual(['g1:c2', 'g2:c1,c3']);
  });
  it('moving into an empty group works, and an unknown group changes nothing', () => {
    const withEmpty = [...tree, { id: 'g3', name: 'Pets', categories: [] }];
    expect(ids(moveCategory(withEmpty, 'c3', 'g3', null))).toEqual(['g1:c1,c2', 'g2:', 'g3:c3']);
    expect(ids(moveCategory(tree, 'c3', 'nope', null))).toEqual(ids(tree));
  });
  it('shifts a category by one place inside its group', () => {
    expect(ids(shiftCategory(tree, 'c1', 1))).toEqual(['g1:c2,c1', 'g2:c3']);
    expect(ids(shiftCategory(tree, 'c1', -1))).toEqual(ids(tree));
  });
  it('does not change the tree it was given', () => {
    const before = JSON.stringify(tree);
    moveCategory(tree, 'c1', 'g2', null); moveGroup(tree, 'g2', 'g1'); shiftCategory(tree, 'c1', 1);
    expect(JSON.stringify(tree)).toBe(before);
  });
  it('makes the payload for the database and tells whether the order changed', () => {
    expect(treeToPayload(tree)).toEqual([{ group: 'g1', categories: ['c1', 'c2'] }, { group: 'g2', categories: ['c3'] }]);
    expect(sameOrder(tree, buildTree(groups, cats))).toBe(true);
    expect(sameOrder(tree, moveGroup(tree, 'g2', 'g1'))).toBe(false);
  });
});
