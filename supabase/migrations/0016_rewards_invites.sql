-- Phase 12: rewards you can see, held rewards, XP and levels, fraud flags, disputes, invites and unmet demand.
-- Follows 0007 (reward_rules, app.award), 0013 (notifications) and 0015 (queue_push). Tenant rule: every row has a franchise_id.

-- ===== The ledger learns about holding and about seeing =====
alter table token_ledger add column status text not null default 'granted' check (status in ('granted', 'pending', 'reversed'));
alter table token_ledger add column release_at timestamptz;
alter table token_ledger add column order_id uuid references orders(id);
alter table token_ledger add column xp integer not null default 0 check (xp >= 0);
alter table token_ledger add column seen_at timestamptz;
update token_ledger set seen_at = created_at;
create index token_ledger_pending on token_ledger (release_at) where status = 'pending';
create index token_ledger_order on token_ledger (order_id) where order_id is not null;

alter table reward_rules add column xp integer not null default 0 check (xp >= 0);
alter table reward_rules add column hold_days integer not null default 0 check (hold_days between 0 and 60);

create table user_xp (user_id uuid primary key references profiles(id), xp integer not null default 0 check (xp >= 0));
alter table user_xp enable row level security;
create policy user_xp_own on user_xp for select to authenticated using (user_id = auth.uid() or app.is_master());
grant select on user_xp to authenticated;

create function app.level_for(p_xp integer) returns integer language sql immutable as $$ select 1 + floor(sqrt(greatest(p_xp, 0) / 100.0))::integer $$;
create function app.add_xp(p_user uuid, p_xp integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if p_xp = 0 then return; end if;
  insert into user_xp (user_id, xp) values (p_user, greatest(p_xp, 0)) on conflict (user_id) do update set xp = greatest(user_xp.xp + p_xp, 0);
end $$;
revoke all on function app.add_xp(uuid, integer) from public, anon, authenticated;

-- ===== Fraud flags =====
create table reward_flags (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  user_id uuid not null references profiles(id),
  reason text not null check (reason in ('daily_limit', 'repeat_invites', 'manual')),
  detail text,
  created_at timestamptz not null default now(),
  resolved_at timestamptz,
  resolved_by uuid references profiles(id)
);
alter table reward_flags enable row level security;
create policy reward_flags_read on reward_flags for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
grant select on reward_flags to authenticated;
create index reward_flags_open on reward_flags (franchise_id, created_at desc) where resolved_at is null;

create function app.flag_reward(p_user uuid, p_reason text, p_detail text) returns void language plpgsql security definer set search_path = public as $$
declare f uuid;
begin
  select franchise_id into f from profiles where id = p_user;
  if f is null then return; end if;
  if exists (select 1 from reward_flags where user_id = p_user and reason = p_reason and created_at >= date_trunc('day', now())) then return; end if;
  insert into reward_flags (franchise_id, user_id, reason, detail) values (f, p_user, p_reason, left(p_detail, 200));
end $$;
revoke all on function app.flag_reward(uuid, text, text) from public, anon, authenticated;

-- ===== Awarding: held rewards, XP, daily limits =====
-- One person can earn at most 20 rewards a day, whatever the rules say. Hitting that limit raises a flag for the admin.
drop function app.award(uuid, text, text);
create function app.award(p_user uuid, p_action text, p_audience text, p_order uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action; held boolean;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select * into r from reward_rules where active and action = p_action and audience = p_audience;
  if r.id is null or (r.coins <= 0 and r.xp <= 0) then return; end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag and status <> 'reversed') then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  if (select count(*) from token_ledger where user_id = p_user and reason like 'reward:%' and status <> 'reversed' and created_at >= date_trunc('day', now())) >= 20 then
    perform app.flag_reward(p_user, 'daily_limit', p_action);
    return;
  end if;
  held := r.hold_days > 0 and p_order is not null;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason, status, release_at, order_id, xp)
  values (p_user, coin, r.coins, 0, tag, case when held then 'pending' else 'granted' end, case when held then now() + (r.hold_days || ' days')::interval end, p_order, r.xp);
  if not held then perform app.add_xp(p_user, r.xp); end if;
