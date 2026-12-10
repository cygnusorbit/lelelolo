-- 0004: every new sign-up gets a profile automatically (role customer or vendor, in the launch franchise).
-- A user can ask for 'vendor' when signing up; any other value (including 'master') becomes 'customer'.
-- Master and franchise staff accounts are created by hand in the Supabase dashboard (see readme.txt).
create function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  -- Launch setup has one city franchise. When more exist, the signup flow must pass the city (later phase).
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  return new;
end $$;

create trigger on_auth_user_created after insert on auth.users for each row execute function app.handle_new_user();

-- ===== Tenant isolation hardening =====
-- A person must not be able to move themselves (or their shop) into another franchise.
drop policy profiles_self_update on profiles;
create policy profiles_self_update on profiles for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and role = (select role from profiles where id = auth.uid())
    and franchise_id is not distinct from (select franchise_id from profiles where id = auth.uid())
  );

drop policy vendors_update_own on vendors;
create policy vendors_update_own on vendors for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and approved = (select approved from vendors where id = auth.uid())
    and franchise_id = (select franchise_id from vendors where id = auth.uid())
  );

-- An offer always belongs to the same franchise as its provider.
drop policy offers_write_own on offers;
create policy offers_write_own on offers for all to authenticated
  using (vendor_id = auth.uid() or app.is_master())
  with check (
    app.is_master()
    or (vendor_id = auth.uid() and franchise_id = (select franchise_id from vendors where id = auth.uid()))
  );
