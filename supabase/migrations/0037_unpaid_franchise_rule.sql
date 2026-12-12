-- Phase 26B: what happens when a franchise does not pay its plan. A soft ladder that never harms customers, providers or orders.
-- It applies only while billing is on and a payment of the franchise has failed and is still open (billing_failures, Phase 25B).
-- Stage 1 (from the failure): notice and banner. Stage 2 (warn_days): warning. Stage 3 (limit_days): branding falls back to lelelolo's own and
-- invitation campaigns pause. Stage 4 (block_days): new providers cannot be approved either. Paying the invoice brings everything back at once.
-- The Master sets the day counts, can switch the rule off, and can excuse one franchise.

alter table billing_failures add column first_failed_at timestamptz;
update billing_failures set first_failed_at = last_failed_at;
alter table billing_failures alter column first_failed_at set not null;
alter table billing_failures alter column first_failed_at set default now();

create table franchise_unpaid_rule (
  id boolean primary key default true check (id),
  enabled boolean not null default true,
  warn_days integer not null default 7 check (warn_days between 1 and 365),
  limit_days integer not null default 14 check (limit_days between 2 and 365),
  block_days integer not null default 30 check (block_days between 3 and 365),
  updated_at timestamptz not null default now(),
  check (warn_days < limit_days and limit_days < block_days)
);
insert into franchise_unpaid_rule default values;
create table franchise_unpaid_exceptions (
  franchise_id uuid primary key references franchises(id) on delete cascade,
  note text check (note is null or char_length(note) <= 200),
  set_by uuid references profiles(id) on delete set null,
  set_at timestamptz not null default now()
);
create table franchise_unpaid_state (
  franchise_id uuid primary key references franchises(id) on delete cascade,
  notified_stage integer not null default 1 check (notified_stage between 1 and 4)
);
alter table franchise_unpaid_rule enable row level security;
alter table franchise_unpaid_exceptions enable row level security;
alter table franchise_unpaid_state enable row level security;
revoke all on franchise_unpaid_rule, franchise_unpaid_exceptions, franchise_unpaid_state from anon, authenticated;

-- ===== The one place that decides the stage (0 = nothing wrong) =====
create function app.franchise_unpaid_days(p_franchise uuid) returns integer
language sql stable security definer set search_path = public as $$
  select floor(extract(epoch from (now() - min(first_failed_at))) / 86400)::integer
  from billing_failures where franchise_id = p_franchise and resolved_at is null
$$;
revoke all on function app.franchise_unpaid_days(uuid) from public, anon, authenticated;

create function app.franchise_unpaid_stage(p_franchise uuid) returns integer
language plpgsql stable security definer set search_path = public as $$
declare r franchise_unpaid_rule%rowtype; d integer;
begin
  if p_franchise is null then return 0; end if;
  if not (select billing_on from billing_settings) then return 0; end if;
  select * into r from franchise_unpaid_rule;
  if not r.enabled then return 0; end if;
  if exists (select 1 from franchises where id = p_franchise and is_master) then return 0; end if;
  if exists (select 1 from franchise_unpaid_exceptions where franchise_id = p_franchise) then return 0; end if;
  d := app.franchise_unpaid_days(p_franchise);
  if d is null then return 0; end if;
  return case when d >= r.block_days then 4 when d >= r.limit_days then 3 when d >= r.warn_days then 2 else 1 end;
end $$;
revoke all on function app.franchise_unpaid_stage(uuid) from public, anon, authenticated;

