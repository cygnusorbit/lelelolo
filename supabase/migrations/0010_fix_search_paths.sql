-- 0010: pin search_path on the functions the Supabase security advisor flagged (function_search_path_mutable), and take the anonymous role
-- off the two push-token functions (they already refuse anonymous callers, now the door is closed as well).
-- Written to run on any database: a function that does not exist there (the PostGIS ones in 0002 are not in the in-process test database) is skipped.
do $$
declare f text;
begin
  foreach f in array array[
    'app.enforce_order_rules()', 'app.enforce_vendor_rules()', 'app.guard_proof_count()', 'app.check_message_image()', 'app.touch_online()',
    'app.distance_m(double precision, double precision, double precision, double precision)', 'app.is_uuid_text(text)', 'app.request_radius_m(timestamptz)',
    'public.nearby_vendors(double precision, double precision, integer, uuid[])', 'public.category_counts(double precision, double precision, integer)'
  ] loop
    if to_regprocedure(f) is not null then execute format('alter function %s set search_path = public', f); end if;
  end loop;
end $$;

revoke execute on function public.register_push_token(text, text, text) from anon;
revoke execute on function public.unregister_push_token(text) from anon;
