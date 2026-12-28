-- Step 5e-2b group 5: payouts and document review send through message templates.
-- Only the queue_push calls change; the rest of each function is as before.

create or replace function app.make_payouts(p_period text, p_by uuid, p_only_ready boolean)
returns integer language plpgsql security definer set search_path to 'public' as $function$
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
    perform app.queue_message(a.affiliate_id, 'payout.preparing',
      jsonb_build_object('period', p_period, 'amount', to_char((a.gross - wh) / 100.0, 'FM999,999,990.00')),
      jsonb_build_object('kind', 'alerts'));
    n := n + 1;
  end loop;
  return n;
end $function$;

create or replace function public.mark_affiliate_payout_paid(p_payout uuid, p_reference text)
returns void language plpgsql security definer set search_path to 'public' as $function$
declare ref text := left(btrim(coalesce(p_reference, '')), 80); p affiliate_payouts%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  if ref = '' then raise exception 'a payment reference is required'; end if;
  update affiliate_payouts set status = 'paid', paid_at = now(), reference = ref where id = p_payout and status = 'due' returning * into p;
  if p.id is null then raise exception 'payout not found or already paid'; end if;
  update affiliate_commissions set status = 'paid', paid_at = now() where payout_id = p_payout and status = 'approved';
  perform app.queue_message(p.affiliate_id, 'payout.paid',
    jsonb_build_object('period', p.period, 'amount', to_char(p.net_minor / 100.0, 'FM999,999,990.00'), 'reference', ref),
    jsonb_build_object('kind', 'alerts'));
end $function$;

create or replace function public.mark_all_affiliate_payouts_paid(p_reference text)
returns integer language plpgsql security definer set search_path to 'public' as $function$
declare ref text := left(btrim(coalesce(p_reference, '')), 80); r record; n integer := 0;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  if ref = '' then raise exception 'a payment reference is required'; end if;
  for r in select id, affiliate_id, period, net_minor from affiliate_payouts where status = 'due' loop
    update affiliate_payouts set status = 'paid', paid_at = now(), reference = ref where id = r.id;
    update affiliate_commissions set status = 'paid', paid_at = now() where payout_id = r.id and status = 'approved';
    perform app.queue_message(r.affiliate_id, 'payout.paid',
      jsonb_build_object('period', r.period, 'amount', to_char(r.net_minor / 100.0, 'FM999,999,990.00'), 'reference', ref),
      jsonb_build_object('kind', 'alerts'));
    n := n + 1;
  end loop;
  return n;
end $function$;

create or replace function public.review_vendor_document(p_document uuid, p_approve boolean, p_reason text)
returns void language plpgsql security definer set search_path to 'public' as $function$
declare d vendor_documents; why text := nullif(btrim(coalesce(p_reason, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into d from vendor_documents where id = p_document;
  if d.id is null then raise exception 'document not found'; end if;
  if not (app.is_master() or app.is_staff_of(d.franchise_id)) then raise exception 'not allowed'; end if;
  if d.status <> 'pending' then raise exception 'document was already reviewed'; end if;
  if not p_approve and (why is null or char_length(why) not between 3 and 200) then raise exception 'say why the document was rejected'; end if;
  update vendor_documents set status = case when p_approve then 'approved' else 'rejected' end, reason = case when p_approve then null else why end, reviewed_by = auth.uid(), reviewed_at = now() where id = d.id;
  perform app.refresh_verified(d.vendor_id);
  perform app.queue_message(d.vendor_id,
    case when p_approve then 'document.approved' else 'document.rejected' end,
    case when p_approve then jsonb_build_object('label', d.label) else jsonb_build_object('label', d.label, 'reason', why) end,
    jsonb_build_object('kind', 'alerts'));
end $function$;