-- ===== Stage 3: the white-label look falls back to lelelolo's own (colours, widgets, brand name) =====
create or replace function app.white_label(p_franchise uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select coalesce((select plan = 'white_label' from franchises where id = p_franchise), false) and app.franchise_unpaid_stage(p_franchise) < 3 $$;

create or replace function public.get_brand()
returns table (franchise_id uuid, display_name text, logo_path text, line_handle text)
language sql stable security definer set search_path = public as $$
  select f.id, f.display_name, f.logo_path, f.line_handle from franchises f
  where f.id = app.my_franchise() and f.plan = 'white_label' and not f.is_master and app.franchise_unpaid_stage(f.id) < 3
$$;

create or replace function public.open_invite(p_token text) returns jsonb language plpgsql security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises;
begin
  if p_token is null or p_token !~ '^[0-9a-f]{16}$' then return jsonb_build_object('valid', false); end if;
  select * into r from invite_recipients where token = p_token;
  if r.id is null then return jsonb_build_object('valid', false); end if;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  update invite_recipients set open_count = open_count + 1, opened_at = coalesce(opened_at, now()) where id = r.id;
  return jsonb_build_object('valid', true, 'language', c.language,
    'brand', case when f.plan = 'white_label' and app.franchise_unpaid_stage(f.id) < 3 then f.display_name end, 'opted_out', r.opted_out_at is not null);
end $$;

-- ===== Stage 3: no new invitation campaigns and no new recipients. Stage 4: no approving new providers. Master is never blocked. =====
create function app.unpaid_campaign_gate() returns trigger
language plpgsql security definer set search_path = public as $$
declare fid uuid;
begin
  if app.is_master() or auth.uid() is null then return new; end if;
  if tg_table_name = 'invite_campaigns' then fid := new.franchise_id;
  else fid := (select franchise_id from invite_campaigns where id = new.campaign_id);
  end if;
  if app.franchise_unpaid_stage(fid) >= 3 then raise exception 'the franchise plan payment is overdue, so invitation campaigns are paused until it is paid'; end if;
  return new;
end $$;
create trigger invite_campaigns_unpaid_gate before insert on invite_campaigns for each row execute function app.unpaid_campaign_gate();
create trigger invite_recipients_unpaid_gate before insert on invite_recipients for each row execute function app.unpaid_campaign_gate();

create function app.unpaid_approval_gate() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.approval_status = 'approved' and old.approval_status is distinct from 'approved' and auth.uid() is not null and not app.is_master()
     and app.franchise_unpaid_stage(new.franchise_id) >= 4 then
    raise exception 'the franchise plan payment is overdue, so approving new providers is paused until it is paid';
  end if;
  return new;
end $$;
create trigger vendors_unpaid_gate before update on vendors for each row execute function app.unpaid_approval_gate();
revoke all on function app.unpaid_campaign_gate() from public, anon, authenticated;
revoke all on function app.unpaid_approval_gate() from public, anon, authenticated;

-- ===== What franchise staff see (adds the overdue state) =====
create or replace function public.my_franchise_billing() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare fid uuid := app.my_franchise(); f franchises%rowtype; s billing_settings%rowtype; sub billing_franchise_subscriptions%rowtype;
  v_price integer; v_price_id text; r franchise_unpaid_rule%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if fid is null or not app.is_staff_of(fid) then raise exception 'only franchise staff have a franchise plan'; end if;
  select * into f from franchises where id = fid;
  select * into s from billing_settings;
  select * into r from franchise_unpaid_rule;
  v_price := case when f.plan = 'white_label' then s.wl_price_minor else s.std_price_minor end;
  v_price_id := case when f.plan = 'white_label' then s.wl_price_id else s.std_price_id end;
  select * into sub from billing_franchise_subscriptions where franchise_id = fid order by (app.billing_paid_status(status)) desc, event_at desc limit 1;
  return jsonb_build_object(
    'plan', f.plan, 'franchise', f.name,
    'can_buy', s.billing_on and v_price is not null and v_price_id is not null and not coalesce(app.billing_paid_status(sub.status), false),
    'price_minor', case when s.billing_on then v_price end, 'currency', s.currency,
    'status', sub.status, 'cancel_at_period_end', coalesce(sub.cancel_at_period_end, false),
    'paid_until', case when app.billing_paid_status(sub.status) then sub.current_period_end end,
    'has_subscription', coalesce(app.billing_paid_status(sub.status), false),
    'unpaid_stage', app.franchise_unpaid_stage(fid), 'unpaid_days', app.franchise_unpaid_days(fid),
    'warn_days', r.warn_days, 'limit_days', r.limit_days, 'block_days', r.block_days);
end $$;

-- ===== Notices when a franchise moves down the ladder (runs every hour; stage 1 was already told by the failed payment itself) =====
create function app.sweep_unpaid_franchises() returns integer
language plpgsql security definer set search_path = public as $$
declare f record; st integer; n integer := 0; staff uuid; r franchise_unpaid_rule%rowtype; title text; body text; title_th text; body_th text;
begin
  select * into r from franchise_unpaid_rule;
  delete from franchise_unpaid_state u where app.franchise_unpaid_stage(u.franchise_id) = 0;
  for f in select distinct franchise_id from billing_failures where franchise_id is not null and resolved_at is null loop
    st := app.franchise_unpaid_stage(f.franchise_id);
    if st = 0 then continue; end if;
    insert into franchise_unpaid_state (franchise_id, notified_stage) values (f.franchise_id, 1) on conflict do nothing;
    if st <= (select notified_stage from franchise_unpaid_state where franchise_id = f.franchise_id) then continue; end if;
    update franchise_unpaid_state set notified_stage = st where franchise_id = f.franchise_id;
    if st = 2 then
      title := 'Your franchise plan is overdue'; body := 'Please pay in Plan and billing. After ' || r.limit_days || ' days your own branding and invitation campaigns pause.';
      title_th := 'ค่าแผนแฟรนไชส์ของคุณเกินกำหนด'; body_th := 'โปรดชำระใน แผนและการเรียกเก็บเงิน หลังจาก ' || r.limit_days || ' วัน แบรนด์ของคุณและแคมเปญเชิญจะถูกหยุดชั่วคราว';
    elsif st = 3 then
      title := 'Some franchise extras are paused'; body := 'Your own branding and invitation campaigns are paused until the plan is paid. Customers and orders are not affected.';
      title_th := 'ฟีเจอร์เสริมของแฟรนไชส์ถูกหยุดชั่วคราว'; body_th := 'แบรนด์ของคุณและแคมเปญเชิญถูกหยุดจนกว่าจะชำระค่าแผน ลูกค้าและคำสั่งซื้อไม่ได้รับผลกระทบ';
    else
      title := 'Approving new providers is paused'; body := 'Pay your plan in Plan and billing to approve new providers again. Existing providers and orders are not affected.';
      title_th := 'การอนุมัติผู้ให้บริการใหม่ถูกหยุดชั่วคราว'; body_th := 'ชำระค่าแผนใน แผนและการเรียกเก็บเงิน เพื่ออนุมัติผู้ให้บริการใหม่อีกครั้ง ผู้ให้บริการและคำสั่งซื้อเดิมไม่ได้รับผลกระทบ';
    end if;
    for staff in select id from profiles where role = 'franchise' and franchise_id = f.franchise_id loop
      perform app.queue_push(staff, title, body, title_th, body_th, jsonb_build_object('kind', 'alerts'));
    end loop;
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function app.sweep_unpaid_franchises() from public, anon, authenticated;

do $cron$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('lelelolo-unpaid-franchises', '20 * * * *', 'select app.sweep_unpaid_franchises()');
  end if;
end $cron$;

-- ===== Master: the rule, the list, an exception =====
create function public.get_unpaid_franchises() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare r franchise_unpaid_rule%rowtype;
begin
  if not app.is_master() then raise exception 'only the Master can see the billing report'; end if;
  select * into r from franchise_unpaid_rule;
  return jsonb_build_object(
    'enabled', r.enabled, 'warn_days', r.warn_days, 'limit_days', r.limit_days, 'block_days', r.block_days,
    'rows', coalesce((
      select jsonb_agg(jsonb_build_object('franchise_id', f.id, 'name', f.name, 'plan', f.plan, 'days', x.days, 'stage', app.franchise_unpaid_stage(f.id),
        'amount_minor', x.amount, 'currency', x.currency, 'attempts', x.attempts,
        'excused', exists (select 1 from franchise_unpaid_exceptions e where e.franchise_id = f.id),
        'note', (select e.note from franchise_unpaid_exceptions e where e.franchise_id = f.id)) order by x.days desc)
      from franchises f
      join lateral (select app.franchise_unpaid_days(f.id) as days, sum(b.amount_minor)::integer as amount, max(b.currency) as currency, max(b.attempts) as attempts
                    from billing_failures b where b.franchise_id = f.id and b.resolved_at is null) x on x.days is not null
      where not f.is_master), '[]'::jsonb));
end $$;
revoke all on function public.get_unpaid_franchises() from public, anon;
grant execute on function public.get_unpaid_franchises() to authenticated;

create function public.set_unpaid_rule(p_enabled boolean, p_warn integer, p_limit integer, p_block integer) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can change the billing settings'; end if;
  if p_enabled is null or p_warn is null or p_limit is null or p_block is null then raise exception 'fill in every day count'; end if;
  if not (p_warn >= 1 and p_warn < p_limit and p_limit < p_block and p_block <= 365) then raise exception 'the day counts must grow: warning, then limits, then approvals paused (up to 365)'; end if;
  update franchise_unpaid_rule set enabled = p_enabled, warn_days = p_warn, limit_days = p_limit, block_days = p_block, updated_at = now();
end $$;
revoke all on function public.set_unpaid_rule(boolean, integer, integer, integer) from public, anon;
grant execute on function public.set_unpaid_rule(boolean, integer, integer, integer) to authenticated;

create function public.set_unpaid_exception(p_franchise uuid, p_on boolean, p_note text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can change the billing settings'; end if;
  if not exists (select 1 from franchises where id = p_franchise) then raise exception 'franchise not found'; end if;
  if p_on then
    insert into franchise_unpaid_exceptions (franchise_id, note, set_by) values (p_franchise, left(nullif(btrim(coalesce(p_note, '')), ''), 200), auth.uid())
    on conflict (franchise_id) do update set note = excluded.note, set_by = excluded.set_by, set_at = now();
  else
    delete from franchise_unpaid_exceptions where franchise_id = p_franchise;
  end if;
end $$;
revoke all on function public.set_unpaid_exception(uuid, boolean, text) from public, anon;
grant execute on function public.set_unpaid_exception(uuid, boolean, text) to authenticated;