end $$;
revoke all on function app.award(uuid, text, text, uuid) from public, anon, authenticated;

-- Pending rewards whose time has come and whose order has no open dispute become real. Runs for one person whenever they look.
create function app.release_user_rewards(p_user uuid) returns void language plpgsql security definer set search_path = public as $$
declare t record;
begin
  for t in
    select id, xp from token_ledger
    where user_id = p_user and status = 'pending' and release_at <= now()
      and not exists (select 1 from order_disputes d where d.order_id = token_ledger.order_id and d.status = 'open')
    for update
  loop
    update token_ledger set status = 'granted', seen_at = null where id = t.id;
    perform app.add_xp(p_user, t.xp);
  end loop;
end $$;
revoke all on function app.release_user_rewards(uuid) from public, anon, authenticated;

-- ===== Disputes about an order that was paid by hand or went wrong =====
create table order_disputes (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  order_id uuid not null references orders(id),
  opened_by uuid not null references profiles(id),
  reason text not null check (char_length(reason) between 3 and 500),
  status text not null default 'open' check (status in ('open', 'resolved')),
  resolution text check (resolution is null or char_length(resolution) <= 500),
  rewards_reversed boolean not null default false,
  resolved_by uuid references profiles(id),
  created_at timestamptz not null default now(),
  resolved_at timestamptz
);
create unique index order_disputes_one_open on order_disputes (order_id) where status = 'open';
alter table order_disputes enable row level security;
create policy order_disputes_read on order_disputes for select to authenticated
  using (opened_by = auth.uid() or app.is_master() or app.is_staff_of(franchise_id)
         or exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid())));
grant select on order_disputes to authenticated;

create function public.open_dispute(p_order uuid, p_reason text) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid; other uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order and (customer_id = caller or vendor_id = caller);
  if o.id is null then raise exception 'order not found'; end if;
  if o.status <> 'done' then raise exception 'only finished orders can be disputed'; end if;
  if o.created_at < now() - interval '30 days' then raise exception 'this order is too old to dispute'; end if;
  if p_reason is null or char_length(trim(p_reason)) < 3 then raise exception 'say what went wrong'; end if;
  if char_length(p_reason) > 500 then raise exception 'the reason is too long'; end if;
  if exists (select 1 from order_disputes where order_id = p_order and status = 'open') then raise exception 'this order already has an open dispute'; end if;
  insert into order_disputes (franchise_id, order_id, opened_by, reason) values (o.franchise_id, o.id, caller, trim(p_reason)) returning id into new_id;
  other := case when caller = o.customer_id then o.vendor_id else o.customer_id end;
  perform app.queue_push(other, 'A problem was reported', 'An order you were part of has a question from the other side. Our team will look at it.', 'มีการแจ้งปัญหา', 'ทีมงานกำลังตรวจสอบคำสั่งซื้อที่คุณมีส่วนเกี่ยวข้อง', jsonb_build_object('kind', 'orders', 'order_id', o.id));
  return new_id;
end $$;

create function public.resolve_dispute(p_dispute uuid, p_note text, p_reverse_rewards boolean) returns void language plpgsql security definer set search_path = public as $$
declare d order_disputes%rowtype; t record;
begin
  select * into d from order_disputes where id = p_dispute and status = 'open';
  if d.id is null then raise exception 'dispute not found or already closed'; end if;
  if not (app.is_master() or app.is_staff_of(d.franchise_id)) then raise exception 'not allowed'; end if;
  if p_note is not null and char_length(p_note) > 500 then raise exception 'the note is too long'; end if;
  if coalesce(p_reverse_rewards, false) then
    for t in select id, user_id, status, xp from token_ledger where order_id = d.order_id and status <> 'reversed' for update loop
      if t.status = 'granted' then perform app.add_xp(t.user_id, -t.xp); end if;
      update token_ledger set status = 'reversed' where id = t.id;
    end loop;
  end if;
  update order_disputes set status = 'resolved', resolution = nullif(trim(coalesce(p_note, '')), ''), rewards_reversed = coalesce(p_reverse_rewards, false), resolved_by = auth.uid(), resolved_at = now() where id = d.id;
end $$;

