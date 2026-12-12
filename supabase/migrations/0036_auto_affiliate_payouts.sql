-- Phase 26A: automatic affiliate payouts (bookkeeping only). The bank transfer is still made by the Master outside the app.
-- Every month, early in the month, the previous month's payouts are made by themselves: commissions past the refund window are approved,
-- one payout per affiliate who is ready (payout details saved, no open flag), tax withheld at the current setting, and the affiliate gets a notice.
-- The Master can pause it, can still make payouts by hand, and can mark every due payout paid with one bank reference.

alter table affiliate_settings add column auto_payouts boolean not null default true;

-- ===== One place that makes payouts, used by the Master's button and by the monthly job =====
create function app.make_payouts(p_period text, p_by uuid, p_only_ready boolean) returns integer
language plpgsql security definer set search_path = public as $$
declare s affiliate_settings%rowtype; a record; n integer := 0; pid uuid; wh integer;
begin
  if p_period is null or p_period !~ '^[0-9]{4}-(0[1-9]|1[0-2])$' then raise exception 'the month must look like 2026-12'; end if;
  perform app.approve_due_commissions(null);
  select * into s from affiliate_settings;
  for a in
    select c.affiliate_id, f.franchise_id, sum(c.amount_minor)::integer as gross
    from affiliate_commissions c join affiliates f on f.id = c.affiliate_id
    where c.status = 'approved' and c.payout_id is null
      and (not p_only_ready or (
        exists (select 1 from affiliate_payout_details d where d.affiliate_id = c.affiliate_id)
        and not exists (select 1 from affiliate_flags fl where fl.affiliate_id = c.affiliate_id and fl.resolved_at is null)))
    group by c.affiliate_id, f.franchise_id
    having sum(c.amount_minor) > 0 and sum(c.amount_minor) >= s.min_payout_minor
  loop
    if exists (select 1 from affiliate_payouts where affiliate_id = a.affiliate_id and period = p_period) then continue; end if;
    wh := floor(a.gross::numeric * s.withholding_bps / 10000)::integer;
    insert into affiliate_payouts (franchise_id, affiliate_id, period, gross_minor, withholding_bps, withholding_minor, net_minor, created_by)
    values (a.franchise_id, a.affiliate_id, p_period, a.gross, s.withholding_bps, wh, a.gross - wh, p_by) returning id into pid;
    update affiliate_commissions set payout_id = pid where affiliate_id = a.affiliate_id and status = 'approved' and payout_id is null;
    perform app.queue_push(a.affiliate_id, 'Your payout is being prepared',
      'Your commission for ' || p_period || ' (' || to_char((a.gross - wh) / 100.0, 'FM999,999,990.00') || ' after tax) is due. You will get a notice when it is paid.',
      'กำลังเตรียมการจ่ายค่าคอมมิชชันของคุณ',
      'ค่าคอมมิชชันเดือน ' || p_period || ' (' || to_char((a.gross - wh) / 100.0, 'FM999,999,990.00') || ' หลังหักภาษี) ถึงกำหนดจ่ายแล้ว คุณจะได้รับแจ้งเมื่อจ่ายเรียบร้อย',
      jsonb_build_object('kind', 'alerts'));
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function app.make_payouts(text, uuid, boolean) from public, anon, authenticated;

-- The Master's button keeps working as before (every affiliate with approved commissions), now through the same code.
create or replace function public.create_affiliate_payouts(p_period text) returns integer
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can make payouts'; end if;
  return app.make_payouts(p_period, auth.uid(), false);
end $$;

-- ===== The monthly job: runs every day, but acts only in the first 7 days of the month (Bangkok time) so an affiliate who becomes ready that week is still caught =====
create function app.run_auto_payouts(p_now timestamptz default now()) returns integer
language plpgsql security definer set search_path = public as $$
declare local_now timestamp := p_now at time zone 'Asia/Bangkok'; period text;
begin
  if not (select auto_payouts from affiliate_settings) then return 0; end if;
  if extract(day from local_now) > 7 then return 0; end if;
  period := to_char(date_trunc('month', local_now) - interval '1 month', 'YYYY-MM');
  return app.make_payouts(period, null, true);
end $$;
revoke all on function app.run_auto_payouts(timestamptz) from public, anon, authenticated;

do $cron$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('lelelolo-auto-payouts', '10 0 * * *', 'select app.run_auto_payouts()');
  end if;
