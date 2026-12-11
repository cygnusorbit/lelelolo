-- Phase 13: the Master finishes or declines an account-deletion request from the admin website.
-- The real removal of the sign-in account needs the service key and is done outside the website; this records the decision.
create function public.handle_deletion_request(p_user uuid, p_status text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if p_status not in ('done', 'cancelled') then raise exception 'unknown status'; end if;
  update deletion_requests set status = p_status, handled_at = now() where user_id = p_user and status = 'requested';
  if not found then raise exception 'request not found'; end if;
end $$;
revoke all on function public.handle_deletion_request(uuid, text) from public, anon;
grant execute on function public.handle_deletion_request(uuid, text) to authenticated;
