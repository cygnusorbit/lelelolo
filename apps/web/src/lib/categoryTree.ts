/** The Categories list as the pop-up edits it: groups in order, each with its categories in order. Pure functions, so they can be tested. */
export type TreeCategory = { id: string; name: string; icon: string | null };
export type TreeGroup = { id: string; name: string; categories: TreeCategory[] };
export type GroupInput = { id: string; name: string; sort_order: number };
export type CategoryInput = { id: string; name: string; icon: string | null; group_id: string; sort_order: number };

export const buildTree = (groups: readonly GroupInput[], cats: readonly CategoryInput[]): TreeGroup[] =>
  [...groups].sort((a, b) => a.sort_order - b.sort_order).map((g) => ({
    id: g.id, name: g.name,
    categories: cats.filter((c) => c.group_id === g.id).sort((a, b) => a.sort_order - b.sort_order).map((c) => ({ id: c.id, name: c.name, icon: c.icon })),
  }));

/** Moves group `id` to just before group `beforeId` (null = to the end). */
export const moveGroup = (tree: readonly TreeGroup[], id: string, beforeId: string | null): TreeGroup[] => {
  const moving = tree.find((g) => g.id === id);
  if (!moving || id === beforeId) return [...tree];
  const rest = tree.filter((g) => g.id !== id);
  const at = beforeId === null ? rest.length : rest.findIndex((g) => g.id === beforeId);
  if (at < 0) return [...tree];
  return [...rest.slice(0, at), moving, ...rest.slice(at)];
};

/** Moves a group up (-1) or down (+1) by one place. */
export const shiftGroup = (tree: readonly TreeGroup[], id: string, delta: -1 | 1): TreeGroup[] => {
  const i = tree.findIndex((g) => g.id === id);
  const j = i + delta;
  if (i < 0 || j < 0 || j >= tree.length) return [...tree];
  const next = [...tree];
  [next[i], next[j]] = [next[j]!, next[i]!];
  return next;
};

/** Moves category `id` into group `toGroupId`, just before category `beforeId` (null = to the end of that group). */
export const moveCategory = (tree: readonly TreeGroup[], id: string, toGroupId: string, beforeId: string | null): TreeGroup[] => {
  const moving = tree.flatMap((g) => g.categories).find((c) => c.id === id);
  if (!moving || !tree.some((g) => g.id === toGroupId) || id === beforeId) return tree.map((g) => ({ ...g, categories: [...g.categories] }));
  return tree.map((g) => {
    const without = g.categories.filter((c) => c.id !== id);
    if (g.id !== toGroupId) return { ...g, categories: without };
    const at = beforeId === null ? without.length : without.findIndex((c) => c.id === beforeId);
    const index = at < 0 ? without.length : at;
    return { ...g, categories: [...without.slice(0, index), moving, ...without.slice(index)] };
  });
};

/** Moves a category up (-1) or down (+1) by one place inside its own group. */
export const shiftCategory = (tree: readonly TreeGroup[], id: string, delta: -1 | 1): TreeGroup[] =>
  tree.map((g) => {
    const i = g.categories.findIndex((c) => c.id === id);
    const j = i + delta;
    if (i < 0 || j < 0 || j >= g.categories.length) return { ...g, categories: [...g.categories] };
    const next = [...g.categories];
    [next[i], next[j]] = [next[j]!, next[i]!];
    return { ...g, categories: next };
  });

/** What the database function save_category_order expects. */
export const treeToPayload = (tree: readonly TreeGroup[]): { group: string; categories: string[] }[] =>
  tree.map((g) => ({ group: g.id, categories: g.categories.map((c) => c.id) }));

export const sameOrder = (a: readonly TreeGroup[], b: readonly TreeGroup[]): boolean => JSON.stringify(treeToPayload(a)) === JSON.stringify(treeToPayload(b));
