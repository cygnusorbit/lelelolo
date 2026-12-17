"""Phase 30 / part 3: CategoryManager (the pop-up's content) and the button on Admin > Categories.
Tabs: "Add from list" (ready-made presets, each added under its own group), "Custom" (pick a group from a drop-down, or make a new one),
"Order and edit" (drag and drop, Up/Down buttons, Move to group, Rename, Delete). The old add row stays until the next patch."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("157_category-manager")
p.superseded_if('apps/web/src/components/CategoryManager.tsx', 'label="Remove" variant', "158")
p.create("apps/web/src/components/CategoryManager.tsx", """'use client';
import { useMemo, useState, type DragEvent } from 'react';
import { colors, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { guessCategoryIconName } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { themeVar } from '../lib/webTheme';
import { useLoad } from '../lib/useLoad';
import { buildTree, moveCategory, moveGroup, sameOrder, shiftCategory, shiftGroup, treeToPayload, type CategoryInput, type GroupInput, type TreeGroup } from '../lib/categoryTree';
import { IonIcon } from './IonIcon';
import { Modal } from './Modal';
import { Badge, Button, Field, H3, Muted, Notice, Select, Tabs, inputStyle } from './ui';

type CatIn = CategoryInput & { group_name: string };
type Preset = { id: string; group_name: string; name: string; sort_order: number };
type Message = { kind: 'error' | 'ok'; text: string };
type Call = (fn: string, args: Record<string, unknown>, ok: string) => Promise<{ ok: boolean; data: unknown }>;

const same = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase();
const NEW_GROUP = '__new';

/** The pop-up for adding, ordering and editing groups and categories. Only the Master can use it (the database checks that too). */
export const CategoryManagerModal = ({ groups, cats, onChanged, onClose }: { groups: readonly GroupInput[]; cats: readonly CatIn[]; onChanged: () => void; onClose: () => void }) => {
  const client = getClient();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<Message | null>(null);
  const call: Call = async (fn, args, ok) => {
    if (!client) { setMessage({ kind: 'error', text: 'Not connected.' }); return { ok: false, data: null }; }
    setBusy(true); setMessage(null);
    const r = await client.rpc(fn, args);
    setBusy(false);
    if (r.error) { setMessage({ kind: 'error', text: r.error.message }); return { ok: false, data: null }; }
    setMessage({ kind: 'ok', text: ok }); onChanged();
    return { ok: true, data: r.data };
  };
  return (
    <Modal title="Add group & category" onClose={onClose}>
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Tabs items={[
        { key: 'list', label: 'Add from list', content: <FromList cats={cats} call={call} busy={busy} /> },
        { key: 'custom', label: 'Custom', content: <Custom groups={groups} call={call} busy={busy} /> },
        { key: 'order', label: 'Order and edit', content: <OrderTree key={signature(groups, cats)} groups={groups} cats={cats} call={call} busy={busy} /> },
      ]} />
    </Modal>
  );
};

const signature = (groups: readonly GroupInput[], cats: readonly CatIn[]) =>
  JSON.stringify([groups.map((g) => [g.id, g.name, g.sort_order]), cats.map((c) => [c.id, c.name, c.group_id, c.sort_order])]);

const row = { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: spacing.sm } as const;

// ---- Add from the ready-made list ----
const FromList = ({ cats, call, busy }: { cats: readonly CatIn[]; call: Call; busy: boolean }) => {
  const client = getClient();
  const { data, error, loading, reload } = useLoad<Preset[]>(async () => (client ? client.from('category_presets').select('id, group_name, name, sort_order').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const [pg, setPg] = useState('');
  const [newGroup, setNewGroup] = useState('');
  const [name, setName] = useState('');
  const [formMsg, setFormMsg] = useState<Message | null>(null);
  const byGroup = useMemo(() => {
    const m = new Map<string, Preset[]>();
    for (const x of data ?? []) m.set(x.group_name, [...(m.get(x.group_name) ?? []), x]);
    return [...m.entries()];
  }, [data]);
  const have = (x: Preset) => cats.some((c) => same(c.group_name, x.group_name) && same(c.name, x.name));
  const add = async (x: Preset) => { await call('add_category_from_preset', { p_preset: x.id }, `${x.name} added under ${x.group_name}.`); };
  const remove = async (x: Preset) => { if (!client) return; const r = await client.from('category_presets').delete().eq('id', x.id); if (r.error) setFormMsg({ kind: 'error', text: r.error.message }); else { setFormMsg({ kind: 'ok', text: `${x.name} removed from the ready-made list.` }); void reload(); } };
  const groupForNew = pg === NEW_GROUP ? newGroup.trim() : pg;
  const addPreset = async () => {
    if (!client) return;
    const r = await client.from('category_presets').insert({ group_name: groupForNew, name: name.trim(), sort_order: (data?.length ?? 0) + 1 });
    if (r.error) { setFormMsg({ kind: 'error', text: r.error.message.includes('duplicate') ? 'That one is already in the list.' : r.error.message }); return; }
    setFormMsg({ kind: 'ok', text: `${name.trim()} added to the ready-made list.` }); setName(''); void reload();
  };
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.lg }}>
      <Muted>Pick a category from the ready-made list. It is added under its own group, so you never choose the group by hand.</Muted>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {loading ? <Muted>Loading…</Muted> : null}
      {byGroup.map(([group, items]) => (
        <div key={group} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
          <H3>{group}</H3>
          {items.map((x) => (
            <div key={x.id} style={{ ...row, justifyContent: 'space-between', padding: `${spacing.xs}px 0`, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}` }}>
              <span style={{ ...row, color: themeVar.text }}><IonIcon name={guessCategoryIconName(x.name)} size={22} />{x.name}</span>
              <span style={row}>
                {have(x) ? <Badge tone="success">Added</Badge> : <Button label="Add" onClick={() => { void add(x); }} disabled={busy} />}
                <Button label="Remove from list" variant="secondary" onClick={() => { void remove(x); }} disabled={busy} />
              </span>
            </div>
          ))}
        </div>
      ))}
      <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm, paddingTop: spacing.md, borderTop: `${sizes.borderThin}px solid ${themeVar.line}` }}>
        <H3>Add to the ready-made list</H3>
        {formMsg ? <Notice kind={formMsg.kind}>{formMsg.text}</Notice> : null}
        <div style={{ ...row, alignItems: 'flex-end' }}>
          <Select label="Group" value={pg} onChange={setPg} options={[{ value: '', label: 'Choose a group' }, ...byGroup.map(([g]) => ({ value: g, label: g })), { value: NEW_GROUP, label: 'New group…' }]} />
          {pg === NEW_GROUP ? <Field label="New group name" value={newGroup} onChange={setNewGroup} maxLength={60} /> : null}
          <Field label="Category name" value={name} onChange={setName} maxLength={60} />
          <Button label="Add to list" onClick={() => { void addPreset(); }} disabled={busy || groupForNew.length < 2 || name.trim().length < 2} />
        </div>
      </div>
    </div>
  );
};

// ---- Custom: a category that is not in the list ----
const Custom = ({ groups, call, busy }: { groups: readonly GroupInput[]; call: Call; busy: boolean }) => {
  const [group, setGroup] = useState('');
  const [newGroup, setNewGroup] = useState('');
  const [name, setName] = useState('');
  const ordered = [...groups].sort((a, b) => a.sort_order - b.sort_order);
  const creating = group === NEW_GROUP;
  const canAdd = (creating ? newGroup.trim().length >= 2 : group !== '') && (name.trim().length >= 2 || (creating && name.trim() === ''));
  const submit = async () => {
    let gid = group;
    if (creating) {
      const made = await call('add_category_group', { p_name: newGroup }, `Group ${newGroup.trim()} added.`);
      if (!made.ok || typeof made.data !== 'string') return;
      gid = made.data; setGroup(gid); setNewGroup('');
    }
    if (name.trim() === '') return;
    const done = await call('add_category', { p_group: gid, p_name: name }, `${name.trim()} added.`);
    if (done.ok) setName('');
  };
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
      <Muted>For a service that is not in the ready-made list. Choose the group from the list, or make a new group. Leave the category name empty to add only a new group.</Muted>
      <Select label="Group" value={group} onChange={setGroup} options={[{ value: '', label: 'Choose a group' }, ...ordered.map((g) => ({ value: g.id, label: g.name })), { value: NEW_GROUP, label: 'New group…' }]} />
      {creating ? <Field label="New group name" value={newGroup} onChange={setNewGroup} maxLength={60} /> : null}
      <Field label="Category name" value={name} onChange={setName} placeholder="Locksmith" maxLength={60} />
      <div><Button label={creating && name.trim() === '' ? 'Add group' : 'Add category'} onClick={() => { void submit(); }} disabled={busy || !canAdd} /></div>
    </div>
  );
};

// ---- Order and edit ----
type Drag = { kind: 'group' | 'cat'; id: string } | null;
type Edit = { kind: 'group' | 'cat'; id: string; text: string } | null;
type Ask = { kind: 'group' | 'cat'; id: string; name: string } | null;

const OrderTree = ({ groups, cats, call, busy }: { groups: readonly GroupInput[]; cats: readonly CategoryInput[]; call: Call; busy: boolean }) => {
  const saved = useMemo(() => buildTree(groups, cats), [groups, cats]);
  const [tree, setTree] = useState<TreeGroup[]>(saved);
  const [drag, setDrag] = useState<Drag>(null);
  const [over, setOver] = useState<string | null>(null);
  const [edit, setEdit] = useState<Edit>(null);
  const [ask, setAsk] = useState<Ask>(null);
  const dirty = !sameOrder(tree, saved);
  const locked = busy || dirty;

  const start = (e: DragEvent, d: NonNullable<Drag>) => { e.dataTransfer.setData('text/plain', d.id); e.dataTransfer.effectAllowed = 'move'; setDrag(d); };
  const end = () => { setDrag(null); setOver(null); };
  const dropOnCategory = (e: DragEvent, groupId: string, catId: string) => {
    if (drag?.kind !== 'cat') return;
    e.preventDefault(); e.stopPropagation();
    setTree((t) => moveCategory(t, drag.id, groupId, catId)); end();
  };
  const dropOnGroup = (e: DragEvent, groupId: string) => {
    if (!drag) return;
    e.preventDefault();
    setTree((t) => (drag.kind === 'cat' ? moveCategory(t, drag.id, groupId, null) : moveGroup(t, drag.id, groupId))); end();
  };
  const allow = (e: DragEvent, key: string) => { if (drag) { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; setOver(key); } };

  const save = async () => { await call('save_category_order', { p_tree: treeToPayload(tree) }, 'Order saved.'); };
  const rename = async () => {
    if (!edit) return;
    const r = await call(edit.kind === 'group' ? 'rename_category_group' : 'rename_category', { p_id: edit.id, p_name: edit.text }, 'Renamed.');
    if (r.ok) setEdit(null);
  };
  const remove = async () => {
    if (!ask) return;
    const r = await call(ask.kind === 'group' ? 'delete_category_group' : 'delete_category', { p_id: ask.id }, `${ask.name} deleted.`);
    if (r.ok) setAsk(null);
  };
  const ring = (key: string) => (over === key && drag ? `${sizes.borderThick}px solid ${colors.primary}` : `${sizes.borderThin}px solid ${themeVar.line}`);
  const select: React.CSSProperties = { ...inputStyle, minWidth: 140, flex: '0 1 200px' };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
      <Muted>Drag a category to change its place or to put it under another group, or use the buttons. Drag a group by its handle to move it. Nothing changes in the apps until you press Save order.</Muted>
      {dirty ? <Notice kind="info">You have changes that are not saved. Save or reset them before renaming or deleting.</Notice> : null}
      <div style={row}>
        <Button label="Save order" onClick={() => { void save(); }} disabled={busy || !dirty} />
        <Button label="Reset" variant="secondary" onClick={() => setTree(saved)} disabled={busy || !dirty} />
      </div>
      {tree.map((g) => (
        <div key={g.id} onDragOver={(e) => allow(e, `g:${g.id}`)} onDrop={(e) => dropOnGroup(e, g.id)}
          style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, padding: spacing.sm, borderRadius: radius.md, border: ring(`g:${g.id}`), background: themeVar.card }}>
          <div draggable={!edit} onDragStart={(e) => start(e, { kind: 'group', id: g.id })} onDragEnd={end} style={{ ...row, cursor: edit ? 'default' : 'grab' }}>
            <span aria-hidden title="Drag to move this group" style={{ ...textStyles.h3, color: themeVar.muted }}>⠿</span>
            {edit?.kind === 'group' && edit.id === g.id ? (
              <>
                <Field label="Group name" value={edit.text} onChange={(v) => setEdit({ ...edit, text: v })} maxLength={60} />
                <Button label="Save name" onClick={() => { void rename(); }} disabled={busy || edit.text.trim().length < 2} />
                <Button label="Cancel" variant="secondary" onClick={() => setEdit(null)} />
              </>
            ) : (
              <>
                <H3>{g.name}</H3>
                <Muted>{g.categories.length} {g.categories.length === 1 ? 'category' : 'categories'}</Muted>
                <span style={{ ...row, marginLeft: 'auto' }}>
                  <Button label="Up" variant="secondary" onClick={() => setTree((t) => shiftGroup(t, g.id, -1))} disabled={busy} />
                  <Button label="Down" variant="secondary" onClick={() => setTree((t) => shiftGroup(t, g.id, 1))} disabled={busy} />
                  <Button label="Rename" variant="secondary" onClick={() => setEdit({ kind: 'group', id: g.id, text: g.name })} disabled={locked} />
                  <Button label="Delete" variant="secondary" onClick={() => setAsk({ kind: 'group', id: g.id, name: g.name })} disabled={locked || g.categories.length > 0} />
                </span>
              </>
            )}
          </div>
          {ask?.kind === 'group' && ask.id === g.id ? <Confirm ask={ask} busy={busy} onYes={() => { void remove(); }} onNo={() => setAsk(null)} /> : null}
          {g.categories.length === 0 ? <Muted>No categories. Drop one here, or delete this group.</Muted> : null}
          {g.categories.map((c) => (
            <div key={c.id} draggable={!edit} onDragStart={(e) => { e.stopPropagation(); start(e, { kind: 'cat', id: c.id }); }} onDragEnd={end}
              onDragOver={(e) => { if (drag?.kind === 'cat') { e.stopPropagation(); allow(e, `c:${c.id}`); } }} onDrop={(e) => dropOnCategory(e, g.id, c.id)}
              style={{ ...row, padding: spacing.xs, marginLeft: spacing.lg, borderRadius: radius.sm, border: ring(`c:${c.id}`), cursor: edit ? 'default' : 'grab' }}>
              <span aria-hidden title="Drag to move this category" style={{ ...textStyles.h3, color: themeVar.muted }}>⠿</span>
              <IonIcon name={c.icon ?? guessCategoryIconName(c.name)} size={22} />
              {edit?.kind === 'cat' && edit.id === c.id ? (
                <>
                  <Field label="Category name" value={edit.text} onChange={(v) => setEdit({ ...edit, text: v })} maxLength={60} />
                  <Button label="Save name" onClick={() => { void rename(); }} disabled={busy || edit.text.trim().length < 2} />
                  <Button label="Cancel" variant="secondary" onClick={() => setEdit(null)} />
                </>
              ) : (
                <>
                  <span style={{ ...textStyles.body, color: themeVar.text, flex: '1 1 120px' }}>{c.name}</span>
                  <Button label="Up" variant="secondary" onClick={() => setTree((t) => shiftCategory(t, c.id, -1))} disabled={busy} />
                  <Button label="Down" variant="secondary" onClick={() => setTree((t) => shiftCategory(t, c.id, 1))} disabled={busy} />
                  <select aria-label={`Move ${c.name} to group`} value={g.id} disabled={busy} style={select} onChange={(e) => setTree((t) => moveCategory(t, c.id, e.target.value, null))}>
                    {tree.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
                  </select>
                  <Button label="Rename" variant="secondary" onClick={() => setEdit({ kind: 'cat', id: c.id, text: c.name })} disabled={locked} />
                  <Button label="Delete" variant="secondary" onClick={() => setAsk({ kind: 'cat', id: c.id, name: c.name })} disabled={locked} />
                </>
              )}
              {ask?.kind === 'cat' && ask.id === c.id ? <div style={{ flexBasis: '100%' }}><Confirm ask={ask} busy={busy} onYes={() => { void remove(); }} onNo={() => setAsk(null)} /></div> : null}
            </div>
          ))}
        </div>
      ))}
    </div>
  );
};

const Confirm = ({ ask, busy, onYes, onNo }: { ask: NonNullable<Ask>; busy: boolean; onYes: () => void; onNo: () => void }) => (
  <div role="alert" style={{ ...row, padding: spacing.sm, borderRadius: radius.sm, border: `${sizes.borderThin}px solid ${themeVar.danger}` }}>
    <span style={{ ...textStyles.body, color: themeVar.text, flex: '1 1 200px' }}>Delete {ask.name}? This cannot be undone. A category that shops or orders use cannot be deleted; hide it instead.</span>
    <Button label="Yes, delete" onClick={onYes} disabled={busy} />
    <Button label="Cancel" variant="secondary" onClick={onNo} />
  </div>
);
""")

C = "apps/web/src/app/admin/categories/page.tsx"
p.replace_once(C, "import { IconPicker } from '../../../components/IconPicker';\n", "import { IconPicker } from '../../../components/IconPicker';\nimport { CategoryManagerModal } from '../../../components/CategoryManager';\n", done_if="import { CategoryManagerModal }")
p.replace_once(C, "icon: string | null; privacy_level", "icon: string | null; group_id: string; sort_order: number; privacy_level", done_if="group_id: string; sort_order: number; privacy_level")
p.replace_once(C, "select('id, group_name, name, icon, instant_request,", "select('id, group_name, name, icon, group_id, sort_order, instant_request,", done_if="icon, group_id, sort_order, instant_request")
p.replace_once(C, "  const [pick, setPick] = useState('');\n", "  const [pick, setPick] = useState('');\n  const [manage, setManage] = useState(false);\n  const groups = useLoad<{ id: string; name: string; sort_order: number }[]>(async () => (client ? client.from('category_groups').select('id, name, sort_order').order('sort_order') : { data: null, error: { message: 'not connected' } }));\n  const refresh = () => { void reload(); void groups.reload(); };\n", done_if="const [manage, setManage]")
p.replace_once(C, "      <Card title=\"Service categories\">\n", "      <Card title=\"Service categories\" action={<Button label=\"Add group & category\" onClick={() => setManage(true)} />}>\n", done_if="action={<Button label=\"Add group & category\"")
p.replace_once(C, "      <IonFontFace />\n", "      <IonFontFace />\n      {manage ? <CategoryManagerModal groups={groups.data ?? []} cats={data ?? []} onChanged={refresh} onClose={() => setManage(false)} /> : null}\n", done_if="<CategoryManagerModal groups")
p.apply()