-- ===== What a person sees: progress, history, pop-ups =====
create function public.my_progress() returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); x integer; lvl integer;
begin
  if u is null then raise exception 'sign in first'; end if;
  perform app.release_user_rewards(u);
  select coalesce(xp, 0) into x from user_xp where user_id = u;
  x := coalesce(x, 0);
  lvl := app.level_for(x);
  return jsonb_build_object(
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0),
    'pending_coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'pending'), 0),
    'xp', x, 'level', lvl, 'xp_for_next_level', (lvl * lvl) * 100);
end $$;

create function public.my_rewards(p_limit integer default 50)
returns table (id uuid, amount integer, xp integer, reason text, status text, release_at timestamptz, created_at timestamptz, seen boolean)
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  perform app.release_user_rewards(u);
  return query select l.id, l.amount, l.xp, l.reason, l.status, l.release_at, l.created_at, l.seen_at is not null
    from token_ledger l where l.user_id = u order by l.created_at desc limit least(greatest(coalesce(p_limit, 50), 1), 200);
end $$;

create function public.my_unseen_rewards()
returns table (id uuid, amount integer, xp integer, reason text)
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  perform app.release_user_rewards(u);
  return query select l.id, l.amount, l.xp, l.reason from token_ledger l
    where l.user_id = u and l.status = 'granted' and l.seen_at is null and (l.amount > 0 or l.xp > 0) order by l.created_at limit 20;
end $$;

create function public.mark_rewards_seen(p_ids uuid[]) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update token_ledger set seen_at = now() where user_id = auth.uid() and id = any(coalesce(p_ids, '{}')) and seen_at is null;
end $$;

-- ===== Invites =====
create table invite_codes (user_id uuid primary key references profiles(id), code text not null unique check (code ~ '^V[0-9A-F]{7}$'), created_at timestamptz not null default now());
create table vendor_invites (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  inviter_id uuid not null references profiles(id),
  invited_id uuid not null unique references profiles(id),
  created_at timestamptz not null default now(),
  rewarded_at timestamptz,
  check (inviter_id <> invited_id)
);
create table handyman_invites (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  customer_id uuid not null references profiles(id),
  name text not null check (char_length(name) between 1 and 60),
  phone text not null check (phone ~ '^[0-9+ -]{6,20}$'),
  service text not null check (char_length(service) between 1 and 60),
  code text not null unique check (code ~ '^H[0-9A-F]{7}$'),
  status text not null default 'sent' check (status in ('sent', 'claimed', 'joined')),
  claimed_by uuid unique references profiles(id),
  created_at timestamptz not null default now(),
  joined_at timestamptz
);
alter table invite_codes enable row level security;
alter table vendor_invites enable row level security;
alter table handyman_invites enable row level security;
create policy invite_codes_own on invite_codes for select to authenticated using (user_id = auth.uid());
create policy vendor_invites_read on vendor_invites for select to authenticated using (inviter_id = auth.uid() or invited_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy handyman_invites_read on handyman_invites for select to authenticated using (customer_id = auth.uid() or claimed_by = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
grant select on invite_codes, vendor_invites, handyman_invites to authenticated;

create function public.my_invite_code() returns text language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); c text; tries integer := 0;
begin
  if caller is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from vendors where id = caller) then raise exception 'only providers have an invite code'; end if;
  select code into c from invite_codes where user_id = caller;
  if c is not null then return c; end if;
  loop
    c := 'V' || upper(substr(md5(random()::text || clock_timestamp()::text), 1, 7));
    begin
      insert into invite_codes (user_id, code) values (caller, c);
      return c;
    exception when unique_violation then
      tries := tries + 1;
      if tries > 5 then raise exception 'try again'; end if;
    end;
  end loop;
end $$;

