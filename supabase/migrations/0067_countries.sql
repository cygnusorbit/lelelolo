-- Countries: each territory (franchise) belongs to a country. A country has a currency, a default language and its own colour palette,
-- and the Master can aim a promo at one country. Colours: a white-label franchise's own palette wins, then its country's palette, then the platform palette.
-- Currency and default language are stored here for later: prices still use baht and the apps still follow the phone's language (plan: a currency per country comes with Release 6).
create table countries (
  id uuid primary key default gen_random_uuid(),
  code char(2) not null unique check (code ~ '^[A-Z]{2}$'),
  name_en text not null check (char_length(name_en) between 1 and 60),
  name_th text not null check (char_length(name_th) between 1 and 60),
  currency char(3) not null default 'THB' check (currency ~ '^[A-Z]{3}$'),
  default_language text not null default 'en' check (default_language in ('en', 'th')),
  created_at timestamptz not null default now()
);
insert into countries (code, name_en, name_th, currency, default_language) values ('TH', 'Thailand', 'ประเทศไทย', 'THB', 'th');
alter table countries enable row level security;
create policy countries_read on countries for select to anon, authenticated using (true);
create policy countries_master on countries for all to authenticated using (app.is_master()) with check (app.is_master());
grant select on countries to anon;
grant select, insert, update, delete on countries to authenticated;

alter table franchises add column country_id uuid references countries(id) on delete set null;
-- Bangkok is the only market so far.
update franchises set country_id = (select id from countries where code = 'TH') where not is_master;

create table country_appearance (
  country_id uuid primary key references countries(id) on delete cascade,
  primary_color text not null, primary_text text not null, background text not null, surface text not null, border text not null, text_color text not null, text_muted text not null,
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  constraint country_appearance_readable check (
    case when app.is_hex_color(primary_color) and app.is_hex_color(primary_text) and app.is_hex_color(background) and app.is_hex_color(surface)
              and app.is_hex_color(border) and app.is_hex_color(text_color) and app.is_hex_color(text_muted)
         then app.palette_problem(primary_color, primary_text, background, surface, text_color, text_muted) is null
         else false end
  )
);
alter table country_appearance enable row level security;
create policy country_appearance_read on country_appearance for select to anon, authenticated using (true);
grant select on country_appearance to anon, authenticated;

create function public.set_country_appearance(p_country uuid, p_primary text, p_primary_text text, p_background text, p_surface text, p_border text, p_text text, p_text_muted text) returns void
language plpgsql security definer set search_path = public as $$
declare
  c text[] := array[upper(trim(p_primary)), upper(trim(p_primary_text)), upper(trim(p_background)), upper(trim(p_surface)), upper(trim(p_border)), upper(trim(p_text)), upper(trim(p_text_muted))];
  problem text;
begin
  if not app.is_master() then raise exception 'only the master can set a country theme'; end if;
  if not exists (select 1 from countries where id = p_country) then raise exception 'country not found'; end if;
  if exists (select 1 from unnest(c) v where not app.is_hex_color(v)) then raise exception 'every colour must be a hex value like #1494B8'; end if;
  problem := app.palette_problem(c[1], c[2], c[3], c[4], c[6], c[7]);
  if problem is not null then raise exception 'colours too close together: %', problem; end if;
  insert into country_appearance (country_id, primary_color, primary_text, background, surface, border, text_color, text_muted, updated_by)
  values (p_country, c[1], c[2], c[3], c[4], c[5], c[6], c[7], auth.uid())
  on conflict (country_id) do update set primary_color = excluded.primary_color, primary_text = excluded.primary_text, background = excluded.background,
    surface = excluded.surface, border = excluded.border, text_color = excluded.text_color, text_muted = excluded.text_muted, updated_at = now(), updated_by = excluded.updated_by;
end $$;
revoke all on function public.set_country_appearance(uuid, text, text, text, text, text, text, text) from public, anon;
grant execute on function public.set_country_appearance(uuid, text, text, text, text, text, text, text) to authenticated;

create function public.reset_country_appearance(p_country uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can set a country theme'; end if;
  delete from country_appearance where country_id = p_country;
end $$;
revoke all on function public.reset_country_appearance(uuid) from public, anon;
grant execute on function public.reset_country_appearance(uuid) to authenticated;

-- A white-label franchise's own colours first, then its country's, then the platform's.
create or replace function public.get_appearance(p_franchise uuid default null)
returns table (primary_color text, primary_text text, background text, surface text, border text, text_color text, text_muted text, scope_franchise uuid)
language sql stable security definer set search_path = public as $$
  select x.primary_color, x.primary_text, x.background, x.surface, x.border, x.text_color, x.text_muted, x.scope_franchise
  from (
    select a.primary_color, a.primary_text, a.background, a.surface, a.border, a.text_color, a.text_muted, a.franchise_id as scope_franchise, 1 as rank
      from app_appearance a where a.franchise_id = coalesce(p_franchise, app.my_franchise()) and app.white_label(a.franchise_id)
    union all
    select c.primary_color, c.primary_text, c.background, c.surface, c.border, c.text_color, c.text_muted, null::uuid, 2
      from country_appearance c join franchises f on f.country_id = c.country_id where f.id = coalesce(p_franchise, app.my_franchise())
    union all
    select a.primary_color, a.primary_text, a.background, a.surface, a.border, a.text_color, a.text_muted, null::uuid, 3
      from app_appearance a where a.franchise_id is null
  ) x order by x.rank limit 1
$$;

-- A promo can be aimed at one country: only customers of that country's territories see it. Only the Master sets this, and only on a promo for everyone.
alter table home_promos add column country_id uuid references countries(id) on delete cascade;
alter table home_promos add constraint home_promos_one_scope check (franchise_id is null or country_id is null);

create function public.set_promo_country(p_promo uuid, p_country uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can aim a promo at a country'; end if;
  if not exists (select 1 from home_promos where id = p_promo and franchise_id is null) then raise exception 'only a promo for everyone can be aimed at a country'; end if;
  if p_country is not null and not exists (select 1 from countries where id = p_country) then raise exception 'country not found'; end if;
  update home_promos set country_id = p_country, updated_by = auth.uid() where id = p_promo;
end $$;
revoke all on function public.set_promo_country(uuid, uuid) from public, anon;
grant execute on function public.set_promo_country(uuid, uuid) to authenticated;

create or replace function public.my_home_promos() returns setof home_promos
language sql stable security definer set search_path = public as $$
  select * from home_promos
  where active and starts_at <= now() and (ends_at is null or ends_at > now())
    and ((franchise_id is null and country_id is null)
         or franchise_id = app.my_franchise()
         or country_id = (select f.country_id from franchises f where f.id = app.my_franchise()))
  order by sort_order, created_at
$$;
