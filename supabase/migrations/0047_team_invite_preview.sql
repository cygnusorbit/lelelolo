-- 0047: Team invitation preview (Phase 35B). The accept screens (vendor app) and the website page /team/<code> show whose Team a code is for
-- before anyone signs in. Only the shop name is returned, only for an invitation that is still open and not expired; anything else gives null.
create function public.team_invite_preview(p_token text) returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object('shop_name', v.shop_name)
  from team_invites i join vendors v on v.id = i.vendor_id
  where i.token = p_token and i.status = 'open' and i.expires_at > now()
$$;

revoke all on function public.team_invite_preview(text) from public;
grant execute on function public.team_invite_preview(text) to anon, authenticated;
