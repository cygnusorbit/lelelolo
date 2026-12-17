-- 0051: each Team member shows open and finished jobs (Phase 39). Busy = at least one open job (an assigned order that is not done or cancelled).
create or replace function public.my_team() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have a Team'; end if;
  return jsonb_build_object(
    'members', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', m.joined_at,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = caller and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled')),
                           'done_jobs', (select count(*) from orders o where o.vendor_id = caller and o.assigned_driver = m.driver_id and o.status = 'done')) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'token', i.token, 'phone', i.phone, 'expires_at', i.expires_at, 'created_at', i.created_at) order by i.created_at desc)
                         from team_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;
