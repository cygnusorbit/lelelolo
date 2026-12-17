-- Removes exactly what dummy_data.sql made: ids starting with dddddddd-. TEST project only.
delete from offers where id::text like 'dddddddd-%' or vendor_id::text like 'dddddddd-%';
delete from vendors where id::text like 'dddddddd-%';
delete from profiles where id::text like 'dddddddd-%';
delete from auth.users where id::text like 'dddddddd-%';
delete from franchises where id::text like 'dddddddd-%';
delete from countries where id::text like 'dddddddd-%';
