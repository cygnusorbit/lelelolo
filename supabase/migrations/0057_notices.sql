-- Notices (Messages, Latest updates): the Master sends a notice to every customer or to one franchise's customers; Franchise staff send to their own franchise's customers only.
-- Each customer gets an ordinary notification (kind 'promotions'), so it shows in Latest updates and respects the person's Promotions switch for the phone push.
create table notices (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid references franchises(id) on delete cascade,   -- null = every customer
  title_en text not null check (char_length(title_en) between 1 and 60),
  title_th text not null check (char_length(title_th) between 1 and 60),
  body_en text not null default '' check (char_length(body_en) <= 300),
  body_th text not null default '' check (char_length(body_th) <= 300),
  recipients integer not null default 0,
  sent_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now()
);
create index notices_scope_idx on notices (franchise_id, created_at desc);
alter table notices enable row level security;
create policy notices_read on notices for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on notices from anon, authenticated;
grant select on notices to authenticated;

create function public.send_notice(p_franchise uuid, p_title_en text, p_title_th text, p_body_en text, p_body_th text) returns integer
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); n integer; nid uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  if p_franchise is null then
    if not app.is_master() then raise exception 'only the master account can send to everyone'; end if;
  elsif not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'you cannot send for this franchise'; end if;
  if btrim(coalesce(p_title_en, '')) = '' or btrim(coalesce(p_title_th, '')) = '' then raise exception 'write the title in English and in Thai'; end if;
  if (select count(*) from notices where franchise_id is not distinct from p_franchise and created_at > now() - interval '1 day') >= 3 then raise exception 'at most 3 notices a day for each audience'; end if;
  insert into notices (franchise_id, title_en, title_th, body_en, body_th, sent_by) values (p_franchise, btrim(p_title_en), btrim(p_title_th), btrim(coalesce(p_body_en, '')), btrim(coalesce(p_body_th, '')), u) returning id into nid;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'promotions', btrim(p_title_en), btrim(coalesce(p_body_en, '')), btrim(p_title_th), btrim(coalesce(p_body_th, '')), jsonb_build_object('noticeId', nid)
    from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise);
  get diagnostics n = row_count;
  update notices set recipients = n where id = nid;
  insert into push_outbox (user_id, title, body, title_th, body_th, data)
    select t.user_id, btrim(p_title_en), btrim(coalesce(p_body_en, '')), btrim(p_title_th), btrim(coalesce(p_body_th, '')), jsonb_build_object('noticeId', nid)
    from (select distinct d.user_id from device_push_tokens d join profiles p on p.id = d.user_id where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)) t
    left join notification_prefs np on np.user_id = t.user_id where coalesce(np.promotions, true);
  return n;
end $$;

-- A person removes a notification from their own centre (the bin on a notice).
create function public.delete_my_notification(p_id uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from notifications where id = p_id and user_id = auth.uid();
end $$;
grant execute on function public.send_notice(uuid, text, text, text, text) to authenticated;
grant execute on function public.delete_my_notification(uuid) to authenticated;
