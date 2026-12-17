"""Phase 30 / part 4: Categories page clean-up.
 - The old "Group / Category name / Add category" row is gone (the pop-up adds categories now, always under a group).
 - The Group column is a drop-down: choosing another group moves the category (saved through save_category_order, so the order stays valid).
 - The table follows the saved order (group order, then category order).
 - More icon guesses (Air-con, Pest control, Physiotherapy, Handyman, Interior designer, Vet, Grooming) and a test that every guessed icon is a real Expo icon.
 - 'Remove from list' in the pop-up is shortened to 'Remove'."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("158_categories-page-cleanup")
C = "apps/web/src/app/admin/categories/page.tsx"
p.replace_once(C, "import { Area, Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';",
 "import { Area, Button, Card, Muted, Notice, Row, Select, Switch, Table, inputStyle } from '../../../components/ui';\nimport { buildTree, moveCategory, treeToPayload } from '../../../lib/categoryTree';", done_if="import { buildTree, moveCategory, treeToPayload }")
p.replace_once(C, ".order('group_name').order('name')", ".order('sort_order')", done_if="const [moveMessage")  # same run as the next edit, so a re-run skips both
p.replace_once(C, "  const [group, setGroup] = useState('');\n  const [name, setName] = useState('');\n", "  const [moveMessage, setMoveMessage] = useState<string | null>(null);\n", done_if="const [moveMessage")
p.replace_once(C, """  const add = async () => {
    if (!client) return;
    const ok = await run(async () => client.from('categories').insert({ group_name: group.trim(), name: name.trim() }), 'Category added', reload);
    if (ok) setName('');
  };
""", """  // Moving a category to another group goes through the same function as the pop-up, so the saved order stays valid.
  const moveTo = async (c: Category, groupId: string) => {
    if (!client || groupId === c.group_id) return;
    setMoveMessage(null);
    const tree = moveCategory(buildTree(groups.data ?? [], data ?? []), c.id, groupId, null);
    const r = await client.rpc('save_category_order', { p_tree: treeToPayload(tree) });
    if (r.error) setMoveMessage(r.error.message); else refresh();
  };
""", done_if="const moveTo = async")
p.replace_once(C, "            c.group_name, c.name,\n", """            <select key={`g${c.id}`} aria-label={`Group of ${c.name}`} value={c.group_id} disabled={busy} style={{ ...inputStyle, minWidth: 160 }} onChange={(e) => { void moveTo(c, e.target.value); }}>
              {(groups.data ?? []).map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
            </select>,
            c.name,
""", done_if="aria-label={`Group of ${c.name}`}")
p.replace_once(C, """        <Row>
          <Field label="Group" value={group} onChange={setGroup} placeholder="Home services" maxLength={60} />
          <Field label="Category name" value={name} onChange={setName} placeholder="Plumbing" maxLength={60} />
          <Button label="Add category" onClick={() => { void add(); }} disabled={busy || group.trim() === '' || name.trim() === ''} />
        </Row>
""", "", done_if="@@never@@")
p.replace_once(C, "        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}\n        <Table", "        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}\n        {moveMessage ? <Notice kind=\"error\">{moveMessage}</Notice> : null}\n        <Table", done_if="{moveMessage ?")

M = "apps/web/src/components/CategoryManager.tsx"
p.replace_once(M, 'label="Remove from list" variant="secondary"', 'label="Remove" variant="secondary"', done_if='label="Remove" variant')

G = "packages/types/src/categoryIcon.ts"
p.replace_once(G, "  [/air ?con|\\bac\\b|cool/i, 'snow-outline'],", "  [/air[ -]?con|\\bac\\b|cool/i, 'snow-outline'],\n  [/pest|bug/i, 'bug-outline'],\n  [/physio|fitness|gym/i, 'fitness-outline'],\n  [/handy|repair man/i, 'construct-outline'],\n  [/interior|design|architect/i, 'color-palette-outline'],\n  [/vet\\b|groom/i, 'paw-outline'],", done_if="'bug-outline'")
p.replace_once("packages/types/src/categoryIcon.test.ts", "  it('falls back to the tools icon for an unknown name', () => {", """  it('knows the ready-made list names', () => {
    expect(guessCategoryIconName('Air-con')).toBe('snow-outline');
    expect(guessCategoryIconName('Pest control')).toBe('bug-outline');
    expect(guessCategoryIconName('Physiotherapy')).toBe('fitness-outline');
    expect(guessCategoryIconName('Interior designer')).toBe('color-palette-outline');
    expect(guessCategoryIconName('Vet')).toBe('paw-outline');
  });
  it('falls back to the tools icon for an unknown name', () => {""", done_if="knows the ready-made list names")
p.create("apps/web/src/lib/categoryIconNames.test.ts", """import { describe, expect, it } from 'vitest';
import { guessCategoryIconName } from '@lelelolo/types';
import { IONICON_CODES } from './ionicons.generated';

// Every icon the name-based guess can return must exist in the Expo icon set, or the apps and the website would draw a blank.
describe('guessed category icons', () => {
  it('are all real Ionicons names', () => {
    const names = ['Plumbing', 'Cleaning', 'Electrician', 'Air-con', 'Handyman', 'Pest control', 'Moving', 'Dentist', 'Doctor', 'Nurse at home', 'Physiotherapy', 'Lawyer', 'Accountant', 'Tax adviser',
      'Engineer', 'Architect', 'Interior designer', 'Hair', 'Nails', 'Massage', 'Car repair', 'Car wash', 'Motorbike repair', 'Tutor', 'Language teacher', 'IT support', 'Photographer', 'Videographer', 'Grooming', 'Vet', 'Pet sitting', 'Zzz'];
    for (const n of names) expect(Object.prototype.hasOwnProperty.call(IONICON_CODES, guessCategoryIconName(n)), `${n} -> ${guessCategoryIconName(n)}`).toBe(true);
  });
});
""")
p.apply()
