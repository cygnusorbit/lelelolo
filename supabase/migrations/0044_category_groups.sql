-- Phase 30: category groups, a saved order, and a ready-made preset list (Master edits it).
-- A category always belongs to a real group (group_id). categories.group_name stays as a copy of the group's name so older app builds keep working.
-- categories.sort_order is ONE number across the whole list (groups in their order, categories in theirs), so the apps just sort by it.

create table category_groups (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(btrim(name)) between 2 and 60),
  sort_order integer not null default 0
);
create unique index category_groups_name_key on category_groups (lower(btrim(name)));

insert into category_groups (name, sort_order)
select btrim(group_name), row_number() over (order by lower(btrim(group_name)))
from (select distinct on (lower(btrim(group_name))) group_name from categories order by lower(btrim(group_name)), group_name) g;

alter table categories add column group_id uuid references category_groups(id), add column sort_order integer not null default 0;
update categories c set group_id = g.id from category_groups g where lower(g.name) = lower(btrim(c.group_name));
update categories set sort_order = r.rn
from (select c.id, row_number() over (order by g.sort_order, lower(c.name)) rn from categories c join category_groups g on g.id = c.group_id) r
where categories.id = r.id;
alter table categories alter column group_id set not null;
create unique index categories_group_name_key on categories (group_id, lower(btrim(name)));

alter table category_groups enable row level security;
create policy category_groups_read on category_groups for select to anon, authenticated using (true);
create policy category_groups_master on category_groups for all to authenticated using (app.is_master()) with check (app.is_master());
grant select on category_groups to anon, authenticated;
grant select (group_id, sort_order) on categories to anon, authenticated;

-- The ready-made list the Master adds from. Editing it never changes categories that already exist.
create table category_presets (
  id uuid primary key default gen_random_uuid(),
  group_name text not null check (char_length(btrim(group_name)) between 2 and 60),
  name text not null check (char_length(btrim(name)) between 2 and 60),
  sort_order integer not null default 0
);
create unique index category_presets_key on category_presets (lower(btrim(group_name)), lower(btrim(name)));
alter table category_presets enable row level security;
grant select, insert, update, delete on category_presets to authenticated; -- the row rule below lets only the Master through
create policy category_presets_master on category_presets for all to authenticated using (app.is_master()) with check (app.is_master());

insert into category_presets (group_name, name, sort_order)
select g, n, row_number() over () from (values
  ('Home services', 'Plumbing'), ('Home services', 'Electrician'), ('Home services', 'Cleaning'), ('Home services', 'Air-con'), ('Home services', 'Handyman'), ('Home services', 'Pest control'), ('Home services', 'Moving'),
  ('Health', 'Dentist'), ('Health', 'Doctor'), ('Health', 'Nurse at home'), ('Health', 'Physiotherapy'),
  ('Legal & money', 'Lawyer'), ('Legal & money', 'Accountant'), ('Legal & money', 'Tax adviser'),
  ('Building & engineering', 'Engineer'), ('Building & engineering', 'Architect'), ('Building & engineering', 'Interior designer'),
  ('Beauty & wellness', 'Hair'), ('Beauty & wellness', 'Nails'), ('Beauty & wellness', 'Massage'),
  ('Vehicles', 'Car repair'), ('Vehicles', 'Car wash'), ('Vehicles', 'Motorbike repair'),
  ('Learning', 'Tutor'), ('Learning', 'Language teacher'),
  ('Tech & media', 'IT support'), ('Tech & media', 'Photographer'), ('Tech & media', 'Videographer'),
  ('Pets', 'Grooming'), ('Pets', 'Vet'), ('Pets', 'Pet sitting')
) as t(g, n);

-- Keeps group_id and the copied group_name in step. An insert that only names a group (older code) finds or creates it.
create function app.categories_fill_group() returns trigger language plpgsql security definer set search_path = public, app as $$
declare gid uuid;
begin
  if new.group_id is null then
    select id into gid from category_groups where lower(btrim(name)) = lower(btrim(new.group_name));
    if gid is null then
      insert into category_groups (name, sort_order) values (btrim(new.group_name), coalesce((select max(sort_order) + 1 from category_groups), 1)) returning id into gid;
    end if;
    new.group_id := gid;
  end if;
  new.group_name := (select name from category_groups where id = new.group_id);
  return new;
