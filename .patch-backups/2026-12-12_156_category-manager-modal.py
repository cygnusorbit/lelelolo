"""Phase 30 / part 2: the "Add group & category" pop-up on Admin > Categories.
 - Card can show an action (a button) at the right end of its header.
 - New Modal (focus trap, Escape, scrim) and a pure tree helper with tests (drag and drop is built on it).
 - (The manager itself and the page button come in patch 157.)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("156_category-manager-modal")

# ---- shared ui: Card action + exported inputStyle ----
U = "apps/web/src/components/ui.tsx"
p.replace_once(U, "export const Card = ({ children, title }: { children: ReactNode; title?: ReactNode }) => (", "export const Card = ({ children, title, action }: { children: ReactNode; title?: ReactNode; action?: ReactNode }) => (", done_if="title?: ReactNode; action?: ReactNode")
p.replace_once(U, """    {title ? (
      <header style={{ padding: themeVar.cardHeadPad, borderBottom: themeVar.cardHeadLine }}>
        <h2 style={{ ...textStyles.h2, fontSize: themeVar.cardTitleSize, fontWeight: themeVar.cardTitleWeight, color: themeVar.text, margin: 0 }}>{title}</h2>
      </header>
    ) : null}""", """    {title ? (
      <header style={{ padding: themeVar.cardHeadPad, borderBottom: themeVar.cardHeadLine, display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
        <h2 style={{ ...textStyles.h2, fontSize: themeVar.cardTitleSize, fontWeight: themeVar.cardTitleWeight, color: themeVar.text, margin: 0 }}>{title}</h2>
        {action ?? null}
      </header>
    ) : null}""", done_if="{action ?? null}")
p.replace_once(U, "const inputStyle: CSSProperties = {", "export const inputStyle: CSSProperties = {", done_if="export const inputStyle")

# ---- Modal ----
p.create("apps/web/src/components/Modal.tsx", """'use client';
import { useEffect, useId, useRef, type ReactNode } from 'react';
import { colors, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { themeVar } from '../lib/webTheme';
import { Button } from './ui';

const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

/** A pop-up over the page. Escape or the scrim closes it, Tab stays inside it, the page behind does not scroll, and focus returns to what opened it. */
export const Modal = ({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) => {
  const box = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const before = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    box.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.stopPropagation(); closeRef.current(); return; }
      if (e.key !== 'Tab' || !box.current) return;
      const items = [...box.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((el) => !el.hasAttribute('disabled') && el.getClientRects().length > 0);
      const first = items[0]; const last = items[items.length - 1];
      if (!first || !last) return;
      const now = document.activeElement;
      if (e.shiftKey && (now === first || now === box.current)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && now === last) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = overflow; before?.focus(); };
  }, []);
  return (
    <div style={{ position: 'fixed', top: 0, right: 0, bottom: 0, left: 0, zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: spacing.md }}>
      <div aria-hidden onClick={() => closeRef.current()} style={{ position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, background: colors.text, opacity: 0.45 }} />
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}
        style={{ position: 'relative', width: '100%', maxWidth: 820, maxHeight: 'calc(100vh - 32px)', display: 'flex', flexDirection: 'column', background: themeVar.card, color: themeVar.text, borderRadius: themeVar.cardRadius, boxShadow: themeVar.cardShadow, outline: 'none', overflow: 'hidden' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md, padding: `${spacing.md}px ${spacing.lg}px`, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}` }}>
          <h2 id={titleId} style={{ ...textStyles.h2, color: themeVar.text, margin: 0, borderRadius: radius.sm }}>{title}</h2>
          <Button label="Close" variant="secondary" onClick={() => closeRef.current()} />
        </div>
        <div style={{ overflowY: 'auto', padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</div>
      </div>
    </div>
  );
};
""")

# ---- pure tree helper + tests ----
p.create("apps/web/src/lib/categoryTree.ts", """/** The Categories list as the pop-up edits it: groups in order, each with its categories in order. Pure functions, so they can be tested. */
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
""")
p.create("apps/web/src/lib/categoryTree.test.ts", """import { describe, expect, it } from 'vitest';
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
""")
p.apply()