-- A new provider (not approved yet) enters a colleague's code. Same franchise, never your own, once.
create function public.use_invite_code(p_code text) returns void language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; v vendors%rowtype; ic invite_codes%rowtype; n integer;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  select * into v from vendors where id = caller;
  if me.id is null or v.id is null then raise exception 'only providers can use an invite code'; end if;
  select * into ic from invite_codes where code = upper(trim(coalesce(p_code, '')));
  if ic.user_id is null or not exists (select 1 from profiles p where p.id = ic.user_id and p.franchise_id = me.franchise_id) then raise exception 'code not found'; end if;
  if ic.user_id = caller then raise exception 'you cannot use your own code'; end if;
  if exists (select 1 from vendor_invites where invited_id = caller) then raise exception 'you already used a code'; end if;
  if v.approved then raise exception 'codes can only be used before your shop is approved'; end if;
  insert into vendor_invites (franchise_id, inviter_id, invited_id) values (me.franchise_id, ic.user_id, caller);
  select count(*) into n from vendor_invites where inviter_id = ic.user_id and created_at >= now() - interval '1 day';
  if n >= 10 then perform app.flag_reward(ic.user_id, 'repeat_invites', 'many invites in a day'); end if;
end $$;

create function public.invite_handyman(p_name text, p_phone text, p_service text) returns text language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; c text; tries integer := 0;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can invite a handyman'; end if;
  if char_length(trim(coalesce(p_name, ''))) not between 1 and 60 then raise exception 'enter the name'; end if;
  if char_length(trim(coalesce(p_service, ''))) not between 1 and 60 then raise exception 'enter the service'; end if;
  if trim(coalesce(p_phone, '')) !~ '^[0-9+ -]{6,20}$' then raise exception 'enter a valid phone number'; end if;
  if (select count(*) from handyman_invites where customer_id = caller and created_at >= now() - interval '1 day') >= 5 then raise exception 'too many invites today'; end if;
  if (select count(*) from handyman_invites where customer_id = caller) >= 30 then raise exception 'too many invites'; end if;
  loop
    c := 'H' || upper(substr(md5(random()::text || clock_timestamp()::text), 1, 7));
    begin
      insert into handyman_invites (franchise_id, customer_id, name, phone, service, code) values (me.franchise_id, caller, trim(p_name), trim(p_phone), trim(p_service), c);
      return c;
    exception when unique_violation then
      tries := tries + 1;
      if tries > 5 then raise exception 'try again'; end if;
    end;
  end loop;
end $$;

-- The provider opens the customer's invite and gets a draft profile to complete. Same franchise, once.
create function public.claim_handyman_invite(p_code text) returns jsonb language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; i handyman_invites%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or not exists (select 1 from vendors where id = caller) then raise exception 'only providers can claim an invite'; end if;
  select * into i from handyman_invites where code = upper(trim(coalesce(p_code, ''))) and franchise_id = me.franchise_id;
  if i.id is null then raise exception 'code not found'; end if;
  if i.customer_id = caller then raise exception 'you cannot claim your own invite'; end if;
  if exists (select 1 from handyman_invites where claimed_by = caller) then raise exception 'you already claimed an invite'; end if;
  if i.status <> 'sent' then raise exception 'this invite was already used'; end if;
  update handyman_invites set status = 'claimed', claimed_by = caller where id = i.id;
  return jsonb_build_object('name', i.name, 'service', i.service);
end $$;

-- When the invited provider is approved, the customer who invited them is rewarded.
create function app.on_vendor_approved() returns trigger language plpgsql security definer set search_path = public as $$
declare i handyman_invites%rowtype;
begin
  if new.approved and not old.approved then
    select * into i from handyman_invites where claimed_by = new.id and status = 'claimed';
    if i.id is not null then
      update handyman_invites set status = 'joined', joined_at = now() where id = i.id;
      perform app.award(i.customer_id, 'handyman_joined', 'customer');
      perform app.queue_push(i.customer_id, 'Your handyman joined', 'Someone you invited is now on lelelolo. Thank you!', 'ช่างที่คุณเชิญเข้าร่วมแล้ว', 'ขอบคุณที่ชวนคนเก่งมาร่วมกับ lelelolo', jsonb_build_object('kind', 'promotions'));
    end if;
  end if;
  return new;
end $$;
create trigger vendors_approved_rewards after update of approved on vendors for each row execute function app.on_vendor_approved();