end $$;
create trigger categories_fill_group before insert or update of group_id, group_name on categories for each row execute function app.categories_fill_group();

create function app.category_group_renamed() returns trigger language plpgsql security definer set search_path = public, app as $$
begin
  update categories set group_name = new.name where group_id = new.id;
  return new;
end $$;
create trigger category_group_renamed after update of name on category_groups for each row execute function app.category_group_renamed();

-- Makes the groups' numbers 1..n and the categories' numbers 1..n over the whole list, following the groups' order.
create function app.renumber_categories() returns void language plpgsql security definer set search_path = public, app as $$
begin
  update category_groups cg set sort_order = r.rn from (select id, row_number() over (order by sort_order, lower(name)) rn from category_groups) r where cg.id = r.id;
  update categories x set sort_order = r.rn
  from (select c.id, row_number() over (order by g.sort_order, c.sort_order, lower(c.name)) rn from categories c join category_groups g on g.id = c.group_id) r
  where x.id = r.id;
end $$;

create function app.require_master_for_categories() returns void language plpgsql security definer set search_path = public, app as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not app.is_master() then raise exception 'only the Master can change categories'; end if;
end $$;

create function public.add_category_group(p_name text) returns uuid language plpgsql security definer set search_path = public, app as $$
declare gid uuid; n text := btrim(coalesce(p_name, ''));
begin
  perform app.require_master_for_categories();
  if char_length(n) not between 2 and 60 then raise exception 'A group name needs 2 to 60 characters.'; end if;
  if exists (select 1 from category_groups where lower(btrim(name)) = lower(n)) then raise exception 'That group already exists.'; end if;
  insert into category_groups (name, sort_order) values (n, coalesce((select max(sort_order) + 1 from category_groups), 1)) returning id into gid;
  perform app.renumber_categories();
  return gid;
end $$;

create function public.add_category(p_group uuid, p_name text) returns uuid language plpgsql security definer set search_path = public, app as $$
declare cid uuid; n text := btrim(coalesce(p_name, ''));
begin
  perform app.require_master_for_categories();
  if not exists (select 1 from category_groups where id = p_group) then raise exception 'That group does not exist.'; end if;
  if char_length(n) not between 2 and 60 then raise exception 'A category name needs 2 to 60 characters.'; end if;
  if exists (select 1 from categories where group_id = p_group and lower(btrim(name)) = lower(n)) then raise exception 'That group already has this category.'; end if;
  insert into categories (group_id, group_name, name, sort_order) values (p_group, '', n, 2147483000) returning id into cid;
  perform app.renumber_categories();
  return cid;
end $$;

-- Adds a category from the preset list into its own preset group (creating the group when it is not there yet).
create function public.add_category_from_preset(p_preset uuid) returns uuid language plpgsql security definer set search_path = public, app as $$
declare pr category_presets%rowtype; gid uuid;
begin
  perform app.require_master_for_categories();
  select * into pr from category_presets where id = p_preset;
  if not found then raise exception 'That preset does not exist.'; end if;
  select id into gid from category_groups where lower(btrim(name)) = lower(btrim(pr.group_name));
  if gid is null then gid := public.add_category_group(pr.group_name); end if;
  return public.add_category(gid, pr.name);
end $$;

create function public.rename_category_group(p_id uuid, p_name text) returns void language plpgsql security definer set search_path = public, app as $$
declare n text := btrim(coalesce(p_name, ''));
begin
  perform app.require_master_for_categories();
  if char_length(n) not between 2 and 60 then raise exception 'A group name needs 2 to 60 characters.'; end if;
  if exists (select 1 from category_groups where id <> p_id and lower(btrim(name)) = lower(n)) then raise exception 'That group already exists.'; end if;
  update category_groups set name = n where id = p_id;
  if not found then raise exception 'That group does not exist.'; end if;
end $$;