end $cron$;

-- ===== Master: pause or resume =====
create function public.set_auto_payouts(p_on boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can change payout settings'; end if;
  if p_on is null then raise exception 'choose on or off'; end if;
  update affiliate_settings set auto_payouts = p_on, updated_at = now();
end $$;
revoke all on function public.set_auto_payouts(boolean) from public, anon;
grant execute on function public.set_auto_payouts(boolean) to authenticated;

-- ===== Master: pay everything due with one bank reference =====
create function public.mark_all_affiliate_payouts_paid(p_reference text) returns integer
language plpgsql security definer set search_path = public as $$
declare ref text := left(btrim(coalesce(p_reference, '')), 80); r record; n integer := 0;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  if ref = '' then raise exception 'a payment reference is required'; end if;
  for r in select id, affiliate_id, period, net_minor from affiliate_payouts where status = 'due' loop
    update affiliate_payouts set status = 'paid', paid_at = now(), reference = ref where id = r.id;
    update affiliate_commissions set status = 'paid', paid_at = now() where payout_id = r.id and status = 'approved';
    perform app.queue_push(r.affiliate_id, 'Your payout has been paid',
      'Your payout for ' || r.period || ' (' || to_char(r.net_minor / 100.0, 'FM999,999,990.00') || ') was sent. Reference: ' || ref,
      'จ่ายค่าคอมมิชชันของคุณแล้ว',
      'ค่าคอมมิชชันเดือน ' || r.period || ' (' || to_char(r.net_minor / 100.0, 'FM999,999,990.00') || ') โอนแล้ว เลขอ้างอิง: ' || ref,
      jsonb_build_object('kind', 'alerts'));
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.mark_all_affiliate_payouts_paid(text) from public, anon;
grant execute on function public.mark_all_affiliate_payouts_paid(text) to authenticated;

-- One payout marked paid also tells the affiliate now.
create or replace function public.mark_affiliate_payout_paid(p_payout uuid, p_reference text) returns void
language plpgsql security definer set search_path = public as $$
declare ref text := left(btrim(coalesce(p_reference, '')), 80); p affiliate_payouts%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  if ref = '' then raise exception 'a payment reference is required'; end if;
  update affiliate_payouts set status = 'paid', paid_at = now(), reference = ref where id = p_payout and status = 'due' returning * into p;
  if p.id is null then raise exception 'payout not found or already paid'; end if;
  update affiliate_commissions set status = 'paid', paid_at = now() where payout_id = p_payout and status = 'approved';
  perform app.queue_push(p.affiliate_id, 'Your payout has been paid',
    'Your payout for ' || p.period || ' (' || to_char(p.net_minor / 100.0, 'FM999,999,990.00') || ') was sent. Reference: ' || ref,
    'จ่ายค่าคอมมิชชันของคุณแล้ว',
    'ค่าคอมมิชชันเดือน ' || p.period || ' (' || to_char(p.net_minor / 100.0, 'FM999,999,990.00') || ') โอนแล้ว เลขอ้างอิง: ' || ref,
    jsonb_build_object('kind', 'alerts'));
end $$;

-- ===== Master: who is waiting for money but cannot be paid yet, and why =====
create function public.get_payout_readiness() returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can see payouts'; end if;
  return jsonb_build_object(
    'auto_payouts', (select auto_payouts from affiliate_settings),
    'blocked', coalesce((
      select jsonb_agg(jsonb_build_object('affiliate_id', b.affiliate_id, 'amount_minor', b.amount, 'reason', b.reason) order by b.amount desc)
      from (
        select c.affiliate_id, sum(c.amount_minor)::integer as amount,
               case when not exists (select 1 from affiliate_payout_details d where d.affiliate_id = c.affiliate_id) then 'no_details' else 'flagged' end as reason
        from affiliate_commissions c
        where c.status in ('pending', 'approved') and c.payout_id is null
        group by c.affiliate_id
        having not exists (select 1 from affiliate_payout_details d where d.affiliate_id = c.affiliate_id)
            or exists (select 1 from affiliate_flags fl where fl.affiliate_id = c.affiliate_id and fl.resolved_at is null)
      ) b), '[]'::jsonb));
end $$;
revoke all on function public.get_payout_readiness() from public, anon;
grant execute on function public.get_payout_readiness() to authenticated;