-- When the order is done: coins for both sides (held if the rule says so), and the invite reward after a provider's first job.
create or replace function app.on_order_done() returns trigger language plpgsql security definer set search_path = public as $$
declare i vendor_invites%rowtype;
begin
  if new.status = 'done' and old.status is distinct from 'done' then
    perform app.award(new.customer_id, 'order_done', 'customer', new.id);
    perform app.award(new.vendor_id, 'order_done', 'vendor', new.id);
    if (select count(*) from orders where vendor_id = new.vendor_id and status = 'done') = 1 then
      select * into i from vendor_invites where invited_id = new.vendor_id and rewarded_at is null;
      if i.id is not null then
        update vendor_invites set rewarded_at = now() where id = i.id;
        perform app.award(i.inviter_id, 'vendor_invited_first_job', 'vendor', new.id);
        perform app.award(new.vendor_id, 'invited_vendor_first_job', 'vendor', new.id);
      end if;
    end if;
  end if;
  return new;
end $$;

insert into reward_rules (action, audience, coins, xp) values
  ('vendor_invited_first_job', 'vendor', 100, 50), ('invited_vendor_first_job', 'vendor', 100, 50), ('handyman_joined', 'customer', 100, 50)
on conflict do nothing;

-- ===== Unmet demand: what people looked for and nobody offered. No person and no exact place is stored. =====
create table unmet_demand (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  category_id uuid references categories(id),
  term text check (term is null or char_length(term) <= 60),
  cell_lat double precision,
  cell_lng double precision,
  created_at timestamptz not null default now()
);
alter table unmet_demand enable row level security;
-- No select policy and no grant: the admin reads it through most_wanted().
create function public.log_unmet_demand(p_category uuid, p_term text, p_lat double precision, p_lng double precision) returns void
language plpgsql security definer set search_path = public as $$
declare f uuid := app.my_franchise(); t text := nullif(left(trim(coalesce(p_term, '')), 60), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if f is null then return; end if;
  if p_category is null and t is null then return; end if;
  if p_category is not null and not exists (select 1 from categories where id = p_category) then return; end if;
  insert into unmet_demand (franchise_id, category_id, term, cell_lat, cell_lng)
  values (f, p_category, lower(t),
          case when p_lat between -90 and 90 then round((p_lat / 0.05)::numeric) * 0.05 end,
          case when p_lng between -180 and 180 then round((p_lng / 0.05)::numeric) * 0.05 end);
end $$;

create function public.most_wanted(p_franchise uuid, p_days integer default 30)
returns table (category_id uuid, category_name text, term text, cell_lat double precision, cell_lng double precision, searches bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (app.is_master() or (p_franchise is not null and app.is_staff_of(p_franchise))) then raise exception 'not allowed'; end if;
  return query
    select u.category_id, c.name, u.term, u.cell_lat, u.cell_lng, count(*) as searches
    from unmet_demand u left join categories c on c.id = u.category_id
    where (p_franchise is null or u.franchise_id = p_franchise) and u.created_at >= now() - (least(greatest(coalesce(p_days, 30), 1), 365) || ' days')::interval
    group by u.category_id, c.name, u.term, u.cell_lat, u.cell_lng order by count(*) desc limit 100;
end $$;

-- ===== Admin tools =====
create function public.reverse_reward(p_ledger uuid, p_reason text) returns void language plpgsql security definer set search_path = public as $$
declare t token_ledger%rowtype;
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  select * into t from token_ledger where id = p_ledger and status <> 'reversed' and reason like 'reward:%';
  if t.id is null then raise exception 'reward not found or already reversed'; end if;
  if t.status = 'granted' then perform app.add_xp(t.user_id, -t.xp); end if;
  update token_ledger set status = 'reversed' where id = t.id;
  perform app.flag_reward(t.user_id, 'manual', left(coalesce(p_reason, 'reversed by admin'), 200));
end $$;

create function public.resolve_reward_flag(p_flag uuid) returns void language plpgsql security definer set search_path = public as $$
declare f reward_flags%rowtype;
begin
  select * into f from reward_flags where id = p_flag and resolved_at is null;
  if f.id is null then raise exception 'flag not found'; end if;
  if not (app.is_master() or app.is_staff_of(f.franchise_id)) then raise exception 'not allowed'; end if;
  update reward_flags set resolved_at = now(), resolved_by = auth.uid() where id = f.id;
end $$;

-- What the rules paid in the last days: for the reward-rule preview in the admin website. Master only.
create function public.reward_cost_report(p_days integer default 30)
returns table (action text, grants bigint, coins bigint, pending bigint, reversed bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  return query
    select substr(l.reason, 8), count(*), coalesce(sum(l.amount) filter (where l.status = 'granted'), 0)::bigint,
           count(*) filter (where l.status = 'pending'), count(*) filter (where l.status = 'reversed')
    from token_ledger l where l.reason like 'reward:%' and l.created_at >= now() - (least(greatest(coalesce(p_days, 30), 1), 365) || ' days')::interval
    group by l.reason order by count(*) desc;
end $$;

-- The export now counts only rewards that were really granted.
create or replace function public.export_my_data() returns jsonb
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  return jsonb_build_object(
    'exported_at', now(),
    'profile', (select to_jsonb(p) - 'franchise_id' from profiles p where p.id = u),
    'orders', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'status', o.status, 'locked_price_minor', o.locked_price_minor, 'created_at', o.created_at) order by o.created_at) from orders o where o.customer_id = u or o.vendor_id = u), '[]'::jsonb),
    'reviews_written', coalesce((select jsonb_agg(jsonb_build_object('id', r.id, 'rating', r.rating, 'body', r.body, 'created_at', r.created_at) order by r.created_at) from reviews r where r.customer_id = u), '[]'::jsonb),
    'messages_sent', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'body', m.body, 'created_at', m.created_at) order by m.created_at) from messages m where m.sender_id = u), '[]'::jsonb),
    'feedback', coalesce((select jsonb_agg(jsonb_build_object('kind', f.kind, 'message', f.message, 'created_at', f.created_at) order by f.created_at) from feedback_messages f where f.user_id = u), '[]'::jsonb),
    'blocked_people', (select count(*) from user_blocks where blocker_id = u),
    'consents', (select to_jsonb(c) - 'user_id' from user_consents c where c.user_id = u),
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0),
    'xp', coalesce((select xp from user_xp where user_id = u), 0)
  );
