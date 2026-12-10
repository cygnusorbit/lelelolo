-- Run ONCE in the Supabase TEST project, AFTER all_migrations.sql and BEFORE anyone signs in.
-- (New sign-ups are put into the first non-master franchise, so it must exist first.)
insert into franchises (name, plan, is_master)
select 'Bangkok', 'standard', false
where not exists (select 1 from franchises where not is_master);

-- Make yourself master AFTER you have signed in once on the website (/login) with your test phone number.
-- Replace 66811111111 with that number written without the plus sign, then run this one statement:
--
--   update profiles set role = 'master', franchise_id = null where phone = '66811111111';
--
-- (If it updates 0 rows, the phone is stored in another form: run  select id, phone, role from profiles;  and use the id.)
