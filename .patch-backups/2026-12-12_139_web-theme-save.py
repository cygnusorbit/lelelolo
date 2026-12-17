"""Phase 29C: each staff member's website theme is saved to their own account.
- supabase/migrations/0040_web_theme.sql: table staff_ui_prefs (one row per person, only the owner reads it, no direct writes),
  get_web_theme() (null = never chosen, the website then uses DEFAULT_WEB_THEME), set_web_theme(theme) for Master and franchise
  staff only, reset_web_theme() (forget the choice).
- packages/db-tests: harness loads 0039 and 0040; webTheme.test.ts (14 checks, list agrees with packages/tokens WEB_THEMES)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("139_web-theme-save")

p.create("supabase/migrations/0040_web_theme.sql", r"""-- Phase 29C: website admin theme, saved per staff member (Master and franchise staff). Only changes how the website looks for that person.
-- The theme names are the same list as WEB_THEMES in packages/tokens (webThemes.ts); packages/db-tests checks they agree. Change both together.
-- No row = the person never chose: the website uses its default theme (DEFAULT_WEB_THEME in packages/tokens), so the default is not stored here.

create table staff_ui_prefs (
  user_id uuid primary key references profiles(id) on delete cascade,
  web_theme text not null check (web_theme in ('grab', 'sash')),
  updated_at timestamptz not null default now()
);
alter table staff_ui_prefs enable row level security;
-- Only the owner reads their row. Writes go only through the functions below.
create policy staff_ui_prefs_own_read on staff_ui_prefs for select to authenticated using (user_id = auth.uid());
-- Supabase grants everything on new tables to anon and authenticated by default: take it all back, then allow reading only.
revoke all on staff_ui_prefs from anon, authenticated;
grant select on staff_ui_prefs to authenticated;

-- The caller's saved theme, or null when they never chose one (or are not signed in).
create function public.get_web_theme() returns text
language sql stable security definer set search_path = public as $$
  select web_theme from staff_ui_prefs where user_id = auth.uid()
$$;

-- Save the caller's theme. Only Master and franchise staff use the website, so only they can save one.
create function public.set_web_theme(p_theme text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if coalesce(app.my_role()::text, '') not in ('master', 'franchise') then raise exception 'not allowed: only website staff choose a website theme'; end if;
  if p_theme is null or p_theme not in ('grab', 'sash') then raise exception 'unknown theme'; end if;
  insert into staff_ui_prefs (user_id, web_theme) values (auth.uid(), p_theme)
  on conflict (user_id) do update set web_theme = excluded.web_theme, updated_at = now();
end $$;

-- Forget the caller's choice: the website goes back to its default theme.
create function public.reset_web_theme() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from staff_ui_prefs where user_id = auth.uid();
end $$;

revoke all on function public.get_web_theme() from public, anon;
revoke all on function public.set_web_theme(text) from public, anon;
revoke all on function public.reset_web_theme() from public, anon;
grant execute on function public.get_web_theme() to authenticated;
grant execute on function public.set_web_theme(text) to authenticated;
grant execute on function public.reset_web_theme() to authenticated;
""")

p.replace_once("packages/db-tests/src/harness.ts",
"""  await db.exec(migration('0038_app_typography.sql'));
""",
"""  await db.exec(migration('0038_app_typography.sql'));
  await db.exec(migration('0039_translation_cache.sql'));
  await db.exec(migration('0040_web_theme.sql'));
""")

p.create("packages/db-tests/src/webTheme.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { WEB_THEMES } from '@lelelolo/tokens';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const themeOf = async (who: string): Promise<string | null> => (await as<{ t: string | null }>(db, who, 'select public.get_web_theme() as t'))[0]?.t ?? null;
const save = (theme: string | null) => `select public.set_web_theme(${theme === null ? 'null' : `'${theme}'`})`;

beforeEach(async () => { db = await makeDb(); });

describe('website theme per staff member', () => {
  it('nobody has a saved theme at first (the website then uses its default)', async () => {
    expect(await themeOf(ID.master)).toBeNull();
    expect(await themeOf(ID.staffA)).toBeNull();
  });

  it('the database accepts exactly the themes in packages/tokens', async () => {
    for (const t of WEB_THEMES) {
      expect(await errorOf(db, ID.master, save(t))).toBeNull();
      expect(await themeOf(ID.master)).toBe(t);
    }
    for (const bad of ['dark', 'Sash', '', ' sash']) expect(await errorOf(db, ID.master, save(bad))).toMatch(/unknown theme/);
    expect(await errorOf(db, ID.master, save(null))).toMatch(/unknown theme/);
  });

  it('Master and franchise staff each keep their own theme', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, save('grab'))).toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
    expect(await themeOf(ID.staffA)).toBe('grab');
    expect(await errorOf(db, ID.staffA, save('sash'))).toBeNull();
    expect(await themeOf(ID.staffA)).toBe('sash');
    expect(await themeOf(ID.master)).toBe('sash');
  });

  it('customers, providers and visitors cannot save a website theme', async () => {
    expect(await errorOf(db, ID.custA, save('sash'))).toMatch(/only website staff/);
    expect(await errorOf(db, ID.vendorA, save('sash'))).toMatch(/only website staff/);
    expect(await errorOf(db, 'anon', save('sash'))).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select public.get_web_theme()')).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select public.reset_web_theme()')).not.toBeNull();
  });

  it('a person reads only their own row and cannot write the table directly', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await as(db, ID.staffA, 'select * from staff_ui_prefs')).toEqual([]);
    expect(await as(db, ID.master, 'select web_theme from staff_ui_prefs')).toEqual([{ web_theme: 'sash' }]);
    expect(await errorOf(db, ID.staffA, `insert into staff_ui_prefs (user_id, web_theme) values ('${ID.staffA}', 'sash')`)).not.toBeNull();
    expect(await errorOf(db, ID.staffA, `update staff_ui_prefs set web_theme = 'grab' where user_id = '${ID.master}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `delete from staff_ui_prefs where user_id = '${ID.master}'`)).not.toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
  });

  it('reset forgets only the caller\'s choice', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, 'select public.reset_web_theme()')).toBeNull();
    expect(await themeOf(ID.staffA)).toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
    expect(await errorOf(db, ID.staffA, 'select public.reset_web_theme()')).toBeNull(); // nothing saved: still fine
  });

  it('the saved theme goes away with the account', async () => {
    const newStaff = '00000000-0000-0000-0000-0000000000a8';
    await db.exec(`reset role; insert into profiles (id, role, franchise_id, display_name, phone) values ('${newStaff}', 'franchise', '${ID.fA}', 'New staff', '+669')`);
    expect(await errorOf(db, newStaff, save('sash'))).toBeNull();
    expect(await themeOf(newStaff)).toBe('sash');
    await db.exec(`reset role; delete from profiles where id = '${newStaff}'`);
    const left = await db.query<{ n: number }>(`select count(*)::int as n from staff_ui_prefs where user_id = '${newStaff}'`);
    expect(left.rows[0]?.n).toBe(0);
  });
});
""")

p.apply()