end $$;

-- ===== Who may call what =====
revoke all on function public.open_dispute(uuid, text) from public, anon;
revoke all on function public.resolve_dispute(uuid, text, boolean) from public, anon;
revoke all on function public.my_progress() from public, anon;
revoke all on function public.my_rewards(integer) from public, anon;
revoke all on function public.my_unseen_rewards() from public, anon;
revoke all on function public.mark_rewards_seen(uuid[]) from public, anon;
revoke all on function public.my_invite_code() from public, anon;
revoke all on function public.use_invite_code(text) from public, anon;
revoke all on function public.invite_handyman(text, text, text) from public, anon;
revoke all on function public.claim_handyman_invite(text) from public, anon;
revoke all on function public.log_unmet_demand(uuid, text, double precision, double precision) from public, anon;
revoke all on function public.most_wanted(uuid, integer) from public, anon;
revoke all on function public.reverse_reward(uuid, text) from public, anon;
revoke all on function public.resolve_reward_flag(uuid) from public, anon;
revoke all on function public.reward_cost_report(integer) from public, anon;
grant execute on function public.open_dispute(uuid, text) to authenticated;
grant execute on function public.resolve_dispute(uuid, text, boolean) to authenticated;
grant execute on function public.my_progress() to authenticated;
grant execute on function public.my_rewards(integer) to authenticated;
grant execute on function public.my_unseen_rewards() to authenticated;
grant execute on function public.mark_rewards_seen(uuid[]) to authenticated;
grant execute on function public.my_invite_code() to authenticated;
grant execute on function public.use_invite_code(text) to authenticated;
grant execute on function public.invite_handyman(text, text, text) to authenticated;
grant execute on function public.claim_handyman_invite(text) to authenticated;
grant execute on function public.log_unmet_demand(uuid, text, double precision, double precision) to authenticated;
grant execute on function public.most_wanted(uuid, integer) to authenticated;
grant execute on function public.reverse_reward(uuid, text) to authenticated;
grant execute on function public.resolve_reward_flag(uuid) to authenticated;
grant execute on function public.reward_cost_report(integer) to authenticated;
