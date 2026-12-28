-- Translations step 5d-2: English is the only required text. Thai is now a language like any other.
-- The Thai column of a promo title, notice title, tier name, badge name and country name may be empty, and the functions that saved them no longer ask for Thai.
-- Removing a Thai text (delete_translation) is now allowed for every kind of item and clears the old Thai column too (the columns are dropped in step 5d-3).
alter table home_promos alter column title_th drop not null;
alter table notices alter column title_th drop not null;
alter table member_tiers alter column name_th drop not null;
alter table badges alter column name_th drop not null;
alter table countries alter column name_th drop not null;

create or replace function public.save_promo(p_id uuid, p_franchise uuid, p_title_en text, p_title_th text, p_body_en text, p_body_th text, p_action text, p_category uuid,
  p_starts_at timestamptz, p_ends_at timestamptz, p_sort integer, p_active boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_old uuid;
begin
  if not app.can_edit_promo(p_franchise) then raise exception 'not allowed'; end if;
  if p_id is not null then
    select franchise_id into v_old from home_promos where id = p_id;
    if not found then raise exception 'promo not found'; end if;
    if not app.can_edit_promo(v_old) then raise exception 'not allowed'; end if;
  end if;
  if p_action = 'category' and p_category is null then raise exception 'choose the category this promo opens'; end if;
  if p_ends_at is not null and p_ends_at <= coalesce(p_starts_at, now()) then raise exception 'the end must be after the start'; end if;
  if p_id is null then
    insert into home_promos (franchise_id, title_en, title_th, body_en, body_th, action, category_id, starts_at, ends_at, sort_order, active, updated_by)
    values (p_franchise, btrim(p_title_en), nullif(btrim(coalesce(p_title_th, '')), ''), btrim(coalesce(p_body_en, '')), btrim(coalesce(p_body_th, '')), p_action,
            case when p_action = 'category' then p_category end, coalesce(p_starts_at, now()), p_ends_at, coalesce(p_sort, 0), coalesce(p_active, true), auth.uid())
    returning id into v_id;
  else
    update home_promos set franchise_id = p_franchise, title_en = btrim(p_title_en), title_th = nullif(btrim(coalesce(p_title_th, '')), ''), body_en = btrim(coalesce(p_body_en, '')),
      body_th = btrim(coalesce(p_body_th, '')), action = p_action, category_id = case when p_action = 'category' then p_category end,
      starts_at = coalesce(p_starts_at, starts_at), ends_at = p_ends_at, sort_order = coalesce(p_sort, 0), active = coalesce(p_active, true), updated_by = auth.uid()
    where id = p_id returning id into v_id;
  end if;
  return v_id;
end $$;


create or replace function public.send_notice(p_franchise uuid, p_title_en text, p_title_th text, p_body_en text, p_body_th text) returns integer
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); n integer; nid uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  if p_franchise is null then
    if not app.is_master() then raise exception 'only the master account can send to everyone'; end if;
  elsif not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'you cannot send for this franchise'; end if;
  if btrim(coalesce(p_title_en, '')) = '' then raise exception 'write the title in English'; end if;
  if (select count(*) from notices where franchise_id is not distinct from p_franchise and created_at > now() - interval '1 day') >= 3 then raise exception 'at most 3 notices a day for each audience'; end if;
  insert into notices (franchise_id, title_en, title_th, body_en, body_th, sent_by) values (p_franchise, btrim(p_title_en), nullif(btrim(coalesce(p_title_th, '')), ''), btrim(coalesce(p_body_en, '')), btrim(coalesce(p_body_th, '')), u) returning id into nid;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'promotions', btrim(p_title_en), btrim(coalesce(p_body_en, '')), nullif(btrim(coalesce(p_title_th, '')), ''), nullif(btrim(coalesce(p_body_th, '')), ''), jsonb_build_object('noticeId', nid)
    from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise);
  get diagnostics n = row_count;
  update notices set recipients = n where id = nid;
  insert into push_outbox (user_id, title, body, title_th, body_th, data)
    select t.user_id, btrim(p_title_en), btrim(coalesce(p_body_en, '')), nullif(btrim(coalesce(p_title_th, '')), ''), nullif(btrim(coalesce(p_body_th, '')), ''), jsonb_build_object('noticeId', nid)
    from (select distinct d.user_id from device_push_tokens d join profiles p on p.id = d.user_id where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)) t
    left join notification_prefs np on np.user_id = t.user_id where coalesce(np.promotions, true);
  return n;
end $$;


create or replace function public.delete_translation(p_entity text, p_id uuid, p_field text, p_language text) returns boolean
language plpgsql security definer set search_path = public as $$
declare v_franchise uuid; n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_entity = 'promo' then
    select franchise_id into v_franchise from home_promos where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not app.can_edit_promo(v_franchise) then raise exception 'not allowed'; end if;
  elsif p_entity = 'notice' then
    select franchise_id into v_franchise from notices where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not (app.is_master() or app.is_staff_of(v_franchise)) then raise exception 'not allowed'; end if;
  elsif p_entity = 'category' then
    if not exists (select 1 from categories where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'tier' then
    if not exists (select 1 from member_tiers where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'badge' then
    if not exists (select 1 from badges where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'country' then
    if not exists (select 1 from countries where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'franchise' then
    if not exists (select 1 from franchises where id = p_id and not is_master) then raise exception 'item not found'; end if;
    if not app.can_edit_brand(p_id) then raise exception 'not allowed'; end if;
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  if p_language = 'th' then
    if p_entity = 'promo' and p_field = 'title' then update home_promos set title_th = null where id = p_id;
    elsif p_entity = 'promo' then update home_promos set body_th = '' where id = p_id;
    elsif p_entity = 'notice' and p_field = 'title' then update notices set title_th = null where id = p_id;
    elsif p_entity = 'notice' then update notices set body_th = '' where id = p_id;
    elsif p_entity = 'category' and p_field = 'body' then update categories set disclaimer_th = null where id = p_id;
    elsif p_entity = 'tier' and p_field = 'title' then update member_tiers set name_th = null where id = p_id;
    elsif p_entity = 'tier' then update member_tiers set benefits_th = '' where id = p_id;
    elsif p_entity = 'badge' then update badges set name_th = null where id = p_id;
    elsif p_entity = 'country' then update countries set name_th = null where id = p_id;
    elsif p_entity = 'franchise' then update franchises set invite_template_th = null where id = p_id;
    end if;
  end if;
  return n > 0;
end $$;