create function public.rename_category(p_id uuid, p_name text) returns void language plpgsql security definer set search_path = public, app as $$
declare n text := btrim(coalesce(p_name, ''));
begin
  perform app.require_master_for_categories();
  if char_length(n) not between 2 and 60 then raise exception 'A category name needs 2 to 60 characters.'; end if;
  if exists (select 1 from categories c where c.id <> p_id and lower(btrim(c.name)) = lower(n) and c.group_id = (select group_id from categories where id = p_id)) then raise exception 'That group already has this category.'; end if;
  update categories set name = n where id = p_id;
  if not found then raise exception 'That category does not exist.'; end if;
end $$;

-- Saves the whole list in one go: [{"group": <uuid>, "categories": [<uuid>, ...]}, ...] in the wanted order. Every group and category must be listed once.
create function public.save_category_order(p_tree jsonb) returns void language plpgsql security definer set search_path = public, app as $$
declare g jsonb; cid text; gid uuid; gi integer := 0; ci integer; seen_g uuid[] := '{}'; seen_c uuid[] := '{}';
begin
  perform app.require_master_for_categories();
  if p_tree is null or jsonb_typeof(p_tree) <> 'array' then raise exception 'The list is not valid.'; end if;
  for g in select * from jsonb_array_elements(p_tree) loop
    gid := (g ->> 'group')::uuid;
    gi := gi + 1;
    update category_groups set sort_order = gi where id = gid;
    if not found then raise exception 'The list is out of date. Reload the page and try again.'; end if;
    seen_g := seen_g || gid;
    ci := 0;
    for cid in select jsonb_array_elements_text(coalesce(g -> 'categories', '[]'::jsonb)) loop
      ci := ci + 1;
      update categories set group_id = gid, sort_order = gi * 1000 + ci where id = cid::uuid;
      if not found then raise exception 'The list is out of date. Reload the page and try again.'; end if;
      seen_c := seen_c || cid::uuid;
    end loop;
  end loop;
  if exists (select 1 from category_groups where id <> all (seen_g)) or exists (select 1 from categories where id <> all (seen_c)) then
    raise exception 'The list is out of date. Reload the page and try again.';
  end if;
  perform app.renumber_categories();
exception when unique_violation then
  raise exception 'A group would have two categories with the same name.';
end $$;

create function public.delete_category_group(p_id uuid) returns void language plpgsql security definer set search_path = public, app as $$
begin
  perform app.require_master_for_categories();
  if exists (select 1 from categories where group_id = p_id) then raise exception 'Move or delete the categories in this group first.'; end if;
  delete from category_groups where id = p_id;
  if not found then raise exception 'That group does not exist.'; end if;
  perform app.renumber_categories();
end $$;

-- A category that shops, requests or orders use can only be hidden, so old orders keep their service.
create function public.delete_category(p_id uuid) returns void language plpgsql security definer set search_path = public, app as $$
begin
  perform app.require_master_for_categories();
  if exists (select 1 from vendors where category_id = p_id) or exists (select 1 from offers where category_id = p_id) or exists (select 1 from service_requests where category_id = p_id) or exists (select 1 from unmet_demand where category_id = p_id) then
    raise exception 'This category is in use. Hide it instead of deleting it.';
  end if;
  delete from categories where id = p_id;
  if not found then raise exception 'That category does not exist.'; end if;
  perform app.renumber_categories();
end $$;

revoke all on function app.categories_fill_group(), app.category_group_renamed(), app.renumber_categories(), app.require_master_for_categories() from public, anon, authenticated;
revoke all on function public.add_category_group(text), public.add_category(uuid, text), public.add_category_from_preset(uuid), public.rename_category_group(uuid, text),
  public.rename_category(uuid, text), public.save_category_order(jsonb), public.delete_category_group(uuid), public.delete_category(uuid) from public, anon;
grant execute on function public.add_category_group(text), public.add_category(uuid, text), public.add_category_from_preset(uuid), public.rename_category_group(uuid, text),
  public.rename_category(uuid, text), public.save_category_order(jsonb), public.delete_category_group(uuid), public.delete_category(uuid) to authenticated;
