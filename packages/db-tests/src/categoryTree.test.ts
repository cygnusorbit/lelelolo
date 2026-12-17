import { describe, expect, it, beforeAll } from 'vitest';
import { ID, as, errorOf, makeDb } from './harness';

let db: Awaited<ReturnType<typeof makeDb>>;
beforeAll(async () => { db = await makeDb(); });

type Group = { id: string; name: string; sort_order: number };
type Cat = { id: string; name: string; group_id: string; group_name: string; sort_order: number };
const groups = () => as<Group>(db, ID.master, 'select id, name, sort_order from category_groups order by sort_order');
const cats = () => as<Cat>(db, ID.master, 'select id, name, group_id, group_name, sort_order from categories order by sort_order');
const q = (s: string) => s.replace(/'/g, "''");

describe('category groups', () => {
  it('every existing category belongs to a real group and group_name is a copy of its name', async () => {
    const g = await groups();
    for (const c of await cats()) expect(g.find((x) => x.id === c.group_id)?.name).toBe(c.group_name);
  });
  it('an insert that only names a group finds or creates it (older code keeps working)', async () => {
    await as(db, ID.master, `insert into categories (group_name, name) values ('Brand new group', 'Thing one')`);
    const c = (await cats()).find((x) => x.name === 'Thing one')!;
    expect((await groups()).find((x) => x.id === c.group_id)?.name).toBe('Brand new group');
  });
  it('the Master can add a group and a category; a category cannot repeat in a group', async () => {
    const gid = (await as<{ v: string }>(db, ID.master, `select public.add_category_group('Test group') as v`))[0]!.v;
    await as(db, ID.master, `select public.add_category('${gid}', 'Alpha')`);
    expect(await errorOf(db, ID.master, `select public.add_category('${gid}', ' alpha ')`)).toContain('already has this category');
    expect(await errorOf(db, ID.master, `select public.add_category_group('test GROUP')`)).toContain('already exists');
    expect(await errorOf(db, ID.master, `select public.add_category('${gid}', 'x')`)).toContain('2 to 60');
  });
  it('adding from the preset list puts the category in its own preset group, once', async () => {
    const pre = (await as<{ id: string }>(db, ID.master, `select id from category_presets where name = 'Photographer'`))[0]!.id;
    await as(db, ID.master, `select public.add_category_from_preset('${pre}')`);
    const c = (await cats()).find((x) => x.name === 'Photographer')!;
    expect(c.group_name).toBe('Tech & media');
    expect(await errorOf(db, ID.master, `select public.add_category_from_preset('${pre}')`)).toContain('already has this category');
  });
  it('renaming a group updates the copied group_name of its categories', async () => {
    const c = (await cats()).find((x) => x.name === 'Photographer')!;
    await as(db, ID.master, `select public.rename_category_group('${c.group_id}', 'Tech and media')`);
    expect((await cats()).find((x) => x.id === c.id)!.group_name).toBe('Tech and media');
  });
  it('save_category_order reorders groups, moves a category to another group and numbers everything 1..n', async () => {
    const g = await groups(); const c = await cats();
    const reversed = [...g].reverse();
    const moved = c[0]!;
    const target = reversed[0]!.id;
    const tree = reversed.map((x) => ({ group: x.id, categories: c.filter((y) => y.group_id === x.id && y.id !== moved.id).map((y) => y.id).concat(x.id === target ? [moved.id] : []) }));
    await as(db, ID.master, `select public.save_category_order('${q(JSON.stringify(tree))}'::jsonb)`);
    expect((await groups()).map((x) => x.id)).toEqual(reversed.map((x) => x.id));
    const after = await cats();
    expect(after.find((x) => x.id === moved.id)!.group_id).toBe(target);
    expect(after.map((x) => x.sort_order)).toEqual(after.map((_, i) => i + 1));
  });
  it('save_category_order refuses a list that leaves something out', async () => {
    const g = await groups();
    const tree = g.map((x) => ({ group: x.id, categories: [] as string[] }));
    expect(await errorOf(db, ID.master, `select public.save_category_order('${q(JSON.stringify(tree))}'::jsonb)`)).toContain('out of date');
  });
  it('a group can be deleted only when empty; a category in use can only be hidden', async () => {
    const gid = (await as<{ v: string }>(db, ID.master, `select public.add_category_group('Empty one') as v`))[0]!.v;
    const cid = (await as<{ v: string }>(db, ID.master, `select public.add_category('${gid}', 'Temp thing') as v`))[0]!.v;
    expect(await errorOf(db, ID.master, `select public.delete_category_group('${gid}')`)).toContain('first');
    await as(db, ID.master, `select public.delete_category('${cid}')`);
    await as(db, ID.master, `select public.delete_category_group('${gid}')`);
    const used = (await as<{ category_id: string }>(db, ID.master, 'select category_id from vendors limit 1'))[0]?.category_id;
    if (used) expect(await errorOf(db, ID.master, `select public.delete_category('${used}')`)).toContain('in use');
  });
  it('only the Master can change categories or read the preset list', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) {
      expect(await errorOf(db, who, `select public.add_category_group('Nope group')`)).toContain('only the Master');
    }
    expect(await errorOf(db, 'anon', `select public.add_category_group('Nope group')`)).not.toBeNull();
    expect(await as(db, ID.staffA, 'select id from category_presets')).toHaveLength(0);
    expect((await as(db, ID.custA, 'select id from category_groups')).length).toBeGreaterThan(0);
  });
});
